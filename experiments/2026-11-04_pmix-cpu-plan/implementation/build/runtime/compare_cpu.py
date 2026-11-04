"""固定カードの一組を同CPUのfresh processesで実行し、完全回収可能な原票を残す。"""
import argparse
from datetime import datetime,timezone
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from pool_data import read,save,sha,materialize,blocks,jobs,verify_binding,validate_job


def prepare(plan_dir,track,stage,binding,output):
    verify_binding(binding)
    if binding['authorized_stage']!=[track,stage]: raise ValueError('stage evidence binding missing')
    if stage in ('inherited_behavior','final_zip'):
        raise ValueError('use existing NR1 behavior runner / separate final ZIP gate')
    groups=blocks(Path(plan_dir)/'cards.csv',track,stage)
    schedule=[[groups[0]]]+jobs(groups[1:]) if len(groups)>1 else [[groups[0]]]
    if track=='T1' and stage!='adapter_baseline' and set(binding['trained'])!={'A','B'}:
        raise ValueError('both learned checkpoints must be bound before CPU scores')
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    cap=(2*1024**3-binding.get('prior_output_bytes',0))//len(schedule)
    if cap<2*1024**2: raise ValueError('remaining output lease too small')
    for i,group in enumerate(schedule,1):
        save(output/f'job{i:03d}.json',dict(job=i,track=track,stage=stage,blocks=group,
             binding_sha256=binding['binding_sha256'],max_parallel=4,requires_first_job_recovery=i>1,
             output_lease_bytes=cap))
    return len(schedule)


def run_job(job_path,base_repo,out,binding,stage_started_utc,deadline,first_recovery=None):
    if sys.version_info[:2]!=(3,10) or sys.platform!='linux': raise RuntimeError('Kaggle Linux Python3.10 only')
    from cpu_runtime import run
    from check_block import verify_block
    job=read(job_path);out=Path(out);base_repo=Path(base_repo)
    verify_binding(binding)
    validate_job(job)
    if job['binding_sha256']!=binding['binding_sha256']: raise ValueError('job binding mismatch')
    if [job['track'],job['stage']]!=binding['authorized_stage']:
        raise ValueError('stage not authorized by evidence binding')
    if job['requires_first_job_recovery']:
        if first_recovery is None: raise ValueError('first block requires API/raw recovery before continuation')
        gate=read(first_recovery)
        if gate.get('status')!='api_and_all_files_verified' or gate.get('binding_sha256')!=binding['binding_sha256'] or gate.get('job')!=1:
            raise ValueError('first-job recovery binding mismatch')
        if gate['stage_started_utc']!=stage_started_utc: raise ValueError('stage clock reset forbidden')
    if out.exists(): raise RuntimeError('fresh output required; failed cards are not retried')
    out.mkdir(parents=True);save(out/'job.json',job);save(out/'binding.json',binding)
    hard_hours=48 if job['stage']=='confirmation' else 24
    elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(stage_started_utc)).total_seconds()
    if elapsed<0: raise ValueError('future campaign clock')
    deadline=min(deadline,time.monotonic()+hard_hours*3600-elapsed)
    state=dict(status='running',completed_blocks=[],active_match=None,stage_started_utc=stage_started_utc,
               native_verified_matches=0,performance_samples_added=0)
    save(out/'summary.json',state)
    completed_cards=0
    try:
        for group in job['blocks']:
            # 1800秒/試合と検査/保存5分が残らなければ、完全な一組を開始しない。
            if time.monotonic()+1800*len(group)+300>deadline:
                state['status']='pending_unstarted_blocks';break
            dirs=[]
            for card in group:
                dest=out/'matches'/card['card_id'];dest.mkdir(parents=True)
                save(dest/'card.json',card);state['active_match']=card['card_id'];save(out/'summary.json',state)
                used=sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
                remaining=job['output_lease_bytes']-used
                if remaining<=0 or shutil.disk_usage(out).free<16*1024**3:
                    raise RuntimeError('output budget/reserve exceeded')
                with tempfile.TemporaryDirectory(prefix='pool_card_',dir='/tmp') as temporary:
                    work=Path(temporary);projection=materialize(base_repo,work,card,binding)
                    worker_spec=dict(projection=projection,remaining_output_bytes=2*1024**3,
                                     match_output_cap_bytes=remaining//(sum(map(len,job['blocks']))-completed_cards))
                    save(dest/'worker_spec.json',worker_spec)
                    env=dict(os.environ,PYTHONHASHSEED=str(card['seed']),CUDA_VISIBLE_DEVICES='',
                        OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',
                        PYTHONDONTWRITEBYTECODE='1',MPLBACKEND='Agg',POOL_SESSION=out.parent.name,
                        PYTHONPATH=os.pathsep.join([str(work),str(Path(__file__).parent)]))
                    run([sys.executable,str(Path(__file__).with_name('pool_worker.py')),str(dest.resolve()),
                         str((dest/'card.json').resolve()),str((dest/'worker_spec.json').resolve())],
                        dest/'match.log',timeout=1800,deadline=deadline,cwd=work,env=env)
                completed_cards+=1
                dirs.append(dest)
            report=verify_block(dirs,group)
            save(out/f"block_{len(state['completed_blocks'])+1:03d}.json",report)
            state['completed_blocks'].append(group[0]['block_id']);state['active_match']=None
            state['native_verified_matches']+=len(group);save(out/'summary.json',state)
            if sum(p.stat().st_size for p in out.rglob('*') if p.is_file())>job['output_lease_bytes']:
                raise RuntimeError('leased output budget exceeded')
        else: state['status']='complete_pending_api_recovery'
    except BaseException as exc:
        state.update(status='failed',failure=type(exc).__name__+': '+str(exc));raise
    finally:
        save(out/'summary.json',state)
        save(out/'inventory.json',{str(p.relative_to(out)):dict(sha256=sha(p),bytes=p.stat().st_size)
            for p in out.rglob('*') if p.is_file() and p.name!='inventory.json'})
    return state


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('job');p.add_argument('base_repo');p.add_argument('out');p.add_argument('binding')
    p.add_argument('--stage-started-utc',required=True);p.add_argument('--notebook-seconds-left',type=float,required=True)
    p.add_argument('--first-recovery')
    a=p.parse_args()
    run_job(Path(a.job),Path(a.base_repo),Path(a.out),read(a.binding),a.stage_started_utc,time.monotonic()+a.notebook_seconds_left,a.first_recovery)
