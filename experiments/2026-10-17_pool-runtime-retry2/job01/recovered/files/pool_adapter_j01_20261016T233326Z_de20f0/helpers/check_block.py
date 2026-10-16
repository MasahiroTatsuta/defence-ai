"""同CPUの2/3者と原票を検査。実対戦と同じPython3.10 workerで呼ぶ。"""
import gzip
import hashlib
from itertools import zip_longest
from pathlib import Path
import sys
from evidence import encoded,read,rows,save,sha
from check_result import check_result


def stream(path,expected):
    count=size=0;h=hashlib.sha256()
    with gzip.open(path,'rb') as f:
        for line in f:
            h.update(line);size+=len(line);count+=1
    if (count,size,h.hexdigest())!=(expected.get('rows',expected.get('frames')),expected['bytes'],expected['sha256']):
        raise ValueError('stream truncated/changed: '+str(path))


def verify_match(dest,card):
    dest=Path(dest);m=read(dest/'metrics.json')
    if m['card']!=card or read(dest/'card.json')!=card or not m['completed'] or m['failure'] is not None:
        raise ValueError('incomplete/mismatched card')
    checked=check_result(dest,card)
    if m['python_executable']!=sys.executable or m['pending_deploy_records']!=0:
        raise ValueError('wrong worker or unresolved deploy record')
    for color in ('Red','Blue'):
        times=m['conservative_team_seconds'][color]
        if len(times)!=len(m['team_action_seconds'][color]) or not times or not all(0<=x<3 for x in times):
            raise ValueError('conservative cold/native/recording action time exceeds limit')
    if m['torch_threads']!=1 or not m['cpu_identity']['model name'] or not m['cpu_identity']['flags']:
        raise ValueError('CPU execution identity missing')
    for item in m['streams']: stream(dest/item['file'],item)
    trace=read(dest/'trace_manifest.json');truth=read(dest/'truth_manifest.json')
    if not trace['completed'] or not truth['completed']: raise ValueError('incomplete physical trace')
    stream(dest/'trace.jsonl.gz',dict(frames=trace['frames'],bytes=trace['uncompressed_bytes'],sha256=trace['trace_sha256']))
    stream(dest/'truth_events.jsonl.gz',truth['events'])
    common=list(rows(dest/'common.jsonl.gz'))
    calls=[r for r in common if r['kind']=='policy' and r['policy_kind']=='L50' and not r['done']]
    policies={(r['time'],r['agent']):r for r in calls}
    controls={(r['time'],r['agent']):r for r in common if r['kind']=='control'}
    if len(policies)!=len(calls): raise ValueError('duplicate policy call')
    l50_colors={card['color']}
    if card['opponent']=='FrozenL50': l50_colors|={'Red','Blue'}
    for color in l50_colors:
        selected=[r for r in calls if r['agent'].startswith(color)]
        if not selected or sum(r['cold_model'] for r in selected)!=1:
            raise ValueError('missing/repeated cold model load per Policy/team')
    if not all(r.get('forward',{}).get('valid') and r['forward']['hidden_elements']==512
               and sum(r['forward']['counts'].values())==37 for r in calls):
        raise ValueError('missing valid forward/hidden evidence')
    changed=[];decision_keys=set()
    from behavior_check import check_decision
    for row in rows(dest/'decisions.jsonl.gz'):
        if card['variant']!='NR1' or row['team']!=card['color']:
            raise ValueError('NR1 hook applied outside focal candidate')
        key=(row['time'],row['agent'])
        if key in decision_keys or key not in policies or policies[key]['action_sha256']!=row['original_action_sha256']:
            raise ValueError('NN/deploy decision mismatch')
        decision_keys.add(key)
        if check_decision(row,True): changed.append(row['time'])
        weapon=controls[key]['commands'][row['asset']]['weapon']
        if weapon['launch']!=row['native_fire_flag'] or weapon['target']['truth']!=row['native_target_id']:
            raise ValueError('actual command target mismatch')
    if card['variant']=='NR1' and decision_keys!={k for k in policies if k[1].startswith(card['color'])}:
        raise ValueError('missing/extra focal NR1 decision')
    if m['live_nr1']!=(card['variant']=='NR1'):
        raise ValueError('candidate hook mismatch')
    return dict(card=card,checked=checked,live_changes=len(changed),first_intervention=min(changed) if changed else None,
                result_sha256=sha(dest/'0/validation_results.json'),metrics_sha256=sha(dest/'metrics.json'))


def verify_block(destinations,cards):
    destinations=list(map(Path,destinations))
    if len(cards) not in (2,3) or len(cards)!=len(destinations): raise ValueError('complete pair/triple required')
    if len({c['block_id'] for c in cards})!=1: raise ValueError('mixed card blocks')
    reports=[verify_match(d,c) for d,c in zip(destinations,cards)]
    meta=[read(d/'metrics.json') for d in destinations]
    for m in meta[1:]:
        for field in ('python_version','python_executable','cpu_identity','cpu_affinity','worker_session',
                      'torch_config','torch_threads','torch_interop_threads','deterministic_algorithms','initial_rng'):
            if m[field]!=meta[0][field]: raise ValueError('same-CPU/RNG block mismatch: '+field)
    traces=[read(d/'trace_manifest.json') for d in destinations]
    for t in traces[1:]:
        for key in ('initial_state_sha256','config_sha256'):
            if t[key]!=traces[0][key]: raise ValueError('initial physical/config mismatch')
    reset_rng=[]
    for d in destinations:
        found=[r['rng'] for r in rows(d/'common.jsonl.gz') if r['kind']=='reset_rng']
        if len(found)!=1: raise ValueError('exactly one fresh reset required')
        reset_rng.append(found[0])
    if any(r!=reset_rng[0] for r in reset_rng): raise ValueError('reset RNG mismatch')
    exact=None
    from behavior_check import equal_stream,prefix
    if cards[0]['stage']=='adapter_baseline':
        exact={name:equal_stream(*destinations,name) for name in ('common.jsonl.gz','trace.jsonl.gz','truth_events.jsonl.gz')}
        if meta[0]['final_rng']!=meta[1]['final_rng']: raise ValueError('adapter final RNG mismatch')
        a,b=(read(d/'0/validation_results.json') for d in destinations)
        fields=('scores','endReason','numAlives','step_count','diagnostics','error','red_error_message','blue_error_message')
        da,=a['details'].values();db,=b['details'].values()
        if encoded({k:da[k] for k in fields})!=encoded({k:db[k] for k in fields}) or any(a[k]!=b[k] for k in ('status','own','win','loss','draw')):
            raise ValueError('adapter semantic result mismatch')
    elif {c['variant'] for c in cards}=={'C0','NR1'}:
        ids={c['variant']:i for i,c in enumerate(cards)}
        ref,live=(destinations[ids[v]] for v in ('C0','NR1'))
        first=reports[ids['NR1']]['first_intervention']
        if first is None:
            exact={name:equal_stream(ref,live,name) for name in ('common.jsonl.gz','trace.jsonl.gz','truth_events.jsonl.gz')}
        else: exact=prefix(ref,live,first)
    return dict(status='passed',block_id=cards[0]['block_id'],cards=cards,matches=reports,
        same_cpu=True,initial_state_rng_equal=True,exact_comparison=exact,verification_python=list(sys.version_info[:3]),
        verification_executable=sys.executable,performance_samples_added=0,
        cpp_rng_internal_state_captured=False,
        evidence_sha256={str(d.name)+'/'+p.name:sha(p) for d in destinations for p in d.iterdir() if p.is_file()})


if __name__=='__main__':
    if sys.version_info[:2]!=(3,10): raise RuntimeError('verification requires same Python3.10')
    job_path,root,output=map(Path,sys.argv[1:]);job=read(job_path)
    result=verify_block([root/c['card_id'] for c in job['cards']],job['cards']);save(output,result)
