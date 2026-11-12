"""Wait for native completion, independently close it, then release only within full budget."""
from datetime import datetime,timezone
from pathlib import Path
import ast,os,subprocess,sys,time
from common import HERE,ROOT,read,save,sha,stamp

def main():
 parent=Path(read(HERE/'origin.json')['qualification_root'])
 while not (parent/'completion.json').exists():
  assert not list((parent/'live').glob('*error*.json')),'native stage needs correction'
  if datetime.now(timezone.utc)>=datetime.fromisoformat(read(HERE/'budget.json')['latest_start_utc']):raise TimeoutError('full future budget no longer fits deadline')
  time.sleep(15)
 assert read(parent/'completion.json')['status']=='half_Source_seed_native12_all_recovered_verified'
 subprocess.run([sys.executable,str(parent/'next_budget_recheck.py')],cwd=ROOT,check=True)
 if not (parent/'final_artifact.json').exists():subprocess.run([sys.executable,str(parent/'finalize_stage.py')],cwd=ROOT,check=True)
 assert read(parent/'independent_check.json')['status']=='independent_fixed_weight_and_all_raw_native12_passed'
 assert read(HERE/'preflight.json')['status']=='passed_offline_regressions_and_73_Notebook_AST'
 for n,h in read(HERE/'preflight.json')['files_sha256'].items():assert sha(HERE/n)==h,n
 for name in ('candidate_binding.json','source_binding.json','seed_binding.json'):
  assert sha(HERE/name)==sha(parent/name),name
 budget=read(HERE/'budget.json');assert budget['total_reserved_bytes']<=16*1024**3 and budget['GPU_new_seconds']==0
 assert datetime.now(timezone.utc)<datetime.fromisoformat(budget['latest_start_utc'])
 # Transfer the terminal cache only; all immediate pre-POST slots/Input checks still run.
 if (parent/'terminal_cache.json').exists():(HERE/'terminal_cache.json').write_bytes((parent/'terminal_cache.json').read_bytes())
 origin=read(HERE/'origin.json');origin.update(qualification_completion_pending=False,parent_completion_sha256=sha(parent/'completion.json'),parent_independent_check_sha256=sha(parent/'independent_check.json'));save(HERE/'origin.json',origin)
 for f in [*HERE.glob('*.py'),*HERE.glob('native_helpers/*.py')]:ast.parse(f.read_text(),filename=str(f),feature_version=(3,10))
 files=[*HERE.glob('*.py'),*HERE.glob('native_helpers/*.py')]+[HERE/n for n in ('budget.json','clock.json','protocol.json','comparison_plan.json','candidate_binding.json','source_binding.json','seed_binding.json','gpu_main_gate.json','origin.json','archived_half_Source_proof.json','external_source_pins.json')]
 save(HERE/'safety.json',dict(status='passed_before_first_POST',at=stamp(),files_sha256={str(f.relative_to(HERE)):sha(f) for f in files},native12_all_recovered=True,full_deadline_budget_fit=True,resource_only_initial_release=True))
 paths=[f for f in HERE.iterdir() if f.is_file() and f.suffix in ('.py','.json','.md') and f.name not in ('api_rate.json','terminal_cache.json')]+list((HERE/'native_helpers').glob('*.py'))
 subprocess.run(['git','add','--',*[str(f.relative_to(ROOT)) for f in paths]],cwd=ROOT,check=True)
 subprocess.run(['git','commit','-m','Connect qualified half Source to budgeted CPU resource and gated final ZIP route'],cwd=ROOT,check=True)
 save(parent/'performance_connection.json',dict(status='qualified_native_connected_to_future_resource_runner',at=stamp(),root=str(HERE),budget_sha256=sha(HERE/'budget.json'),safety_sha256=sha(HERE/'safety.json'),normal_jobs=73,matches=547,retry_jobs_max=1,new_GPU=0,performance_requires_new_resource_forecast=True))
 print('OUT native12 independent audit and full budget passed; CPU resource controller starting',flush=True)
 subprocess.run([sys.executable,'-B',str(HERE/'main.py')],cwd=ROOT,check=True)
 print('OUT all_pipeline_outputs_recovered_verified_and_exported',flush=True)

if __name__=='__main__':
 try:main()
 except BaseException as exc:
  from bootstrap_control import failure_details
  save(HERE/'live/prepare_error.json',failure_details(exc));raise
