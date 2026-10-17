"""ローカルstdlibだけの独立原票監査。native/ML読込みなし。"""
import argparse,ast,gzip,hashlib,json,math,sys,types
from pathlib import Path
from pool_data import read,save,sha,blocks
from recover import verify_api
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]

def audit_job(number):
    spec=read(HERE/'campaign.json');job=spec['jobs'][number-1];dest=HERE/f'job{number:02d}'
    report=verify_api(dest/'recovered',job,spec,ROOT/job['notebook'])
    if report!=read(dest/'recovery_report.json'):raise ValueError('API report changed')
    root=Path(report['run_root']);inner=root/'run'
    # 検証用helperを保存済みSHAと照合してから、純stdlibの原スコア検算だけを呼ぶ。
    source=(root/'helpers/check_result.py').read_text();ns={'__name__':'stdlib_result_auditor','__file__':str(root/'helpers/check_result.py')};exec(compile(source,ns['__file__'],'exec'),ns)
    matches=[]
    for group in job['blocks']:
        ms=[];traces=[];reset=[]
        for card in group:
            match=inner/'matches'/card['card_id'];m=read(match/'metrics.json');r=read(match/'0/validation_results.json')
            ns['check_result'](match,card)
            if m['card']!=card or read(match/'card.json')!=card or m['failure'] or not m['completed']:raise ValueError('failed/mixed card')
            if m['performance_samples_added']!=0 or m['live_nr1'] or m['adapter_opponent']:raise ValueError('unexpected behavior adapter')
            if m['pending_deploy_records']!=0:raise ValueError('pending deploy records')
            for color in ('Red','Blue'):
                a=m['team_action_seconds'][color];c=m['conservative_team_seconds'][color]
                if len(a)!=len(c) or not c or not all(math.isfinite(x) and 0<=x<3 for x in c):raise ValueError('cold plus overhead time limit')
            for stream in m['streams']:
                verify_stream(match/stream['file'],stream['rows'],stream['bytes'],stream['sha256'])
            trace=read(match/'trace_manifest.json');truth=read(match/'truth_manifest.json')
            if not trace['completed'] or not truth['completed']:raise ValueError('incomplete trace')
            verify_stream(match/'trace.jsonl.gz',trace['frames'],trace['uncompressed_bytes'],trace['trace_sha256'])
            s=truth['events'];verify_stream(match/'truth_events.jsonl.gz',s['rows'],s['bytes'],s['sha256'])
            calls=[];resets=[]
            with gzip.open(match/'common.jsonl.gz','rt') as f:
                for line in f:
                    row=json.loads(line)
                    if row['kind']=='reset_rng':resets.append(row['rng'])
                    if row['kind'] in ('policy_failure','invalid_nn'):raise ValueError('invalid policy/NN')
                    if row['kind']=='policy' and row['policy_kind']=='L50' and not row['done']:calls.append(row)
            if len(resets)!=1:raise ValueError('reset count')
            reset.append(resets[0]);seen=set();cold={c:0 for c in ('Red','Blue')}
            for row in calls:
                key=(row['time'],row['agent'])
                if key in seen:raise ValueError('duplicate NN call')
                seen.add(key);color=next(c for c in cold if row['agent'].startswith(c));cold[color]+=bool(row['cold_model'])
                forward=row['forward']
                if not forward['valid'] or forward['hidden_elements']!=512 or sum(forward['counts'].values())!=37:raise ValueError('invalid logits/hidden')
            expected={card['color']}
            if card['opponent']=='FrozenL50':expected={'Red','Blue'}
            if {c for c,n in cold.items() if n}!={c for c in expected} or any(cold[c]!=1 for c in expected):raise ValueError('cold load count mismatch')
            detail,=r['details'].values()
            matches.append(dict(card=card,scores=detail['scores'],win=r['win'],loss=r['loss'],draw=r['draw'],
                cold_loads=cold,nn_calls=len(calls),max_seconds=max(max(a) for a in m['team_action_seconds'].values()),
                max_conservative_seconds=max(max(a) for a in m['conservative_team_seconds'].values()),rss_bytes=m['peak_rss_bytes']))
            ms.append(m);traces.append(trace)
        for m,t,rs in zip(ms[1:],traces[1:],reset[1:]):
            for field in ('python_version','python_executable','cpu_identity','cpu_affinity','worker_session','torch_config','torch_threads','torch_interop_threads','deterministic_algorithms','initial_rng'):
                if m[field]!=ms[0][field]:raise ValueError('same CPU block identity: '+field)
            if rs!=reset[0] or any(t[k]!=traces[0][k] for k in ('initial_state_sha256','config_sha256')):raise ValueError('initial state/RNG mismatch')
    result=dict(status='passed',job=number,matches=matches,verified_matches=len(matches),performance_samples_added=0,
        api_report_sha256=sha(dest/'recovery_report.json'),independent_checks='raw score, exceptions, cold NN calls, all gzip streams, same CPU/RNG, candidate projections and full SHA/API')
    save(dest/'audit.json',result);return result

def verify_stream(path,count,size,pin):
    h=hashlib.sha256();n=b=0
    with gzip.open(path,'rb') as f:
        for line in f:n+=1;b+=len(line);h.update(line)
    if (n,b,h.hexdigest())!=(count,size,pin):raise ValueError('truncated/mutated compressed stream')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--job',type=int,choices=[1,2,3,4],required=True);a=p.parse_args()
    r=audit_job(a.job);print('独立原票監査合格:',a.job,r['verified_matches'])
