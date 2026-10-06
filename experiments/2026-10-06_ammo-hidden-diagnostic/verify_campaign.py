"""Full independent recovery, including healthy mismatch evidence and blocked gate."""
from campaign_common import *
from remote import verify_archive,directory
sys.path.append(str(FROZEN/'helpers'))
from evidence_verify import diagnostic_results,resume_condition
from evidence_core import diagnostic_gate
from ammo_core import parent_values


def verify_job(job):
    p=plan();run=verify_archive(job);state=read(run/'summary.json');spec=read(RESUME/'manifest.json')
    assert state['status']=='batch_complete_pending_recovery' and state['error_matches']==0 and not state['matches']
    assert state['execution_id']==p['execution_id'] and state['job']==1 and state['phase']==0 and state['planned_matches']==0
    assert read(run/'diagnostic_execution.json')==read(HERE/'execution.json')
    assert read(run/'comparison_spec.json')==state['comparison']==spec
    assert read(run/'environment.json')==state['environment']==read(FROZEN/'environment.json')
    assert state['zip_sha256']==sha(run/spec['base_spec']['zip_name'])==spec['base_spec']['zip_sha256']
    for n,h in {**p['core_helper_sha256'],**p['extra_helper_sha256']}.items():assert sha(run/'helpers'/n)==h,n
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n)==h,n
    expected=expected_agent(spec)
    for n,h in expected.items():assert sha(run/'payload/eval/SubmissionAgent'/n)==h,n
    assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
    for value in spec['weight_manifest']['candidates'].values():
        f=run/'weights_input'/value['file'];assert sha(f)==value['sha256'] and f.stat().st_size==value['bytes']
    config=read(run/'payload/eval/SubmissionAgent/model_config.json')
    parent=read(run/'notebook_parent.json');identity=read(run/'cpu_identity.json')
    assert identity['hostname']==parent['hostname']
    pins={}
    for pin in p['states']:
        source=ROOT/pin['source_directory'];dest=run/'sources'/pin['local_name'];entry=pin['entry']
        assert sha(dest/'snapshot.pkl')==sha(source/entry['file'])==entry['sha256']
        assert sha(dest/'input.json')==sha(source/entry['full_input_file'])==entry['full_input_sha256']
        assert sha(dest/'manifest.json')==pin['manifest_sha256']
        assert sha(dest/'standalone_policy_source.py')==sha(source/'standalone_policy_source.py')==pin['standalone_policy_sha256']
        assert sha(dest/'source_cpu.json')==sha(source/'cpu_model_environment.json')
        encoded=read(dest/'input.json')
        pins[(pin['condition_index'],pin['variant'])]=dict(pin,encoded=encoded,
            native_remaining=parent_values(encoded['observation'])[17],notebook_parent_pid=parent['pid'])
    diagnostic_pins=dict(success_state=pins[(0,'A')],failed_state=pins[(1,'A')])
    rows,gate=diagnostic_results(run/'diagnostics',diagnostic_pins,config,identity,expected['model.pth'])
    assert rows==state['diagnostic_results'] and gate==read(run/'diagnostic_gate.json')==state['diagnostic_gate']
    assert state['diagnostic_forward_calls']==8
    verified=[]
    if gate['resume_allowed']:
        assert state['resume_started'] and state['resume_status']=='all_remaining8_strictly_verified'
        assert [row['condition_index'] for row in state['resume_results']]==[1,2]
        for row in state['resume_results']:
            index=row['condition_index']
            checked=resume_condition(run/'replays'/f'condition{index:02d}',{m:pins[(index,m)] for m in ('A','TF2F')},
                p['conditions'][index],config,identity,expected['model.pth'])
            assert checked==row['check'];verified.append(checked)
    else:
        assert not state['resume_started'] and not state['resume_results']
        assert state['resume_status']=='blocked_by_original_or_repeat_or_monitor_exact_checks'
        assert not (run/'replays').exists()
    assert state['performance_samples_added']==0 and not state['auto_adopt']
    return dict(status='job_complete_raw_verified',job=1,phase=0,campaign_id=p['campaign_id'],run_id=run.name,
        inventory_sha256=sha(directory(job)/'recovered/inventory.json'),completed_matches_verified=0,
        diagnostic_forward_calls_verified=8,replay_snapshots_verified=4*len(verified),replay_results=verified,
        strict_resume_allowed=gate['resume_allowed'],diagnostic_gate=gate,cpu_identity=identity,
        diagnostic_results=rows,performance_samples_added=0,auto_adopt=False)


def aggregate(reports,p):
    assert len(reports)<=1
    assert all(r['status']=='job_complete_raw_verified' and r['campaign_id']==p['campaign_id'] for r in reports)
    count=reports[0]['replay_snapshots_verified'] if reports else 0
    return dict(status='complete_remaining8' if reports and count==8 else 'diagnostic_complete_resume_blocked' if reports else 'incomplete',
        diagnostic_matches_verified=0,performance_matches_verified=0,performance_samples_added=0,
        diagnostic_forward_calls_verified=8 if reports else 0,replay_snapshots_verified=count,
        previous_replay_inferences_verified=4,total_ammo_replay_inferences_verified=4+count,
        previous_capture_matches_verified=6,primary='no_candidate_selected',auto_adopt=False,
        diagnostic_gate=reports[0]['diagnostic_gate'] if reports else None,replay_results=reports[0]['replay_results'] if reports else [])
