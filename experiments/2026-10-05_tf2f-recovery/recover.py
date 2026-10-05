"""GET archives only: preserve failed status; audit a completed diagnostic prefix."""
import ast
from datetime import datetime, timezone
import inspect
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT/'experiments/2026-10-05_tf2-feedback-channel'
sys.path.insert(0, str(SOURCE))
from campaign_common import plan, read, save, sha, expected_agent, RESUME, FROZEN
import remote
sys.path.append(str(FROZEN/'helpers'))
from check_result import check_result
from shared_verify import check_match as original_check
from channel_verify import check_match
from capture_verify import equal_shared


def main():
    p = plan()
    job = p['jobs'][0]
    failure = read(SOURCE/'job01/failure_report.json')
    # All original checks remain. Only the expected historical API status differs.
    code = inspect.getsource(remote.verify_archive)
    old = "assert read(dest/'status.json')['status']=='complete','failed outputs are never performance success'"
    assert code.count(old) == 1
    code = code.replace(old, "assert read(dest/'status.json')['status']=='error','historical failure must remain error'")
    namespace = dict(remote.__dict__)
    exec(compile(ast.parse(code), 'verify_archive#historical-error', 'exec'), namespace)
    run = namespace['verify_archive'](job)
    state = read(run/'summary.json')
    spec = read(RESUME/'manifest.json')
    assert state['status'] == 'failed' and state['error_matches'] == 1 and not state['matches']
    assert state['failure_stage'] == 'checking_match' and state['reason'] == "'trace'"
    assert state['execution_id'] == p['execution_id'] and state['job'] == 1 and state['phase'] == 1
    assert read(run/'channel_execution.json') == read(SOURCE/'execution.json')
    assert read(run/'comparison_spec.json') == state['comparison'] == spec
    assert read(run/'environment.json') == state['environment'] == read(FROZEN/'environment.json')
    assert state['zip_sha256'] == sha(run/spec['base_spec']['zip_name']) == spec['base_spec']['zip_sha256']
    for n, h in {**p['core_helper_sha256'], **p['extra_helper_sha256']}.items():
        assert sha(run/'helpers'/n) == h, n
    for n, h in spec['base_spec']['base_files'].items():
        assert sha(run/'payload'/n) == h, n
    expected = expected_agent(spec)
    for n, h in expected.items():
        assert sha(run/'payload/eval/SubmissionAgent'/n) == h, n
    assert read(run/'weights_input/cpu_weights_manifest.json') == spec['weight_manifest']
    for weight in spec['weight_manifest']['candidates'].values():
        path = run/'weights_input'/weight['file']
        assert sha(path) == weight['sha256'] and path.stat().st_size == weight['bytes']
    dest = run/'matches'/state['active_match']
    assert [d.name for d in (run/'matches').iterdir()] == [state['active_match']]
    assert read(dest/'agent_manifest.json') == expected
    assert (dest/'active_checkpoint.json').read_text() == spec['checkpoint_text']['L50']
    row = dict(check_result(dest, 'Blue'), **job['schedule'][0])
    # Reproduce the saved failure before enriching the row with independently checked trace.
    try:
        check_match(dest, row)
    except KeyError as exc:
        assert exc.args == ('trace',)
    else:
        raise AssertionError('historical checker failure no longer reproduced')
    row.update(original_check(dest, dict(row, variant='TF2')))
    row.update(check_match(dest, row))
    anchor = p['anchors']['0']
    for n, h in anchor['files_sha256'].items():
        assert sha(ROOT/anchor['path']/n) == h, n
    equality = equal_shared(ROOT/anchor['path'], dest)
    capture = read(dest/'feedback_capture_manifest.json')['snapshots'][0]
    previous = read(ROOT/anchor['path']/'feedback_capture_manifest.json')['snapshots'][0]
    for k in ('observation_sha256', 'rng_before_sha256', 'rng_after_sha256', 'action'):
        assert capture[k] == previous[k], k
    target = p['expected_first']['0'][0]['original']
    assert capture['observation_sha256'] == target['observation_sha256'] and capture['action'] == target['action']
    assert capture['rng_after_sha256'] == target['rng_after_sha256']
    assert capture['hidden_sha256'] != previous['hidden_sha256']
    assert capture['hidden_after_sha256'] != target['hidden_after_sha256']
    hidden = dict(pre_hidden_matches_prior=False, post_hidden_matches_prior_replay=False,
        current_pre_sha256=capture['hidden_sha256'], prior_pre_sha256=previous['hidden_sha256'],
        current_post_sha256=capture['hidden_after_sha256'], prior_replay_post_sha256=target['hidden_after_sha256'],
        cause='unresolved; compare saved hidden bytes on Kaggle before accepting any pair')
    inventory_path = SOURCE/'job01/recovered/inventory.json'
    inventory = read(inventory_path)
    assert sha(inventory_path) == failure['inventory_sha256']
    api = read(SOURCE/'recovery_api_observation_20261005.json')
    assert api['status']['status'] == 'error' and not api['post_attempted_this_turn']
    assert api['metadata']['id'] == 137110637 and api['metadata']['currentVersionNumber'] == 1
    assert api['code_hashes'] == remote.code_hashes(read(ROOT/job['notebook']))
    remote.settings(api['metadata'], job)
    assert api['metadata']['dockerImage'] == p['docker_image']
    watcher = read(SOURCE/'watcher_start.json')
    controller = read(SOURCE/'controller_state.json')
    assert controller['status'] == 'failed_stopped_new_starts' and controller['failed_jobs'] == [1]
    assert not controller['completed_jobs'] and not controller['active_jobs']
    assert controller['pending_jobs'] == list(range(2,24))
    alive = []
    for key in ('controller_pid','caffeinate_pid'):
        try:
            os.kill(watcher[key], 0)
        except ProcessLookupError:
            pass
        else:
            alive.append(watcher[key])
    assert not alive
    assert not any((remote.directory(j)/'launch/launch_report.json').exists() for j in p['jobs'][1:])
    log = (SOURCE/'job01/recovered/kernel-log.txt').read_text()
    assert "KeyError: 'trace'" in log and "len(times) == row['trace']['steps']" in log
    metrics = read(dest/'metrics.json')
    assert metrics['cold_model_verified'] and metrics['includes_first_model_load']
    assert metrics['action_failures'] == []
    result = dict(status='failed_archive_and_completed_baseline_independently_verified',
        checked_at=datetime.now(timezone.utc).isoformat(), campaign_id=p['campaign_id'],
        artifacts=len(inventory), run_artifacts=sum(not n.startswith('api/') for n in inventory),
        bytes=sum(v['bytes'] for v in inventory.values()), inventory_sha256=sha(inventory_path),
        run_id=run.name, kernel='masahirotatsuta/defence-ai70', version=1, kernel_id=137110637,
        historical_summary_error_matches=1, actual_match_errors=0, completed_baseline_raw_verified=1,
        candidate_matches_verified=0, diagnostic_pairs_verified=0, campaign_gate_matches_verified=0,
        unstarted_matches=171, performance_matches_verified=0, statistics_status='not_evaluable',
        selection_status='no_candidate_selected', auto_adopt=False,
        baseline_full_anchor_equality=equality, baseline=row, hidden_mismatch=hidden,
        snapshot_sha_verified=1, snapshot_loaded_locally=False, historical_failure_preserved=True,
        failure_diagnosis='check_result returns no trace; capture_verify reads row[trace] instead of locally checked trace',
        watcher=dict(status=controller['status'], stopped_at=controller['observed_at'],
            elapsed_seconds=(datetime.fromisoformat(controller['observed_at'])-datetime.fromisoformat(watcher['started_at'])).total_seconds(),
            controller_alive=False, caffeinate_alive=False, active_jobs=[], pending_jobs=controller['pending_jobs']),
        api_observation_sha256=sha(SOURCE/'recovery_api_observation_20261005.json'),
        source_failure_report_sha256=sha(SOURCE/'job01/failure_report.json'),
        implementation_sha256=sha(Path(__file__)), post_attempted_this_turn=False,
        local_ray_torch_simulator_started=False)
    assert not any(n == 'torch' or n == 'ray' or n.startswith('ASRCAISim1') for n in sys.modules)
    save(HERE/'verification.json', result)
    save(HERE/'api_observation.json', api)
    save(HERE/'inventory.json', inventory)
    save(HERE/'failure_report.json', failure)
    print({k:result[k] for k in ('status','artifacts','bytes','completed_baseline_raw_verified','unstarted_matches')})


if __name__ == '__main__':
    main()
