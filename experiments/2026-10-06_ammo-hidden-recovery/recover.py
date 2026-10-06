"""GET-only final recovery and full lossless recheck. No local ML or pickle."""
from pathlib import Path
import hashlib
import json
import math
import os
import socket
import sys
import certifi

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CAMPAIGN=ROOT/'experiments/2026-10-06_ammo-hidden-diagnostic'
OLD=ROOT/'experiments/2026-10-05_tf2f-ammo-diagnostic'
sys.path.insert(0,str(CAMPAIGN))
from campaign_common import plan,read,save,sha
from remote import current,token,fetch_files,OWNER,stamp,API,get,query
from verify_campaign import verify_job,aggregate
from logits_check import decode_array,check_hidden_tree

def difference(expected,actual,hidden=False):
    decode=check_hidden_tree if hidden else decode_array
    a,ah=decode(expected);b,bh=decode(actual)
    assert len(a)==len(b)
    finite=[abs(x-y) for x,y in zip(a,b) if math.isfinite(x) and math.isfinite(y)]
    return dict(equal=expected==actual,expected_sha256=ah,actual_sha256=bh,elements=len(a),
        changed_elements=sum(x!=y for x,y in zip(a,b)),max_absolute_finite_difference=max(finite),
        nonfinite_pattern_equal=all((math.isfinite(x),x if not math.isfinite(x) else None)==
            (math.isfinite(y),y if not math.isfinite(y) else None) for x,y in zip(a,b)))

def alive(pid):
    try:os.kill(pid,0)
    except ProcessLookupError:return False
    return True

def main():
    os.environ['SSL_CERT_FILE']=certifi.where();socket.setdefaulttimeout(30)
    p=plan();job=p['jobs'][0];tok=token();dest=CAMPAIGN/job['name']/'recovered'
    status,pulled=current(job,tok)
    assert status['status']=='complete'
    state=read(CAMPAIGN/'controller_state.json')
    assert state['status']=='complete' and not state['active_jobs'] and not state['pending_jobs'] and not state['failed_jobs']
    files,log=fetch_files(OWNER,job['slug'],tok)
    names=[f.get('fileName') or f.get('fileNameNullable') for f in files]
    names=[n for n in names if n.startswith(job['run_prefix']) and '/__pycache__/' not in n]
    inventory=read(dest/'inventory.json')
    assert set(names)=={n for n in inventory if not n.startswith('api/')}
    assert hashlib.sha256(log.encode()).hexdigest()==inventory['api/kernel-log.json']['sha256']
    # verify_job checks every inventory entry, settings, code, sources, weights and all typed NN evidence.
    report=verify_job(job)
    assert report==read(CAMPAIGN/job['name']/'recovery_report.json')
    ag=aggregate([report],p);assert ag==read(CAMPAIGN/'aggregate.json')
    run=dest/'files'/report['run_id'];summary=read(run/'summary.json')
    live=HERE/'live_api';save(live/'metadata.json',pulled['metadata']);save(live/'status.json',status)
    (live/'notebook.ipynb').write_text(pulled['blob']['source'])
    save(live/'output-index.json',[{k:v for k,v in f.items() if 'url' not in k.lower()} for f in files if (f.get('fileName') or f.get('fileNameNullable')) in set(names)])
    inputs=[]
    for slug,version in [('defence-ai4',2),('defence-ai11',1),('defence-ai118',1),('defence-ai120',1),('defence-ai121',1)]:
        meta=get(API+'/kernels/pull?'+query(slug),tok)['metadata'];s=get(API+'/kernels/status?'+query(slug),tok)
        assert meta['currentVersionNumber']==version and s['status']=='complete'
        save(live/slug/'metadata.json',meta);save(live/slug/'status.json',s)
        inputs.append(dict(slug=slug,version=version,status=s['status']))
    analyses={}
    old_failed=next((OLD/'job05/recovered/files').glob('cpu_ammo*'))/'replays/condition01/A_original'
    limits=[]
    for label in ('success_state','failed_state'):
        pin=next(x for x in p['states'] if x['condition_index']==(0 if label=='success_state' else 1) and x['variant']=='A')
        encoded=read(run/'sources'/pin['local_name']/'input.json')
        calls=report['diagnostic_results'][label]
        original=calls['original']
        rows={tag:dict(original_checks=value['original_checks'],
            hidden_vs_capture=difference(encoded['hidden_after'],value['hidden_after'],True),
            logits_vs_capture=difference(encoded['policy_logits'],value['policy_logits'])) for tag,value in calls.items()}
        if label=='failed_state':
            rows['original']['hidden_vs_old_failed']=difference(read(old_failed/'raw_hidden.json'),original['hidden_after'],True)
            rows['original']['logits_vs_old_failed']=difference(read(old_failed/'raw_logits.json'),original['policy_logits'])
        analyses[label]=dict(calls=rows,repeat_equal=calls['original']==calls['repeat'],
            monitored_repeat_equal=calls['monitored']==calls['monitored_repeat'],additional_monitor_neutral=calls['original']==calls['monitored'],
            source_cpu=read(run/'sources'/pin['local_name']/'source_cpu.json'))
        for tag in calls:limits.append(read(run/'diagnostics'/label/tag/'limits.json'))
    for f in (run/'replays').rglob('limits.json') if (run/'replays').exists() else []:limits.append(read(f))
    watch=read(CAMPAIGN/'watcher_start.json');pid_keys=[k for k in watch if 'pid' in k.lower()]
    process={k:dict(pid=watch[k],alive=alive(watch[k])) for k in pid_keys if type(watch[k]) is int}
    save(HERE/'controller_snapshot.json',state);save(HERE/'verified_job.json',report);save(HERE/'aggregate.json',ag)
    save(HERE/'hidden_analysis.json',analyses)
    verification=dict(status='passed',checked_at=stamp(),kernel=OWNER+'/'+job['slug'],version=1,kernel_id=pulled['metadata']['id'],
        run_id=run.name,raw_files_verified=len(inventory),raw_bytes_verified=sum(x['bytes'] for x in inventory.values()),
        inventory_sha256=sha(dest/'inventory.json'),source_and_settings_and_input_versions_verified=True,inputs=inputs,
        live_output_names_and_log_sha_equal=True,diagnostic_forward_calls_verified=8,remaining_ammo_calls_verified=report['replay_snapshots_verified'],
        total_ammo_calls_verified=ag['total_ammo_replay_inferences_verified'],diagnostic_gate=report['diagnostic_gate'],
        cpu_identity=report['cpu_identity'],max_action_seconds=max(x['action_seconds'] for x in limits),
        max_rss_gib=max(x['peak_rss_bytes'] for x in limits)/1024**3,processes=process,
        original_failure_preserved=read(OLD/'job05/recovered/status.json')['status']=='error' and (OLD/'job05/launch/post_once.lock').exists(),
        manual_post_count_during_recovery=0,performance_samples_added=0,selection_status='no_candidate_selected',
        tolerance_relaxed=False,proof_sha256={n:sha(HERE/n) for n in ('controller_snapshot.json','verified_job.json','aggregate.json','hidden_analysis.json')})
    save(HERE/'verification.json',verification)
    print('原票/実版/全入力・hidden・RNG・logits再検査:',verification['raw_files_verified'],'files',verification['raw_bytes_verified'],'bytes',flush=True)
    print('診断8回、残り弾数検証:',report['replay_snapshots_verified'],'/8、合計:',ag['total_ammo_replay_inferences_verified'],'/12',flush=True)
    print('完全一致ゲート:',report['diagnostic_gate'],flush=True)

if __name__=='__main__':main()
