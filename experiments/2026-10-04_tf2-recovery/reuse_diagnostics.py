"""Only complete raw diagnostics from the historical failed notebook; never performance."""
import copy
from campaign_common import *
import sys
sys.path.append(str(FROZEN/'helpers'))
from shared_verify import check_match,equal_full
from check_result import check_result


def verify_reuse():
    p=plan();reuse=p['diagnostic_reuse'];old=ROOT/reuse['source_path']
    capture=read(HERE/'failure_capture.json')
    assert sha(HERE/'failure_capture.json')==reuse['failure_capture_sha256']
    assert sha(old/'campaign.json')==reuse['old_campaign_sha256']==capture['source_campaign_sha256']
    assert sha(old/'execution.json')==reuse['old_execution_sha256']==capture['source_execution_sha256']
    oldp=read(old/'campaign.json');oldjob=oldp['jobs'][0];dest=old/'job01/recovered'
    assert sha(dest/'inventory.json')==capture['inventory_sha256']
    inventory=read(dest/'inventory.json')
    for n,v in inventory.items():
        f=dest/n[4:] if n.startswith('api/') else dest/'files'/n
        assert f.stat().st_size==v['bytes'] and sha(f)==v['sha256'],n
    from remote import settings
    meta=read(dest/'metadata.json');settings(meta)
    assert meta['id']==136953050 and meta['currentVersionNumber']==1 and meta['dockerImage']==p['docker_image']
    assert read(dest/'status.json')['status']=='error'
    assert code_hashes(read(dest/'notebook.ipynb'))==code_hashes(read(ROOT/oldjob['notebook']))
    launch=read(old/'job01/launch/launch_report.json');request=read(old/'job01/launch/request.json')
    assert launch['status']=='saved_version_verified' and launch['job']==oldjob and launch['kernel_id']==136953050
    assert hashlib.sha256(json.dumps(request,ensure_ascii=False).encode()).hexdigest()==launch['request_sha256']
    assert request['dockerImage']==p['docker_image'] and request['dockerImagePinningType']=='original'
    assert request['enableGpu'] is False and request['enableInternet'] is False
    run=ROOT/capture['run_path'];state=read(run/'summary.json');spec=read(RESUME/'manifest.json')
    assert sha(run/'summary.json')==capture['original_summary_sha256']
    assert state['status']=='failed' and state['error_matches']==1 and len(state['matches'])==1
    assert state['reason']=="('original normalizer changed', 'coordinate_ids.json')" and state['failure_stage']=='checking_match'
    assert state['execution_id']==oldp['execution_id'] and state['comparison']==read(run/'comparison_spec.json')==spec
    assert read(run/'tf2_execution.json')==read(old/'execution.json')
    for n,h in {**oldp['core_helper_sha256'],**oldp['extra_helper_sha256']}.items():assert sha(run/'helpers'/n)==h,n
    assert oldp['core_helper_sha256']==p['core_helper_sha256']
    # Measurement and action code are byte-identical. Only verifier semantics changed.
    for name in ('shared_core.py','shared_runtime.py','shared_validate.py'):
        assert oldp['extra_helper_sha256'][name]==p['extra_helper_sha256'][name]
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n)==h,n
    assert sha(run/spec['base_spec']['zip_name'])==spec['base_spec']['zip_sha256']
    assert read(run/'environment.json')==state['environment']==read(FROZEN/'environment.json')
    assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
    for v in spec['weight_manifest']['candidates'].values():
        f=run/'weights_input'/v['file'];assert sha(f)==v['sha256'] and f.stat().st_size==v['bytes']
    expected=expected_agent(spec)
    for n,h in expected.items():assert sha(run/'payload/eval/SubmissionAgent'/n)==h,n
    replay=[];matches=[]
    assert len(capture['matches'])==2 and capture['actual_match_action_failures']==0
    for i,(r,c) in enumerate(zip(capture['matches'],p['jobs'][0]['schedule'])):
        assert all(r[k]==v for k,v in c.items()) and c['phase']==1
        target=run/r['directory']
        assert read(target/'agent_manifest.json')==expected
        assert (target/'active_checkpoint.json').read_text()==spec['checkpoint_text']['L50']
        assert {str(f.relative_to(target)):sha(f) for f in target.rglob('*') if f.is_file()}==r['files_sha256']
        checked=dict(check_result(target,r['color']),**check_match(target,r))
        assert all(r[k]==v for k,v in checked.items())
        anchor=p['anchors']['0']['TF1'];source=ROOT/anchor['path']
        for n,h in anchor['files_sha256'].items():assert sha(source/n)==h,n
        replay.append(dict(case=0,variant=r['variant'],**equal_full(source,target)))
        matches.append(dict(copy.deepcopy(r),source_kind='completed_diagnostic_from_failed_notebook',
            source_execution_id=oldp['execution_id'],historical_notebook_status='error',historical_recorded_errors=1))
    pair=equal_full(run/matches[0]['directory'],run/matches[1]['directory'])
    return dict(status='job_complete_raw_verified',job=1,phase=1,run_id=run.name,campaign_id=p['campaign_id'],
        source_kind='reused_completed_diagnostics',historical_notebook_status='error',historical_summary_status='failed',
        historical_recorded_errors=1,original_failed_files_unchanged=True,new_match_processes_started=0,
        completed_matches_verified=2,error_matches=0,performance_samples_added=0,
        inventory_sha256=capture['inventory_sha256'],saved_anchor_replays=replay,pair_checks=[pair],
        kernel='masahirotatsuta/defence-ai38',version=1,kernel_id=136953050,auto_adopt=False,matches=matches)
