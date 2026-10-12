"""停止した新版基準評価の原本を再検査する。stdlibのみ、外部GET以外の実行なし。"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / '2026-10-12_v110-baseline'
sys.path.insert(0, str(BASE))
from common import API_RECORDS, MIGRATION, ROOT, VENV, directory, plan, read, save, sha
from verify_job import verify_inventory, verify_job


def audit():
    campaign = plan()
    state = read(BASE / 'controller_state.json')
    assert state['status'] == 'failed_stopped_new_starts'
    assert state['completed_jobs'] == list(range(1, 7))
    assert state['failed_jobs'] == [7] and state['pending_jobs'] == [8, 9, 10]
    assert not state['active_jobs'] and not state['recovery_pending_jobs']
    completed, inventory_count, inventory_bytes = [], 0, 0
    for job in campaign['jobs'][:6]:
        report = verify_job(job)
        assert report == read(directory(job) / 'recovery_report.json')
        completed.extend(report['matches'])
        inventory_count += report['archived_files']
        inventory_bytes += report['archived_bytes']

    job = campaign['jobs'][6]
    dest = directory(job)
    archive = dest / 'recovered'
    inventory = verify_inventory(archive)
    inventory_count += len(inventory)
    inventory_bytes += sum(item['bytes'] for item in inventory.values())
    assert read(archive / 'status.json')['status'] == 'error'
    run, = (archive / 'files').glob(job['run_prefix'] + '*')
    assert read(run / 'campaign.json') == campaign and read(run / 'job.json') == job
    assert read(run / 'environment.json') == campaign['bundle_environment']
    assert read(run / 'distribution_manifest.json') == campaign['distribution']
    assert sha(run / 'input_bundle_manifest.json') == campaign['bundle_manifest_sha256']
    for name, digest in campaign['helpers_sha256'].items():
        assert sha(run / 'helpers' / name) == digest, name
    for name, digest in campaign['bundle_files'].items():
        if name.startswith('payload/'):
            assert sha(run / name) == digest, name
    for name, digest in campaign['agent_files'].items():
        assert sha(run / 'payload/eval/SubmissionAgent' / name) == digest, name
    summary = read(run / 'summary.json')
    assert summary['status'] == 'failed' and summary['failed_matches'] == 1
    assert len(summary['completed_matches']) == 15
    spec = importlib.util.spec_from_file_location('failure_raw_checker', MIGRATION / 'check_result.py')
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    partial = []
    for card, saved in zip(job['schedule'][:15], summary['completed_matches']):
        path = run / saved['directory']
        assert path.parent == run / 'matches'
        assert read(path / 'card.json') == saved['card'] == card
        checked = checker.check_result(path, card)
        recorded = read(path / 'check.json')
        assert recorded['verification_python'] == [3, 10, 12]
        assert recorded['verification_executable'] == VENV
        for key, value in checked.items():
            if key not in ('verification_python', 'verification_executable'):
                assert value == recorded[key] == saved[key], key
        metrics = read(path / 'metrics.json')
        assert metrics['rng_seed_sources'] == campaign['rng_seed_sources']
        assert metrics['python_version'] == [3, 10, 12] and metrics['python_executable'] == VENV
        detail, = read(path / '0/validation_results.json')['details'].values()
        assert detail['config']['seed'] == card['seed']
        partial.append(checked)

    failed = run / 'matches' / summary['active_match']
    assert read(failed / 'card.json') == job['schedule'][15]
    assert {p.name for p in failed.iterdir()} == {'card.json', 'metrics.json', 'match.log'}
    assert len(list((run / 'matches').iterdir())) == 16
    metrics = read(failed / 'metrics.json')
    assert metrics['team_action_seconds']['Blue'] == [3.000461048999796]
    assert len(metrics['team_action_seconds']['Red']) == 1
    assert metrics['seed'] == 26101242 and metrics['distribution_version'] == '1.1.0'
    assert metrics['python_version'] == [3, 10, 12] and metrics['python_executable'] == VENV
    assert metrics['rng_seed_sources'] == campaign['rng_seed_sources']
    assert metrics['includes_first_model_load'] and not metrics['model_warmup']
    assert len(metrics['cpu_affinity']) == 4 and metrics['peak_rss_bytes'] < 7.5 * 1024**3
    log = (failed / 'match.log').read_text()
    assert 'TimeOut' in log and 'is masked but sampled somehow' in log
    assert 'GymManager.py' in log and 'RuntimeError: std::exception' in log
    fight = run / 'payload/eval/src/fight.py'
    source = fight.read_text()
    assert "except TimeoutError:\n        print('TimeOut')" in source
    assert 'full_sample = args[6].sample()' in source
    try:
        checker.check_result(failed, job['schedule'][15])
    except FileNotFoundError:
        pass
    else:
        raise AssertionError('失敗試合が成功検査へ通りました')
    assert len(completed) == state['verified_matches'] == 180
    aggregate = read(BASE / 'aggregate.json')
    assert aggregate['status'] == 'failed_not_evaluable' and aggregate['decision'] == 'not_evaluable'
    assert not aggregate['candidate_selected'] and not aggregate['auto_adopt']
    successful = completed + partial
    report = dict(status='failed_cold_action_timeout_confirmed', campaign_id=campaign['campaign_id'],
        completed_jobs_verified=6, complete_job_matches_verified=180,
        failed_job_successful_matches_verified=15, failed_job_performance_samples_added=0,
        attempted_matches=196, successful_matches_verified=195, confirmed_failed_matches=1,
        unstarted_matches=104, planned_matches=300, decision='not_evaluable',
        candidate_selected=False, auto_adopt=False, archived_files=inventory_count,
        archived_bytes=inventory_bytes, successful_max_action_seconds=max(
            max(row['max_action_seconds'].values()) for row in successful),
        successful_max_rss_bytes=max(row['peak_rss_bytes'] for row in successful),
        failed_card=read(failed / 'card.json'), failed_first_action_seconds=metrics['team_action_seconds']['Blue'][0],
        failed_rss_bytes=metrics['peak_rss_bytes'], failed_first_action_completed=False,
        original_automatic_error_count=state['confirmed_match_errors'],
        original_automatic_error_count_complete=state['all_match_errors_known'],
        error_count_explanation='自動分類は原票内のerrorを数える。失敗試合は原票未生成なので別途ログ/metrics/summaryから1件確認。',
        failed_raw_result_present=False, active_jobs=0, recovery_pending_jobs=0,
        local_native_execution=False, new_matches_started=0, external_posts=0,
        stage_within_initial_action_unidentified=True,
        evidence={str(p.relative_to(ROOT)): sha(p) for p in (
            failed / 'card.json', failed / 'metrics.json', failed / 'match.log',
            run / 'summary.json', fight, dest / 'failure_report.json',
            BASE / 'controller_state.json', BASE / 'aggregate.json')},
        inventory_sha256={job['name']: sha(directory(job) / 'recovered/inventory.json')
                          for job in campaign['jobs'][:7]})
    save(HERE / 'verification.json', report)
    print({k: report[k] for k in ('status', 'successful_matches_verified', 'confirmed_failed_matches',
                                'unstarted_matches', 'archived_files', 'archived_bytes')})
    return report


if __name__ == '__main__':
    audit()
