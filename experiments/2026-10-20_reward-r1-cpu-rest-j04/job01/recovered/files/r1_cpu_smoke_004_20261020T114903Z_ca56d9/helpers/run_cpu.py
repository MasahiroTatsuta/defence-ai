"""初回3戦の同CPU/fresh process実行。ローカルRay/モデル起動を禁止する。"""
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from pool_data import read, save, sha, verify_binding
from projection import materialize


def run_job(out, base, spec, job, deadline):
    if sys.platform != 'linux' or sys.version_info[:2] != (3,10):
        raise RuntimeError('Kaggle Linux Python3.10 only')
    from cpu_runtime import run
    from check_block import verify_block
    if (job['id'] not in ('cpu_smoke_002','cpu_smoke_003','cpu_smoke_004','cpu_smoke_005')
        or job['requires'] != ['cpu_smoke_001'] or job['phase'] != 'cpu_smoke'
        or job != next(j for j in spec['jobs'] if j['id']==job['id'])):
        raise ValueError('only frozen remaining smoke cards authorized')
    binding = spec['cpu_binding']; verify_binding(binding)
    out, base = Path(out), Path(base)
    out.mkdir(exist_ok=False)
    state = dict(status='running', performance_samples_added=0, completed_blocks=[])
    save(out/'summary.json',state)
    try:
        for block_index,group in enumerate(job['blocks'],1):
            if deadline - time.monotonic() < len(group)*1800+300:
                raise TimeoutError('insufficient time for full cold triple')
            destinations=[]
            for card in group:
                dest=out/'matches'/card['card_id']; dest.mkdir(parents=True)
                save(dest/'card.json',card)
                used=sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
                if shutil.disk_usage(out).free < 10*1024**3 or used >= job['output_lease_bytes']:
                    raise RuntimeError('storage reserve or lease exceeded')
                with tempfile.TemporaryDirectory(prefix='r1_cpu_') as temp:
                    work=Path(temp)
                    projection=materialize(base,work,card,binding)
                    # Streamのcounterは非圧縮bytes。圧縮出力leaseとは別の診断上限。
                    worker=dict(projection=projection, remaining_output_bytes=2*1024**3,
                                match_output_cap_bytes=job['output_lease_bytes']-used)
                    save(dest/'worker_spec.json',worker)
                    env=dict(os.environ,CUDA_VISIBLE_DEVICES='',PYTHONHASHSEED=str(card['seed']),
                        OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',
                        PYTHONDONTWRITEBYTECODE='1',POOL_SESSION=out.parent.name,
                        PYTHONPATH=os.pathsep.join((str(work),str(base),str(Path(__file__).parent))))
                    started=time.monotonic()
                    run([sys.executable,'-B',str(Path(__file__).with_name('pool_worker.py')),str(dest.resolve()),
                        str((dest/'card.json').resolve()),str((dest/'worker_spec.json').resolve())],
                        dest/'match.log',timeout=1800,deadline=deadline,cwd=work,env=env)
                    save(dest/'wall.json',dict(seconds=time.monotonic()-started))
                destinations.append(dest)
            checked=verify_block(destinations,group)
            save(out/f'block_{block_index:03d}.json',checked)
            state['completed_blocks'].append(group[0]['block_id'])
        state['status']='complete_pending_api_recovery'
    except BaseException as exc:
        state.update(status='failed',reason=type(exc).__name__+': '+str(exc)); raise
    finally:
        save(out/'summary.json',state)
        save(out/'inventory.json',{str(p.relative_to(out)):dict(bytes=p.stat().st_size,sha256=sha(p))
            for p in out.rglob('*') if p.is_file() and p!=out/'inventory.json'})


if __name__=='__main__':
    out,base,spec,job=map(Path,sys.argv[1:5])
    run_job(out,base,read(spec),read(job),float(sys.argv[5]))
