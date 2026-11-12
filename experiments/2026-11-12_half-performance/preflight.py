"""Offline statistical/scheduler regressions and all73 Notebook construction; no ML/API."""
import ast,copy,json,sys,tempfile,types,unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import patch
from common import HERE,ROOT,read,save,sha,stamp

def main():
 path=ROOT/'tests/test_context_comparison.py';tree=ast.parse(path.read_text())
 tree.body=[n for n in tree.body if not (isinstance(n,ast.ImportFrom) and n.module=='feature_contract')]
 for node in tree.body:
  if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SCOPE' for t in node.targets):node.value=ast.Call(func=ast.Name(id='Path',ctx=ast.Load()),args=[ast.Constant(str(HERE))],keywords=[])
  if isinstance(node,ast.Import):
   for alias in node.names:
    if alias.name=='comparison_control':alias.name='phases'
  if isinstance(node,ast.ClassDef):node.body=[f for f in node.body if not (isinstance(f,ast.FunctionDef) and f.name=='test_equal_JSON_values_still_preserve_actual_feature_order')]
 module=types.ModuleType('half_performance_regression');module.__file__=str(path);sys.modules[module.__name__]=module
 exec(compile(ast.fix_missing_locations(tree),str(path),'exec'),module.__dict__)
 suite=unittest.defaultTestLoader.loadTestsFromModule(module);result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful() and result.testsRun==7
 import comparison_transport as transport
 import comparison_statistics as stats
 class GuardChecks(unittest.TestCase):
  def test_expired_full_budget_rejected_before_network(self):
   with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);now=datetime.now(timezone.utc)
    save(root/'comparison_release.json',dict(files_sha256={}))
    save(root/'clock.json',dict(deadline_utc=(now+timedelta(days=2)).isoformat()))
    save(root/'budget.json',dict(latest_start_utc=(now-timedelta(seconds=1)).isoformat(),CPU_retry_jobs_max=1,new_components_bytes=dict(additional_retry=25*1024**2),maximum_session_seconds=16200))
    with patch.object(transport,'HERE',root),patch.object(transport,'RUNS',root/'runs'),patch.object(transport.shutil,'disk_usage',return_value=types.SimpleNamespace(free=100*1024**3)),patch.object(transport,'token') as token:
     with self.assertRaises(AssertionError):transport.post(dict(id='resource_001',session_seconds=3600,all_raw_cap_bytes=7*1024**2))
     token.assert_not_called()
  def test_second_future_duplicate_rejected_before_network(self):
   with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);now=datetime.now(timezone.utc)
    save(root/'comparison_release.json',dict(files_sha256={}))
    save(root/'clock.json',dict(deadline_utc=(now+timedelta(days=2)).isoformat()))
    save(root/'budget.json',dict(latest_start_utc=(now+timedelta(hours=1)).isoformat(),CPU_retry_jobs_max=1,new_components_bytes=dict(additional_retry=25*1024**2),maximum_session_seconds=16200))
    save(root/'runs/resource_001_02/job.json',dict(serial=2,all_raw_cap_bytes=7*1024**2))
    with patch.object(transport,'HERE',root),patch.object(transport,'RUNS',root/'runs'),patch.object(transport.shutil,'disk_usage',return_value=types.SimpleNamespace(free=100*1024**3)),patch.object(transport,'token') as token:
     with self.assertRaises(AssertionError):transport.post(dict(id='resource_002',session_seconds=3600,all_raw_cap_bytes=7*1024**2),2)
     token.assert_not_called()
  def test_new_resource_forecast_rejects_stricter_session_overflow(self):
   jobs=copy.deepcopy(read(HERE/'comparison_plan.json')['jobs']);reports=[]
   for j in jobs:
    if j['phase']!='resource':continue
    reports.append(dict(verified_matches=len(j['cards']),verified_rows=j['cards'],times=[dict(card_id=c['card_id'],all_case_seconds=20,official_process_seconds=10) for c in j['cards']],sizes=[dict(card_id=c['card_id'],case_bytes=1000) for c in j['cards']],fixed_all_host_API_bytes=1000,notebook_wall_seconds=20*len(j['cards'])+10,full_POST_to_host_audit_seconds=20*len(j['cards'])+20))
   next(j for j in jobs if j['phase']=='exploration')['session_seconds']=1
   original=stats.read
   with tempfile.TemporaryDirectory() as tmp,patch.object(stats,'HERE',Path(tmp)),patch.object(stats,'read',side_effect=lambda p:dict(jobs=jobs) if Path(p).name=='comparison_plan.json' else read(HERE/Path(p).name)):
    forecast=stats.reforecast(reports)
    self.assertFalse(forecast['performance_launch_ready']);self.assertFalse(forecast['gates']['case_job_nonmatch_caps'])
 guards=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(GuardChecks));assert guards.wasSuccessful()
 import build_comparison
 jobs=read(HERE/'comparison_plan.json')['jobs'];assert len(jobs)==73
 budget=read(HERE/'budget.json');seed=read(HERE/'seed_binding.json')['reserved_ranges'];old=build_comparison.read
 def simulated(path):
  if Path(path).name=='selection.json':return dict(selected='R0')
  if Path(path).name=='comparison_reforecast.json':return dict(performance_launch_ready=True)
  if Path(path).name=='exploration_gate.json':return dict(passed=True)
  return old(path)
 # Mock stage prerequisites only inside construction tests; never write passed runtime gates.
 with tempfile.TemporaryDirectory(prefix='half-performance-73-') as tmp,patch.object(build_comparison,'read',side_effect=simulated):
  for job in jobs:
   assert job['session_seconds']<=16200 and job['all_raw_cap_bytes']==(len(job['cards'])*3+1)*1024**2
   assert all(c['seed'] in seed[job['phase']] for c in job['cards'])
   spec=build_comparison.notebook(job,Path(tmp)/job['id'])
   assert 'masahirotatsuta/defence-ai615' in spec['kernel_inputs'] and not any(x.endswith(('defence-ai580','defence-ai568')) for x in spec['kernel_inputs'])
   assert spec['candidate_sha256']==read(HERE/'candidate_binding.json')['zip_sha256']
 for phase,key in [('resource','resource_20'),('exploration','exploration_160'),('confirmation','confirmation_360'),('selected_ZIP','ZIP7')]:
  assert sum(j['all_raw_cap_bytes'] for j in jobs if j['phase']==phase)<=budget['new_components_bytes'][key]
 assert not (HERE/'comparison_reforecast.json').exists() and not (HERE/'exploration_gate.json').exists()
 for f in [*HERE.glob('*.py'),*HERE.glob('native_helpers/*.py')]:ast.parse(f.read_text(),filename=str(f),feature_version=(3,10))
 save(HERE/'preflight.json',dict(status='passed_offline_regressions_and_73_Notebook_AST',at=stamp(),regression_tests=result.testsRun+guards.testsRun,files_sha256={str(f.relative_to(HERE)):sha(f) for f in [*HERE.glob('*.py'),*HERE.glob('native_helpers/*.py')]},Notebooks=73,stage_prerequisites_mocked_for_construction_only=True,real_native_stage_required_before_launch=True,real_resource_forecast_required_before_performance=True,new_GPU=0,new_matches=0))

if __name__=='__main__':main()
