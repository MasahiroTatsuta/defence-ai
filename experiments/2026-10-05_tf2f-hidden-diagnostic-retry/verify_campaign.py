"""Verify saved diagnostic raw arrays without loading snapshots locally."""
from campaign_common import *
sys.path.append(str(FROZEN/'helpers'))
from remote import directory, verify_archive
from logits_check import decode_array, check_hidden_tree, inspect
from diagnose_hidden import compare

def verify_job(job):
    p = plan();run = verify_archive(job);state = read(run/'summary.json');spec = read(RESUME/'manifest.json')
    assert state['status'] == 'batch_complete_pending_recovery' and state['error_matches'] == 0 and not state['matches']
    assert state['execution_id'] == p['execution_id'] and state['job'] == 1
    assert read(run/'diagnostic_execution.json') == read(HERE/'execution.json')
    assert state['comparison'] == read(run/'comparison_spec.json') == spec
    assert state['environment'] == read(run/'environment.json') == read(FROZEN/'environment.json')
    assert state['zip_sha256'] == sha(run/spec['base_spec']['zip_name']) == spec['base_spec']['zip_sha256']
    for n,h in {**p['core_helper_sha256'],**p['extra_helper_sha256']}.items():assert sha(run/'helpers'/n) == h,n
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n) == h,n
    for n,h in expected_agent(spec).items():assert sha(run/'payload/eval/SubmissionAgent'/n) == h,n
    for weight in spec['weight_manifest']['candidates'].values():assert sha(run/'weights_input'/weight['file']) == weight['sha256']
    for pin in p['snapshots']:assert sha(run/(pin['label']+'_snapshot.pkl')) == pin['sha256']
    result = read(run/'hidden_diagnostic.json');assert result['status'] == 'hidden_diagnostic_recorded'
    assert result['snapshots_sha256'] == [s['sha256'] for s in p['snapshots']]
    assert result['performance_samples_added'] == 0 and not result['auto_adopt']
    for label,states in result['states'].items():
        assert states == read(run/(label+'_state.json'))
        for tag in ('pre_hidden','saved_post_hidden'):assert len(check_hidden_tree(states[tag])[0]) == 512
        for tag in ('original','repeat','monitored'):
            row = states[tag];hidden,h = check_hidden_tree(row['hidden_tree']);logits,_ = decode_array(row['logits'])
            assert len(hidden) == 512 and row['logits']['shape'] == [37] and h == row['hidden_after_sha256']
            assert inspect(logits,row['mapping'],hidden) == row['diagnostics'] and row['diagnostics']['valid']
        assert states['repeat_equal'] == (states['original'] == states['repeat'])
        assert states['monitor_equal'] == (states['original'] == states['monitored'])
        exact = result['exact_checks'][label]
        assert exact['repeat_equal'] == states['repeat_equal'] and exact['monitor_equal'] == states['monitor_equal']
        for k in ('action_matches_saved','rng_matches_saved','hidden_matches_saved'):assert exact[k] == states['original'][k]
    assert result['pre_difference'] == compare(result['states']['old']['pre_hidden'],result['states']['new']['pre_hidden'])
    assert result['post_difference'] == compare(result['states']['old']['saved_post_hidden'],result['states']['new']['saved_post_hidden'])
    return dict(status='job_complete_raw_verified',job=1,phase=0,campaign_id=p['campaign_id'],run_id=run.name,
        completed_matches_verified=0,replay_snapshots_verified=2,performance_samples_added=0,
        inventory_sha256=sha(directory(job)/'recovered/inventory.json'),pre_difference=result['pre_difference'],
        post_difference=result['post_difference'],exact_checks=result['exact_checks'],auto_adopt=False)

def aggregate(reports,p):
    assert all(r['status'] == 'job_complete_raw_verified' and r['campaign_id'] == p['campaign_id'] for r in reports)
    return dict(status='complete' if reports else 'incomplete',diagnostic_matches_verified=0,
        replay_snapshots_verified=2 if reports else 0,performance_matches_verified=0,
        primary='no_candidate_selected',auto_adopt=False)
