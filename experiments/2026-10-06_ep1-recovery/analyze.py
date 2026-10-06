"""Read-only audit of the failed EP1 notebook and its completed A reference.

The saved execution/checker/status are never rewritten. A separate inspection
corrects the invalid post-forward/post-sampling RNG equality assumption.
No simulator, ML framework, private pickle, or POST is executed locally.
"""
import ast
from collections import Counter
import hashlib
import inspect
import importlib.util
import json
import os
from pathlib import Path
import sys
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXEC = ROOT/'experiments/2026-10-06_ep1-execution'
sys.path.insert(0,str(EXEC))
from campaign_common import plan,read,save,sha,codes,code_hashes,expected_agent,FROZEN,RESUME
import remote
sys.path.append(str(FROZEN/'helpers'))
import ep1_verify as original
from check_outputs import check_outputs
from check_result import check_result


def main():
    p = plan();job = p['jobs'][0];archive = EXEC/'job01/recovered'
    inventory = read(archive/'inventory.json');index=read(archive/'output-index.json')
    names = [f.get('fileName') or f['fileNameNullable'] for f in index]
    assert len(names) == len(set(names)) == 105 and len({n.split('/')[0] for n in names}) == 1
    assert set(inventory) == set(names)|{'api/'+n for n in ('metadata.json','notebook.ipynb','status.json','output-index.json','kernel-log.json','kernel-log.txt')}
    for n,pin in inventory.items():
        path = archive/n[4:] if n.startswith('api/') else archive/'files'/n
        assert path.stat().st_size == pin['bytes'] and sha(path) == pin['sha256'],n
    run = archive/'files'/names[0].split('/')[0]
    assert read(archive/'status.json')['status'] == read(HERE/'latest-status.json')['status'] == 'error'
    launch = read(EXEC/'job01/launch/launch_report.json');meta = read(archive/'metadata.json')
    remote.settings(meta,job);remote.settings(read(HERE/'latest-metadata.json'),job)
    assert meta['id'] == launch['kernel_id'] == 137257992 and meta['currentVersionNumber'] == job['version'] == 1
    assert meta['dockerImage'] == read(HERE/'latest-metadata.json')['dockerImage'] == p['docker_image']
    assert code_hashes(read(archive/'notebook.ipynb')) == code_hashes(read(HERE/'latest-notebook.ipynb')) == code_hashes(read(ROOT/job['notebook']))
    latest_names = [f.get('fileName') or f['fileNameNullable'] for f in read(HERE/'latest-output-index.json')]
    selected = [n for n in latest_names if n.startswith(job['run_prefix']) and '/__pycache__/' not in n]
    assert set(selected) == set(names)
    assert len(latest_names) == 123 and len(set(latest_names)-set(names)) == 18
    assert all('/__pycache__/' in n for n in set(latest_names)-set(names))
    try:remote.verify_archive(job)
    except AssertionError as exc:assert str(exc) == 'failed outputs are never performance success'
    else:raise AssertionError('saved success-only checker accepted error notebook')
    spec = read(RESUME/'manifest.json');state=read(run/'summary.json')
    assert read(run/'comparison_spec.json') == state['comparison'] == spec
    assert read(run/'ep1_execution.json') == read(EXEC/'execution.json')
    assert state['execution_id'] == p['execution_id'] and state['job'] == 1 and state['phase'] == 1
    assert state['status'] == 'failed' and state['failure_stage'] == 'checking_match' and state['error_matches'] == 1
    assert state['matches'] == [] and state['pair_checks'] == []
    assert state['active_match'] == '00_26100510_Red_H4_A_reference'
    for n,h in {**p['core_helper_sha256'],**p['extra_helper_sha256']}.items():assert sha(run/'helpers'/n) == h,n
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n) == h,n
    assert sha(run/spec['base_spec']['zip_name']) == state['zip_sha256'] == spec['base_spec']['zip_sha256']
    assert read(run/'environment.json') == state['environment'] == read(FROZEN/'environment.json')
    assert read(run/'weights_input/cpu_weights_manifest.json') == spec['weight_manifest']
    for pin in spec['weight_manifest']['candidates'].values():
        path=run/'weights_input'/pin['file'];assert sha(path) == pin['sha256'] and path.stat().st_size == pin['bytes']
    dest=run/'matches'/state['active_match'];expected=expected_agent(spec)
    for n,h in expected.items():assert sha(run/'payload/eval/SubmissionAgent'/n) == h,n
    assert read(dest/'agent_manifest.json') == expected and (dest/'active_checkpoint.json').read_text() == spec['checkpoint_text']['L50']
    agent_source=(run/'payload/eval/SubmissionAgent/__init__.py').read_text()
    assert 'getActionDistributionClass, False)' in agent_source
    standalone=(dest/'standalone_policy_source.py').read_text()
    assert 'action=dist.sample(self.isDeterministic)' in standalone
    row = dict(check_result(dest,'Red'),**job['schedule'][0])
    checked=check_outputs(dest,dict(row,variant='A'))
    checked['fallback']=original.original.inspect(dest,dict(row,variant='A'),checked)
    try:original.check_nn(dest,checked)
    except AssertionError as exc:
        # Confirm the exact saved failure location, rather than suppressing any
        # arbitrary later shape/mask/hidden/integrity failure.
        trace=__import__('traceback').extract_tb(exc.__traceback__)
        assert trace[-1].line == "assert r['rng_after_sha256'] == f['rng_after_sha256']"
    else:raise AssertionError('saved checker failure not reproduced')
    count=Counter();first=[]
    def audit_rng(r):
        f=r['forward'];count['calls']+=1
        assert f['rng_before_sha256'] == f['rng_after_sha256'], 'NN forward consumed RNG'
        count['forward_RNG_equal']+=1
        if not r['cold_model']:
            assert r['rng_before_sha256'] == f['rng_before_sha256'], 'warm pre-forward RNG changed'
            count['warm_pre_forward_RNG_equal']+=1
        else:count['cold_model_initialization']+=1
        advanced = r['rng_after_sha256'] != f['rng_after_sha256']
        count['post_sampling_RNG_advanced']+=advanced
        if len(first)<4:first.append(dict(time=r['time'],asset=r['asset'],cold_model=r['cold_model'],
            policy_before=r['rng_before_sha256'],forward_before=f['rng_before_sha256'],
            forward_after=f['rng_after_sha256'],policy_after=r['rng_after_sha256']))
    source=inspect.getsource(original.check_nn)
    bad="            assert r['rng_after_sha256'] == f['rng_after_sha256']"
    assert source.count(bad)==1
    source=source.replace(bad,'            _audit_rng(r)')
    namespace=dict(original.__dict__,_audit_rng=audit_rng)
    exec(compile(ast.parse(source),'ep1_recovery#separate-forward-and-action-sampling-RNG','exec'),namespace)
    nn=namespace['check_nn'](dest,checked)
    assert nn['checked_forward_calls'] == count['calls'] == 1548
    assert count['post_sampling_RNG_advanced'] == count['forward_RNG_equal'] == 1548
    records=iter(original.nn_rows(dest));fallback=iter(original.rows(dest/'fallback.jsonl.gz'))
    chains=deployment=0
    for frame in original.rows(dest/'decisions.jsonl.gz'):
        batch=[next(records) for _ in frame['agents']];m=[next(fallback) for _ in frame['agents']]
        for a,b in zip(batch,batch[1:]):
            assert a['rng_after_sha256'] == b['rng_before_sha256'];chains+=1
        assert all(r['rng_before_sha256'] == batch[-1]['rng_after_sha256'] for r in m);deployment+=len(m)
    assert next(records,None) is next(fallback,None) is None
    anchor=p['anchors']['0'];anchor_path=ROOT/anchor['path']
    for n,h in anchor['files_sha256'].items():assert sha(anchor_path/n) == h,n
    # The new EP1 equal_full also regressed to comparing process-local UUID
    # spellings. Reuse the previously audited identity/share-structure checker;
    # every normalized physical/action/observation/RNG byte remains exact.
    corrected_source = ROOT/'experiments/2026-10-05_tf2-feedback-channel-retry/shared_verify.py'
    old_campaign = read(corrected_source.parent/'campaign.json')
    assert sha(corrected_source) == old_campaign['extra_helper_sha256']['shared_verify.py']
    sys.path.append(str(corrected_source.parent))
    module_spec=importlib.util.spec_from_file_location('audited_reference_checks',corrected_source)
    corrected=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(corrected)
    assert corrected.equal_full(dest,anchor_path)['full_original_streams_equal'], 'completed A differs from fixed source A'
    UUID_spelling_differences=[]
    for n in ('coordinate_ids.json','decision_coordinate_ids.json','fallback_coordinate_ids.json','track_ids.json'):
        if read(dest/n) != read(anchor_path/n):UUID_spelling_differences.append(n)
    assert len(UUID_spelling_differences)==4
    metric=read(dest/'metrics.json');trace=read(dest/'trace_manifest.json')
    controller=read(EXEC/'controller_state.json');assert controller['status']=='failed_stopped_new_starts'
    assert controller['active_jobs']==controller['completed_jobs']==[] and controller['failed_jobs']==[1]
    assert not list(EXEC.glob('job*/recovery_report.json'))
    assert len(list(EXEC.glob('job*/launch/post_once.lock')))==1
    watcher=read(EXEC/'watcher_start.json');processes={}
    for k in ('controller_pid','caffeinate_pid'):
        try:os.kill(watcher[k],0)
        except ProcessLookupError:processes[k]='exited'
        else:raise AssertionError('stopped campaign process remains alive')
    failure=read(EXEC/'job01/failure_report.json');assert not failure['next_jobs_allowed']
    save(HERE/'rng_analysis.json',dict(status='saved_checker_assumption_error',Policy_isDeterministic=False,
        original_policy_source_sha256=sha(dest/'standalone_policy_source.py'),
        policy_source_sha256=sha(run/'payload/eval/SubmissionAgent/__init__.py'),counts=dict(count),
        within_frame_RNG_links_equal=chains,post_policy_to_deploy_RNG_links_equal=deployment,
        first_four_call_evidence=first,NN_forward_consumes_RNG=False,
        sampling_RNG_change_is_expected=True,tolerance_changes=0,execution_or_raw_modified=False))
    save(HERE/'reference_analysis.json',dict(status='all_normalized_streams_and_reference_structure_equal',
        original_checker_latent_bug='compares process-local raw UUID spellings across processes',
        original_failed_comparison_files=UUID_spelling_differences,
        verified_streams=['trace.jsonl.gz','decisions.jsonl.gz','weapon_pipeline.jsonl.gz','fallback.jsonl.gz'],
        excluded_wall_clock_fields=['adapter_seconds','measurement_seconds'],
        exact_normalized_physics_actions_observations_and_deploy_RNG_equal=True,
        reference_share_structure_and_track_labels_equal=True,
        audited_checker_path=str(corrected_source.relative_to(ROOT)),audited_checker_sha256=sha(corrected_source),
        source_A_path=str(anchor_path.relative_to(ROOT)),NN_tolerance_changes=0))
    pins={str((archive/n[4:] if n.startswith('api/') else archive/'files'/n).relative_to(ROOT)):v['sha256'] for n,v in inventory.items()}
    for path in (EXEC/'campaign.json',EXEC/'execution.json',EXEC/'job01/failure_report.json',EXEC/'controller_state.json',HERE/'analyze.py',corrected_source):
        pins[str(path.relative_to(ROOT))]=sha(path)
    save(HERE/'verification.json',dict(status='failed_notebook_raw_recovered_and_completed_A_independently_verified',
        observed_at=datetime.now(timezone.utc).isoformat(),kernel='masahirotatsuta/defence-ai124',version=1,kernel_id=137257992,
        raw_files=111,raw_bytes=sum(v['bytes'] for v in inventory.values()),selected_project_outputs=105,
        excluded_bytecode_outputs=18,all_SHA_verified=True,live_saved_version_settings_image_inputs_verified=True,
        original_success_checker_rejects_error=True,original_failure_preserved=True,
        actual_completed_fights=1,fight_errors=0,Notebook_checker_errors=1,
        original_campaign_verified_matches=0,diagnostic_pairs_passed=0,unattempted_matches=175,
        performance_matches=0,performance_samples_added=0,POST_this_recovery=0,
        completed_reference=dict(**row,**checked,nn=nn,full_source_A_physics_actions_observations_RNG_results_equal=True,
            elapsed_simulation_seconds=trace['final_time'] if 'final_time' in trace else next(iter(read(dest/'0/validation_results.json')['details'].values()))['spentTime'],
            max_conservative_action_seconds=checked['fallback']['max_conservative_action_seconds'],
            peak_rss_gib=metric['peak_rss_bytes']/1024**3),
        Notebook_elapsed_seconds=state['elapsed_seconds'],NN_shape_mask_hidden_and_byte_integrity_verified=True,
        RNG_counts=dict(count),processes=processes,active_jobs=0,new_starts_allowed=False,
        selection_status='no_candidate_selected',auto_adopt=False,files_sha256=pins))
    print('回収・独立検査完了:111原本/1対戦完走/1548推論、旧検査器のRNG前提不備。旧error保持・新規開始0。')


if __name__=='__main__':main()
