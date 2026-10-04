"""Independent raw verification before any subsequent capture or replay."""
import math
import sys
from campaign_common import *
from remote import verify_archive, directory, OWNER
sys.path.append(str(FROZEN/'helpers'))
from capture_verify import check_capture, equal_shared
from check_result import check_result


def verify_job(job):
    p, spec = plan(), read(RESUME/'manifest.json')
    run = verify_archive(job)
    state = read(run/'summary.json')
    assert read(run/'comparison_spec.json') == state['comparison'] == spec
    assert read(run/'feedback_execution.json') == read(HERE/'execution.json')
    assert state['execution_id'] == p['execution_id'] and state['job'] == job['job'] and state['phase'] == job['phase']
    assert state['run_id'] == run.name and state['status'] == 'batch_complete_pending_recovery'
    assert state['error_matches'] == 0 and state['active_match'] is None
    assert state['planned_matches'] == len(state['matches']) == job['planned_matches']
    assert not state['auto_adopt'] and state['performance_samples_added'] == 0
    assert state['zip_sha256'] == spec['base_spec']['zip_sha256']
    for n,h in {**p['core_helper_sha256'],**p['extra_helper_sha256']}.items(): assert sha(run/'helpers'/n) == h,n
    for n,h in spec['base_spec']['base_files'].items(): assert sha(run/'payload'/n) == h,n
    assert sha(run/spec['base_spec']['zip_name']) == spec['base_spec']['zip_sha256']
    assert read(run/'environment.json') == state['environment'] == read(FROZEN/'environment.json')
    assert read(run/'weights_input/cpu_weights_manifest.json') == spec['weight_manifest']
    for v in spec['weight_manifest']['candidates'].values():
        f = run/'weights_input'/v['file']
        assert sha(f) == v['sha256'] and f.stat().st_size == v['bytes']
    expected = expected_agent(spec)
    for n,h in expected.items(): assert sha(run/'payload/eval/SubmissionAgent'/n) == h,n
    pairs, replay_anchors, replay_results = [], [], []
    for index,(row,card) in enumerate(zip(state['matches'],job['schedule'])):
        assert all(row[k] == v for k,v in card.items())
        assert row['job'] == job['job'] and row['execution_id'] == p['execution_id']
        assert row['candidate'] == 'L50' and row['weight_sha256'] == p['fixed_weight_sha256']
        assert math.isfinite(row['score']) and 0 <= row['score'] <= 1
        assert 0 < row['elapsed_seconds'] <= 1800
        assert row['directory'] == f"matches/{index:02d}_{row['seed']}_{row['color']}_{row['opponent']}_TF2_{int(row['capture_enabled'])}"
        dest = run/row['directory']
        assert read(dest/'agent_manifest.json') == expected
        assert (dest/'active_checkpoint.json').read_text() == spec['checkpoint_text']['L50']
        assert {str(f.relative_to(dest)):sha(f) for f in dest.rglob('*') if f.is_file()} == row['files_sha256']
        checked = dict(check_result(dest,row['color']),**check_capture(dest,row))
        assert all(row[k] == v for k,v in checked.items())
        anchor = p['anchors'][str(row['case'])]
        source = ROOT/anchor['path']
        for n,h in anchor['files_sha256'].items(): assert sha(source/n) == h,n
        replay_anchors.append(dict(case=row['case'],enabled=row['capture_enabled'],**equal_shared(source,dest)))
    for a,b in zip(state['matches'][::2],state['matches'][1::2]):
        assert not a['capture_enabled'] and b['capture_enabled'] and a['capture_case'] == b['capture_case']
        pairs.append(dict(case=a['case'],**equal_shared(run/a['directory'],run/b['directory'])))
    if job['phase'] == 1:
        assert pairs == state['pair_checks']
    else:
        assert not state['matches'] and state['performance_samples_added'] == 0
        source_rows = {}
        for source_job in p['jobs'][:3]:
            previous = verify_job(source_job)
            assert previous == read(directory(source_job)/'recovery_report.json')
            for row in previous['matches']:
                if row['capture_enabled']:
                    path = directory(source_job)/'recovered/files'/previous['run_id']/row['directory']
                    for s in read(path/'feedback_capture_manifest.json')['snapshots']:
                        source_rows[(source_job['job'],row['directory'],s['sha256'])] = (s,path)
        seen = set()
        for recorded in state['replay_results']:
            key = (recorded['source_job'],recorded['source_match'],recorded['source_entry']['sha256'])
            assert key not in seen
            seen.add(key)
            entry,source = source_rows[key]
            assert entry == recorded['source_entry']
            dest = run/recorded['directory']
            assert {str(f.relative_to(dest)):sha(f) for f in dest.iterdir() if f.is_file()} == recorded['files_sha256']
            assert sha(dest/'snapshot.pkl') == entry['sha256'] == sha(source/entry['file'])
            assert sha(dest/'capture_manifest.json') == sha(source/'feedback_capture_manifest.json')
            result = read(dest/'replay_result.json')
            assert result == recorded['result'] and result['status'] == 'one_step_replay_verified'
            assert result['snapshot_sha256'] == entry['sha256'] and result['original']['action'] == entry['action']
            assert result['original'] == result['repeat'] and result['original_action_hidden_rng_reproduced']
            assert result['identical_input_negative_control'] and result['non_shot_inputs_unchanged']
            assert result['performance_samples_added'] == 0 and result['case'] == read(source/'capture_case.json')
            if result['case']['first_change_s'] is None: assert result['original'] == result['intervention']
            replay_results.append(recorded)
        assert seen == source_rows.keys() and len(seen) == sum(len(c['capture_assets']) for c in p['cases'])
    launch = read(directory(job)/'launch/launch_report.json')
    return dict(status='job_complete_raw_verified',job=job['job'],phase=job['phase'],run_id=run.name,
        campaign_id=p['campaign_id'],completed_matches_verified=len(state['matches']),error_matches=0,
        inventory_sha256=sha(directory(job)/'recovered/inventory.json'),saved_anchor_replays=replay_anchors,
        kernel=OWNER+'/'+job['slug'],version=job['version'],kernel_id=launch['kernel_id'],
        auto_adopt=False,matches=state['matches'],replay_results=replay_results)


def aggregate(reports,p):
    assert len({r['job'] for r in reports}) == len(reports)
    assert all(r['status'] == 'job_complete_raw_verified' and r['campaign_id'] == p['campaign_id'] and r['error_matches'] == 0 for r in reports)
    matches = sum(r['completed_matches_verified'] for r in reports)
    replays = [x for r in reports for x in r['replay_results']]
    completed = {r['job'] for r in reports}
    return dict(status='complete_raw_verified' if completed == {1,2,3,4} else 'incomplete_diagnostic_only',
        diagnostic_matches_verified=matches,performance_matches_verified=0,performance_samples_added=0,
        primary='no_candidate_selected',auto_adopt=False,selection_candidates=[],replay_snapshots_verified=len(replays),
        sampled_action_changes=sum(r['result']['sampled_action_changed'] for r in replays),
        logits_changes=sum(r['result']['policy_logits_changed'] for r in replays),
        limitations=['one_step_input_effect_only','no_counterfactual_score','not_a_policy_candidate'],
        replay_results=replays)
