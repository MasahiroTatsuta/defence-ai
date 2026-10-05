"""GET-only recovery and independent verification, preserving the failed run."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime
import json
import math
import os
import socket
import sys
import urllib.request
import certifi

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CAMPAIGN=ROOT/'experiments/2026-10-05_tf2f-ammo-diagnostic'
sys.path.insert(0,str(CAMPAIGN))
from campaign_common import plan,read,save,sha,code_hashes,RESUME,FROZEN,expected_agent
from remote import API,OWNER,get,token,query,settings,stamp,source,image,fetch_files
from verify_campaign import verify_job,aggregate,check_cpu
from ammo_verify import validate_nn
from ammo_core import field,verify_tree,parent_values,tree_hash
from logits_check import decode_array,check_hidden_tree


def inventory(job,expected_status):
    dest=CAMPAIGN/job['name']/'recovered'
    launch=read(CAMPAIGN/job['name']/'launch/launch_report.json')
    assert launch['status']=='saved_version_verified' and launch['job']==job
    request=read(CAMPAIGN/job['name']/'launch/request.json')
    import hashlib
    assert hashlib.sha256(json.dumps(request,ensure_ascii=False).encode()).hexdigest()==launch['request_sha256']
    assert request['dockerImage']==image() and request['dockerImagePinningType']=='original'
    meta=read(dest/'metadata.json');settings(meta,job)
    assert meta['id']==launch['kernel_id'] and meta['currentVersionNumber']==job['version']==1
    assert meta['dockerImage']==image()
    assert code_hashes(read(dest/'notebook.ipynb'))==code_hashes(read(source(job)))
    names=[f.get('fileName') or f['fileNameNullable'] for f in read(dest/'output-index.json')]
    assert names and len(names)==len(set(names)) and len({n.split('/')[0] for n in names})==1
    assert all(n.startswith(job['run_prefix']) and '..' not in n.split('/') and not n.startswith('/') for n in names)
    inv=read(dest/'inventory.json')
    api={'api/'+n for n in ('metadata.json','notebook.ipynb','status.json','output-index.json','kernel-log.json','kernel-log.txt')}
    assert set(inv)==set(names)|api
    for n,value in inv.items():
        path=dest/n[4:] if n.startswith('api/') else dest/'files'/n
        assert path.stat().st_size==value['bytes'] and sha(path)==value['sha256'],n
    assert read(dest/'status.json')['status']==expected_status
    return dest/'files'/names[0].split('/')[0],dict(job=job['job'],files=len(inv),
        bytes=sum(v['bytes'] for v in inv.values()),inventory_sha256=sha(dest/'inventory.json'))


def observe(job,tok):
    pulled=get(API+'/kernels/pull?'+query(job['slug']),tok)
    status=get(API+'/kernels/status?'+query(job['slug']),tok)
    meta=pulled['metadata'];settings(meta,job)
    launch=read(CAMPAIGN/job['name']/'launch/launch_report.json')
    expected='error' if job['job']==5 else 'complete'
    assert meta['id']==launch['kernel_id'] and meta['currentVersionNumber']==1
    assert meta['dockerImage']==image() and status['status']==expected
    assert code_hashes(json.loads(pulled['blob']['source']))==code_hashes(read(source(job)))
    files,log=fetch_files(OWNER,job['slug'],tok)
    selected=[f for f in files if (f.get('fileName') or f.get('fileNameNullable') or '').startswith(job['run_prefix'])
        and '/__pycache__/' not in (f.get('fileName') or f.get('fileNameNullable') or '')]
    names=[f.get('fileName') or f['fileNameNullable'] for f in selected]
    recovered=CAMPAIGN/job['name']/'recovered';inv=read(recovered/'inventory.json')
    assert set(names)=={n for n in inv if not n.startswith('api/')}
    # Missing files can be recovered, but never overwrite a preserved original.
    downloaded=[]
    for f in selected:
        name=f.get('fileName') or f['fileNameNullable'];path=recovered/'files'/name
        if path.exists():continue
        path.parent.mkdir(parents=True,exist_ok=True)
        temp=path.with_name(path.name+'.recovering')
        with urllib.request.urlopen(f.get('url') or f['urlNullable']) as response,temp.open('wb') as output:
            while True:
                block=response.read(1024*1024)
                if not block:break
                output.write(block)
        assert temp.stat().st_size==inv[name]['bytes'] and sha(temp)==inv[name]['sha256']
        temp.replace(path);downloaded.append(name)
    import hashlib
    assert hashlib.sha256(log.encode()).hexdigest()==inv['api/kernel-log.json']['sha256']
    dest=HERE/'live_api'/job['name'];save(dest/'metadata.json',meta);save(dest/'status.json',status)
    (dest/'notebook.ipynb').write_text(pulled['blob']['source'])
    save(dest/'output-index.json',[{k:v for k,v in f.items() if 'url' not in k.lower()} for f in selected])
    return dict(job=job['job'],kernel=OWNER+'/'+job['slug'],kernel_id=meta['id'],version=1,status=expected,
        observed_at=stamp(),source_code_and_settings_verified=True,output_names_and_log_hash_equal=True,
        missing_files_recovered=downloaded,files_sha256={f.name:sha(f) for f in dest.iterdir() if f.is_file()})


def common_failure(run,p):
    state=read(run/'summary.json');spec=read(RESUME/'manifest.json')
    assert read(run/'comparison_spec.json')==state['comparison']==spec
    assert read(run/'ammo_execution.json')==read(CAMPAIGN/'execution.json')
    assert state['execution_id']==p['execution_id'] and state['job']==5 and state['phase']==2
    assert state['run_id']==run.name and state['status']=='failed'
    assert state['error_matches']==0 and state['active_match'] is None and not state['matches']
    assert not state['replay_results'] and state['planned_matches']==0
    assert not state['auto_adopt'] and state['performance_samples_added']==0
    assert state['zip_sha256']==spec['base_spec']['zip_sha256']
    for n,h in {**p['core_helper_sha256'],**p['extra_helper_sha256']}.items():assert sha(run/'helpers'/n)==h,n
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n)==h,n
    assert sha(run/spec['base_spec']['zip_name'])==spec['base_spec']['zip_sha256']
    assert read(run/'environment.json')==state['environment']==read(FROZEN/'environment.json')
    assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
    for value in spec['weight_manifest']['candidates'].values():
        f=run/'weights_input'/value['file'];assert sha(f)==value['sha256'] and f.stat().st_size==value['bytes']
    for n,h in expected_agent(spec).items():assert sha(run/'payload/eval/SubmissionAgent'/n)==h,n
    return state


def cpu_brief(path):
    cpu=read(path)
    def line(key):return next((s.split(':',1)[1].strip() for s in cpu['cpuinfo'].splitlines() if s.startswith(key)),'unknown')
    return dict(cpu_capability=cpu['cpu_capability'],model_name=line('model name'),vendor_id=line('vendor_id'),
        torch_threads=cpu['torch_threads'],interop_threads=cpu['interop_threads'],
        deterministic_algorithms=cpu['deterministic_algorithms'],torch_config_sha256=__import__('hashlib').sha256(cpu['torch_config'].encode()).hexdigest(),
        source=str(path.relative_to(ROOT)),source_sha256=sha(path))


def mismatch(expected,actual,hidden=False):
    a,ah=(check_hidden_tree(expected) if hidden else decode_array(expected))
    b,bh=(check_hidden_tree(actual) if hidden else decode_array(actual))
    assert len(a)==len(b)
    finite=[abs(x-y) for x,y in zip(a,b) if math.isfinite(x) and math.isfinite(y)]
    return dict(expected_sha256=ah,actual_sha256=bh,equal=ah==bh,elements=len(a),
        changed_elements=sum(x!=y for x,y in zip(a,b)),max_absolute_finite_difference=max(finite),
        rms_finite_difference=math.sqrt(sum(d*d for d in finite)/len(finite)),
        nonfinite_pattern_equal=all((math.isfinite(x),x if not math.isfinite(x) else None)==
            (math.isfinite(y),y if not math.isfinite(y) else None) for x,y in zip(a,b)))


def failed_details(run,p,captured):
    state=common_failure(run,p);dest=run/'replays/condition01/A_original'
    match=captured/'matches/00_26100510_Blue_BenchMark_A'
    entry=read(match/'feedback_capture_manifest.json')['snapshots'][0]
    exported=read(match/entry['full_input_file'])
    assert sha(match/entry['file'])==entry['sha256'] and sha(match/entry['full_input_file'])==entry['full_input_sha256']
    assert not (dest/'result.json').exists()
    log=(dest/'replay.log').read_text();assert 'AssertionError: original hidden mismatch' in log
    code=(run/'helpers/replay_one.py').read_text()
    assert code.index("assert result['action'] == snapshot['action']")<code.index("assert result['hidden_after_sha256']")<code.index("assert result['rng_after_sha256']")
    logits,hidden=read(dest/'raw_logits.json'),read(dest/'raw_hidden.json')
    config=read(run/'payload/eval/SubmissionAgent/model_config.json')
    _,_,checked=validate_nn(logits,hidden,exported['observation'],config)
    assert checked==read(dest/'validation.json') and checked['valid']
    limits=read(dest/'limits.json');assert limits['action_limit_seconds']==3. and limits['memory_limit_gib']==7.5
    assert 0<limits['action_seconds']<3 and 0<limits['peak_rss_bytes']<7.5*1024**3
    check_cpu(dest);check_cpu(match)
    hd=mismatch(exported['hidden_after'],hidden,True);ld=mismatch(exported['policy_logits'],logits)
    assert not hd['equal'] and not ld['equal']
    assert {str(f.relative_to(run/'replays')) for f in (run/'replays').rglob('*') if f.is_file()}=={
        'condition01/A_original/'+n for n in ('cpu_model_environment.json','limits.json','raw_hidden.json','raw_logits.json','replay.log','validation.json')}
    return dict(status='failed_original_replay_evidence_verified',condition_index=1,label='A_original',
        attempted_forward_calls_observed=1,verified_forward_calls=0,unattempted_forward_calls_in_job=7,
        failure='original_hidden_exact_mismatch',action_assertion_passed_inferred_from_frozen_code_and_traceback=True,
        rng_advance_assertion_not_reached=True,original_logits_assertion_not_reached=True,
        hidden_difference=hd,logit_difference=ld,masked_logits_and_hidden_healthy=True,
        limits=limits,source_capture_cpu=cpu_brief(match/'cpu_model_environment.json'),
        replay_cpu=cpu_brief(dest/'cpu_model_environment.json'),
        cpu_causality='different_vendor_observed_cause_not_established',source_entry=entry,
        source_files_sha256={str(f.relative_to(ROOT)):sha(f) for f in [dest/'raw_hidden.json',dest/'raw_logits.json',dest/'validation.json',
            dest/'limits.json',dest/'replay.log',match/entry['full_input_file'],match/entry['file']]},
        original_status_and_lock_preserved=True,no_tolerance_relaxed=True,performance_samples_added=0)


def tree_differences(a,b,path='observation'):
    if a==b:return []
    assert a[0]==b[0],path
    if a[0]=='dict':
        aa,bb=dict(a[1]),dict(b[1]);assert aa.keys()==bb.keys()
        return [r for name in aa for r in tree_differences(aa[name],bb[name],path+'.'+name)]
    if a[0] in ('list','tuple'):
        assert len(a[1])==len(b[1])
        return [r for i,(x,y) in enumerate(zip(a[1],b[1])) for r in tree_differences(x,y,path+f'[{i}]')]
    if a[0]=='array':
        assert a[:3]==b[:3]
        import struct
        dtype=a[1];fmt={'f4':'f','f8':'d','i4':'i','i8':'q','u1':'B','b1':'?'}[dtype[1:]]
        x=[v[0] for v in struct.iter_unpack(('<' if dtype[0]=='|' else dtype[0])+fmt,bytes.fromhex(a[3]))]
        y=[v[0] for v in struct.iter_unpack(('<' if dtype[0]=='|' else dtype[0])+fmt,bytes.fromhex(b[3]))]
        return [dict(path=path,shape=a[2],changed_elements=sum(u!=v for u,v in zip(x,y)),
            changes=[dict(flat_index=i,A=u,TF2F=v) for i,(u,v) in enumerate(zip(x,y)) if u!=v])]
    return [dict(path=path,A=a,TF2F=b)]


def main():
    os.environ['SSL_CERT_FILE']=certifi.where();socket.setdefaulttimeout(30)
    started=stamp();p=plan();tok=token()
    state=read(CAMPAIGN/'controller_state.json');watch=read(CAMPAIGN/'watcher_start.json')
    assert state['status']=='failed_stopped_new_starts' and state['completed_jobs']==[1,2,3,4] and state['failed_jobs']==[5]
    assert not state['active_jobs'] and not state['pending_jobs']
    save(HERE/'controller_snapshot.json',state);save(HERE/'failure_snapshot.json',read(CAMPAIGN/'job05/failure_report.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:observations=list(pool.map(lambda j:observe(j,tok),p['jobs']))
    inputs=[]
    for slug,version in [('defence-ai4',2),('defence-ai11',1),('defence-ai114',1),('defence-ai98',1)]:
        meta=get(API+'/kernels/pull?'+query(slug),tok)['metadata'];status=get(API+'/kernels/status?'+query(slug),tok)
        assert meta['currentVersionNumber']==version and status['status']=='complete'
        save(HERE/'live_api'/slug/'metadata.json',meta);save(HERE/'live_api'/slug/'status.json',status)
        inputs.append(dict(kernel=OWNER+'/'+slug,version=version,status='complete'))
    save(HERE/'live_api_verification.json',dict(observed_at=stamp(),jobs=observations,inputs=inputs,manual_post_count=0,certificate_verification=True))
    reports=[];inventories=[];runs={}
    for job in p['jobs']:
        run,checked=inventory(job,'error' if job['job']==5 else 'complete');runs[job['job']]=run;inventories.append(checked)
        if job['job']!=5:
            report=verify_job(job);assert report==read(CAMPAIGN/job['name']/'recovery_report.json')
            save(HERE/'verified_jobs'/(job['name']+'.json'),report);reports.append(report)
        print('原票の全SHA・独立検査:',job['name'],'error保持' if job['job']==5 else '合格',flush=True)
    ag=aggregate(reports,p);assert ag==read(CAMPAIGN/'aggregate.json')
    failure=failed_details(runs[5],p,runs[3]);save(HERE/'failed_replay_analysis.json',failure)
    observations=[];cpus=[]
    for index,job in enumerate((1,3,4)):
        run=runs[job];summary=read(run/'summary.json');data={}
        for row in summary['matches']:
            dest=run/row['directory'];entry=read(dest/'feedback_capture_manifest.json')['snapshots'][0]
            data[row['variant']]=(entry,read(dest/entry['full_input_file']))
            cpus.append(cpu_brief(dest/'cpu_model_environment.json'))
        a,b=data['A'],data['TF2F']
        differences=tree_differences(a[1]['observation'],b[1]['observation'])
        observations.append(dict(condition_index=index,condition=p['conditions'][index]['condition'],
            A_remaining=parent_values(a[1]['observation'])[17],TF2F_remaining=parent_values(b[1]['observation'])[17],
            hidden_before_equal=a[0]['hidden_sha256']==b[0]['hidden_sha256'],
            rng_before_equal=a[0]['rng_before_sha256']==b[0]['rng_before_sha256'],
            observation_equal=a[0]['observation_sha256']==b[0]['observation_sha256'],full_input_differences=differences))
    save(HERE/'captured_input_comparison.json',observations)
    for path in (runs[2]/'replays').rglob('cpu_model_environment.json'):cpus.append(cpu_brief(path))
    cpus.append(cpu_brief(runs[5]/'replays/condition01/A_original/cpu_model_environment.json'))
    save(HERE/'cpu_comparison.json',cpus)
    ended={}
    for name in ('controller_pid','caffeinate_pid'):
        try:os.kill(watch[name],0)
        except ProcessLookupError:ended[name]=True
        else:ended[name]=False
    assert all(ended.values())
    wall=(datetime.fromisoformat(state['observed_at'])-datetime.fromisoformat(watch['started_at'])).total_seconds()
    result=dict(status='all_outputs_recovered_partial_replay_failed',started_at=started,finished_at=stamp(),campaign_id=p['campaign_id'],
        capture_matches_verified=6,captured_states_verified=6,capture_match_errors=0,replay_inferences_verified=4,
        replay_inferences_planned=12,replay_inferences_attempted=5,replay_inferences_failed=1,replay_inferences_unattempted=7,
        remaining_unverified_inferences=8,verified_conditions=1,all_three_conditions_complete=False,
        raw_files=sum(i['files'] for i in inventories),raw_bytes=sum(i['bytes'] for i in inventories),inventories=inventories,
        performance_samples_added=0,selection_status='no_candidate_selected',automatic_adoption=False,
        controller_ended_at=state['observed_at'],watcher_elapsed_seconds=wall,processes_ended=ended,
        active_jobs=[],pending_jobs=[],manual_post_count=0,local_model_started=False,snapshot_loaded_locally=False,
        max_capture_action_seconds=max(m['channel']['max_conservative_action_seconds'] for r in reports for m in r['matches']),
        max_capture_rss_gib=max(m['peak_rss_bytes'] for r in reports for m in r['matches'])/1024**3,
        max_successful_replay_action_seconds=max(read(f)['action_seconds'] for f in (runs[2]/'replays').rglob('limits.json')),
        max_successful_replay_rss_gib=max(read(f)['peak_rss_bytes'] for f in (runs[2]/'replays').rglob('limits.json'))/1024**3,
        first_condition_result=reports[1]['replay_results'][0]['check'],aggregate=ag,
        reports_sha256={str(r['job']):sha(HERE/'verified_jobs'/f"job{r['job']:02d}.json") for r in reports},
        proof_sha256={n:sha(HERE/n) for n in ('live_api_verification.json','failed_replay_analysis.json',
            'captured_input_comparison.json','cpu_comparison.json','controller_snapshot.json','failure_snapshot.json')})
    save(HERE/'verification.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('inventories','aggregate','reports_sha256')},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
