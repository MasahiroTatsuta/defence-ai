"""許可された初回比較2戦→回収ゲート後の同方策中立性2戦。"""
import argparse
from datetime import datetime,timezone
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from contract import HERE,native_only,read,save,sha,verify_build


def inventory(root):
    root=Path(root)
    return {str(p.relative_to(root)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in root.rglob('*') if p.is_file() and p!=root/'inventory.json'}


def run(base,output,job_path,allocation_path,candidate):
    native_only();plan=verify_build();job=read(job_path);allocation=read(allocation_path)
    if job['id'] not in {c['job_id'] for c in plan['cards']} or job['cards']!=[c for c in plan['cards'] if c['job_id']==job['id']]:raise ValueError('remaining ten only')
    if allocation['status']!='reserved' or allocation['plan_sha256']!=sha(HERE/'plan.json') or allocation['build_manifest_sha256']!=sha(HERE/'build_manifest.json'):raise ValueError('unbound resource reservation')
    if allocation['total_reserved_bytes']>plan['total_output_cap_bytes']:raise ValueError('whole study cap')
    components=allocation['components']
    if set(components)!=set(plan['minimum_reservations'])|{'normal_jobs'} or sum(components.values())!=allocation['total_reserved_bytes']:raise ValueError('reservation sum/fields differ')
    if any(type(v) is not int or v<0 for v in components.values()) or any(components[k]<v for k,v in plan['minimum_reservations'].items()) or components['normal_jobs']<job['all_raw_lease_bytes']:raise ValueError('all-future/raw/retry reservation insufficient')
    remaining=(datetime.fromisoformat(allocation['deadline_utc'])-datetime.now(timezone.utc)).total_seconds()
    if remaining<len(job['cards'])*plan['per_match_seconds']+300:raise TimeoutError('full cold pair reserve unavailable')
    deadline=time.monotonic()+remaining
    base=Path(base).resolve();output=Path(output).resolve();candidate=Path(candidate).resolve()
    if output.exists():raise ValueError('fresh output required')
    if shutil.disk_usage(output.parent).free<plan['min_free_bytes']:raise RuntimeError('free-space reserve unavailable')
    output.mkdir();save(output/'plan.json',plan);save(output/'recording_open.json',dict(token=output.name,new_recording=True))
    state=dict(status='running',native_completed_matches=0,job_id=job['id'],performance_samples_added=0,failure=None);save(output/'state.json',state)
    sys.path.insert(0,str(HERE/'build/runtime'))
    from cpu_runtime import run as child
    from range_package import materialize,prepare,inspect_zip
    from checks import check_job
    from compress_records import finish,verify
    binding=read(HERE/'binding.json');paths=[]
    try:
        with tempfile.TemporaryDirectory(prefix='range_zip_rebuild_') as temp:
            package_proof=prepare(base,Path(temp),plan,binding)
        package_proof['actual_candidate_source']='fully recovered main candidate publication Input'
        if sha(candidate)!=plan['zip_sha256_by_arm']['O1_raw']:raise ValueError('actual candidate ZIP differs')
        save(output.parent/'package_proof.json',package_proof)
        for card in job['cards']:
            dest=output/card['card_id'];dest.mkdir();save(dest/'card.json',card)
            with tempfile.TemporaryDirectory(prefix='range_cold_') as folder:
                work=Path(folder);projected=materialize(base,work,card,binding,plan,candidate)
                current=sum(p.stat().st_size for p in output.rglob('*') if p.is_file())
                remaining_cap=job['failure_native_cap_bytes']-job['native_auxiliary_reserved_bytes']-current-2*1024**2
                if remaining_cap<=2*1024**2:raise RuntimeError('precompression full-raw reserve exhausted')
                save(dest/'worker_spec.json',dict(projection=projected,remaining_output_bytes=plan['uncompressed_match_cap_bytes'],
                    match_output_cap_bytes=min(plan['per_match_cap_bytes'],remaining_cap),implementation_root=str(HERE),plan_sha256=sha(HERE/'plan.json'),base_repo=str(base)))
                env=dict(os.environ,PYTHONHASHSEED=str(card['seed']),CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',MPLBACKEND='Agg',POOL_SESSION=output.name,PYTHONPATH=os.pathsep.join((str(work),str(HERE),str(HERE/'build/runtime'))))
                match_started=time.monotonic()
                child([sys.executable,'-B',str(HERE/'build/runtime/pool_worker.py'),str(dest),str(dest/'card.json'),str(dest/'worker_spec.json')],dest/'match.log',timeout=plan['per_match_seconds'],deadline=deadline,cwd=work,env=env)
            save(dest/'parent_wall.json',dict(seconds=time.monotonic()-match_started,scope='child invocation through exit and temporary worker cleanup',post_match_only=True))
            paths.append(dest);state['native_completed_matches']+=1;save(output/'state.json',state)
        report=check_job(output,job);save(output/'native_checks_before_compression.json',report)
        state['status']='matches_complete_pending_compression';save(output/'state.json',state)
        finish(output,output.name);verify(output)
        after=check_job(output,job)
        if report!=after:raise ValueError('compression changed derived result')
        save(output/'native_checks.json',after)
        if sum(p.stat().st_size for p in output.rglob('*') if p.is_file())>job['output_lease_bytes']-job['native_auxiliary_reserved_bytes']:raise RuntimeError('native output lease exhausted')
        state['status']='native_complete_pending_api_recovery'
    except BaseException as exc:
        state.update(status='failed',failure=type(exc).__name__+': '+str(exc));raise
    finally:
        save(output/'state.json',state);save(output/'inventory.json',inventory(output))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--base',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);parser.add_argument('--job',type=Path,required=True);parser.add_argument('--allocation',type=Path,required=True);parser.add_argument('--candidate',type=Path,required=True);args=parser.parse_args()
    run(args.base,args.out,args.job,args.allocation,args.candidate)
