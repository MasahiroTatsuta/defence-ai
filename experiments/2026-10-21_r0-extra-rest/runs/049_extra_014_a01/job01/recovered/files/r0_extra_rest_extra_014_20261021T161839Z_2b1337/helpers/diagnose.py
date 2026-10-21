"""同CPUの通常C0/詳細計時C0を各一度完走し、中立性と時間内訳を保存。"""
import argparse,gzip,math,os,sys,tempfile,time
from pathlib import Path
from pool_data import read,save,sha,materialize
from cpu_runtime import run
from timing_components import union_seconds

def examine(dest,card):
    from check_result import check_result
    from check_block import stream
    dest=Path(dest);m=read(dest/'metrics.json');check_result(dest,card)
    if m['card']!=card or not m['completed'] or m['failure'] or m['pending_deploy_records'] or m['live_nr1'] or m['adapter_opponent']:raise ValueError('failed/changed diagnostic card')
    for item in m['streams']:stream(dest/item['file'],item)
    t=read(dest/'trace_manifest.json');truth=read(dest/'truth_manifest.json')
    if not t['completed'] or not truth['completed']:raise ValueError('incomplete trace')
    stream(dest/'trace.jsonl.gz',dict(frames=t['frames'],bytes=t['uncompressed_bytes'],sha256=t['trace_sha256']));stream(dest/'truth_events.jsonl.gz',truth['events'])
    calls=0;cold={'Red':0,'Blue':0}
    with gzip.open(dest/'common.jsonl.gz','rt') as f:
        for line in f:
            r=__import__('json').loads(line)
            if r['kind'] in ('invalid_nn','policy_failure'):raise ValueError('invalid NN')
            if r['kind']=='policy' and r['policy_kind']=='L50' and not r['done']:
                calls+=1;v=r['forward'];color=next(c for c in cold if r['agent'].startswith(c));cold[color]+=bool(r['cold_model'])
                if not v['valid'] or v['hidden_elements']!=512 or sum(v['counts'].values())!=37:raise ValueError('NN evidence mismatch')
    if cold!={'Red':1,'Blue':1}:raise ValueError('warmup/repeated cold load')
    violations=[]
    for color in cold:
        for i,v in enumerate(m['conservative_team_seconds'][color]):
            if not math.isfinite(v) or v<0:raise ValueError('invalid legacy duration')
            if v>=3:violations.append(dict(color=color,index=i,legacy_upper=v,official=m['team_action_seconds'][color][i]))
    return dict(card=card,completed=True,official_three_seconds=True,rss_bytes=m['peak_rss_bytes'],nn_calls=calls,cold_loads=cold,
        actual_max=max(max(v) for v in m['team_action_seconds'].values()),legacy_max=max(max(v) for v in m['conservative_team_seconds'].values()),legacy_violations=violations)

def verify_pair(destinations,cards):
    from behavior_check import equal_stream
    destinations=list(map(Path,destinations));reports=[examine(d,c) for d,c in zip(destinations,cards)]
    meta=[read(d/'metrics.json') for d in destinations];trace=[read(d/'trace_manifest.json') for d in destinations]
    for key in ('python_version','python_executable','cpu_identity','cpu_affinity','worker_session','torch_config','torch_threads','torch_interop_threads','deterministic_algorithms','initial_rng','final_rng'):
        if meta[0][key]!=meta[1][key]:raise ValueError('diagnostic same CPU/RNG mismatch '+key)
    for key in ('initial_state_sha256','config_sha256'):
        if trace[0][key]!=trace[1][key]:raise ValueError('diagnostic physical mismatch')
    exact={n:equal_stream(*destinations,n) for n in ('common.jsonl.gz','trace.jsonl.gz','truth_events.jsonl.gz')}
    rows=[]
    for color in ('Red','Blue'):
        values=meta[1]['timing_component_seconds'][color]
        if len(values)!=len(meta[1]['team_action_seconds'][color]):raise ValueError('missing component intervals')
        for i,row in enumerate(values):
            if row['official']!=meta[1]['team_action_seconds'][color][i] or row['legacy_upper_bound']+row['decomposition_bookkeeping_seconds']!=meta[1]['conservative_team_seconds'][color][i]:raise ValueError('changed time gate')
            intervals=[row['official_interval'],row['trace_interval'],row['bookkeeping_interval']]+row['callback_intervals']+row['setup_intervals']+row['construction_intervals']+row['stream_intervals']+row['event_intervals']
            union=union_seconds(intervals);summed=sum(v['end']-v['start'] for v in intervals)
            phases={phase:sum(v['end']-v['start'] for v in row['callback_intervals'] if v['phase']==phase) for phase in ('reset','step','between_actions','idle')}
            if not math.isclose(sum(phases.values()),row['native_callbacks'],rel_tol=0,abs_tol=1e-9):raise ValueError('callback clock ledger mismatch')
            rows.append(dict(color=color,index=i,official=row['official'],legacy_upper=row['legacy_upper_bound'],
                captured_union=union,captured_interval_sum=summed,overlap_seconds=summed-union,native_phases=phases,
                original_native=sum(v['end']-v['start'] for v in row['native_original_intervals']),
                original_native_by_kind={kind:sum(v['end']-v['start'] for v in row['native_original_intervals'] if v['kind']==kind) for kind in ('makeObs','deploy','control')},
                setup=row['setup'],streams=row['streams'],events=row['events'],construction=row['construction']))
    return dict(status='passed',purpose='observer neutrality and completed diagnosis; legacy gate outcomes retained separately',cards=cards,matches=reports,
        same_cpu=True,initial_state_rng_equal=True,exact_comparison=exact,verification_python=list(sys.version_info[:3]),
        performance_samples_added=0,timing_rows=rows,old_274_reclassified=False,
        evidence_sha256={d.name+'/'+p.name:sha(p) for d in destinations for p in d.iterdir() if p.is_file()})

def main():
    jobpath,base_repo,out,bindingpath=map(Path,sys.argv[1:]);job=read(jobpath);binding=read(bindingpath)
    if sys.version_info[:2]!=(3,10) or sys.platform!='linux':raise RuntimeError('Kaggle Linux3.10 only')
    if out.exists():raise ValueError('fresh diagnostic output required')
    out.mkdir(parents=True);save(out/'job.json',job);save(out/'binding.json',binding)
    deadline=time.monotonic()+10000;group=job['blocks'][0];destinations=[]
    state=dict(status='running',completed_blocks=[],active_match=None,stage_started_utc=job['stage_started_utc'],native_verified_matches=0,performance_samples_added=0)
    save(out/'summary.json',state)
    try:
        for card in group:
            dest=out/'matches'/card['card_id'];dest.mkdir(parents=True);save(dest/'card.json',card);state['active_match']=card['card_id'];save(out/'summary.json',state)
            with tempfile.TemporaryDirectory(prefix='cold_timing_',dir='/tmp') as tmp:
                work=Path(tmp);projection=materialize(base_repo,work,card,binding);save(dest/'worker_spec.json',dict(projection=projection,remaining_output_bytes=2*1024**3,match_output_cap_bytes=job['output_lease_bytes']//3))
                env=dict(os.environ,PYTHONHASHSEED=str(card['seed']),CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',MPLBACKEND='Agg',POOL_SESSION=out.parent.name,PYTHONPATH=os.pathsep.join([str(work),str(Path(__file__).parent)]))
                worker='pool_worker.py' if card['timing_role']=='baseline' else 'pool_worker_profile.py'
                run([sys.executable,str(Path(__file__).with_name(worker)),str(dest.resolve()),str((dest/'card.json').resolve()),str((dest/'worker_spec.json').resolve())],dest/'match.log',timeout=1800,deadline=deadline,cwd=work,env=env)
            destinations.append(dest)
        report=verify_pair(destinations,group);save(out/'block_001.json',report)
        state.update(status='complete_pending_api_recovery',completed_blocks=[group[0]['block_id']],active_match=None,native_verified_matches=2)
    except BaseException as exc:state.update(status='failed',failure=type(exc).__name__+': '+str(exc));raise
    finally:
        save(out/'summary.json',state);save(out/'inventory.json',{str(p.relative_to(out)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in out.rglob('*') if p.is_file() and p!=out/'inventory.json'})
if __name__=='__main__':main()
