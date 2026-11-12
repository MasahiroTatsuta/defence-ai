"""Finish the pending audit, qualify the real notebook, then run the CPU-only stage."""
import ast,json,os,subprocess,sys,tempfile,time
from datetime import datetime,timezone
from common import HERE,ROOT,read,save,sha,stamp

def main():
 end=time.monotonic()+1800
 while not (HERE/'seed_binding.json').exists():
  if time.monotonic()>end:raise TimeoutError('seed snapshot closure did not finish')
  text=(HERE/'seed_finalize.log').read_text() if (HERE/'seed_finalize.log').exists() else ''
  if 'Traceback (most recent call last)' in text:raise RuntimeError('seed closure failed; original log retained')
  time.sleep(5)
 assert read(HERE/'seed_audit_summary.json')['status']=='passed'
 subprocess.run([sys.executable,str(HERE/'seed_range_supplement.py')],cwd=ROOT,check=True)
 assert read(HERE/'seed_range_supplement.json')['status']=='passed'
 for scope in ('2026-11-11_context-residual','2026-11-11_context-compact'):
  assert not list((ROOT/'experiments'/scope/'comparison_runs').glob('confirmation_*/job01/post_once.lock'))
 budget=read(HERE/'budget.json');assert budget['total_reserved_bytes']<=16*1024**3 and budget['GPU_new_seconds']==0
 assert datetime.now(timezone.utc)<datetime.fromisoformat(budget['stage_deadline_utc'])
 for path in [*HERE.glob('*.py'),*HERE.glob('native_helpers/*.py')]:ast.parse(path.read_text(),filename=str(path),feature_version=(3,10))
 import build_half
 job=read(HERE/'comparison_plan.json')['jobs'][0]
 with tempfile.TemporaryDirectory(prefix='half-contract-build-') as temporary:
  dest=__import__('pathlib').Path(temporary)/'notebook';spec=build_half.notebook(job,dest)
  nb=read(dest/'notebook.ipynb');assert len(nb['cells'])==4
  assert spec['candidate_sha256']==read(HERE/'candidate_binding.json')['zip_sha256']
  assert 'HALF_MODEL=' in nb['cells'][0]['source'].splitlines()[0]
  save(HERE/'preflight.json',dict(status='real_contract_notebook_built_and_Python310_AST_passed',notebook_sha256=sha(dest/'notebook.ipynb'),cells=4,native_notebook_build_requires_real_completed_Source=True))
 files=[*HERE.glob('*.py'),*HERE.glob('native_helpers/*.py')]
 files += [HERE/n for n in ('candidate_binding.json','clock.json','budget.json','protocol.json','comparison_plan.json','seed_binding.json','model_fixture.json.gz')]
 save(HERE/'safety.json',dict(status='passed_before_first_POST',at=stamp(),files_sha256={str(p.relative_to(HERE)):sha(p) for p in files},new_GPU=0,performance_launch_ready=False))
 paths=[p for p in HERE.iterdir() if p.is_file() and p.suffix in ('.py','.md','.json') and p.name not in ('api_rate.json','terminal_cache.json')]
 paths += list((HERE/'native_helpers').glob('*.py'))
 subprocess.run(['git','add','--',*[str(p.relative_to(ROOT)) for p in paths]],cwd=ROOT,check=True)
 subprocess.run(['git','add','-f','--',str((HERE/'model_fixture.json.gz').relative_to(ROOT))],cwd=ROOT,check=True)
 subprocess.run(['git','commit','-m','Freeze half-residual candidate, complete seed reservation and CPU qualification route'],cwd=ROOT,check=True)
 print('OUT audit passed; fixed Source contract/native12 controller starting',flush=True)
 subprocess.run([sys.executable,'-B',str(HERE/'control.py')],cwd=ROOT,check=True)
 assert read(HERE/'completion.json')['status']=='half_Source_seed_native12_all_recovered_verified'
 print('OUT half_Source_seed_native12_all_recovered_verified',flush=True)

if __name__=='__main__':
 try:main()
 except BaseException as exc:
  from bootstrap_control import failure_details
  save(HERE/'live/launch_error.json',failure_details(exc));raise
