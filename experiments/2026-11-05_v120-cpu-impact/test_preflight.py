"""段階ゲート・実4セル・既知の公式複数Hit/時間境界をstdlibで検査。"""
import importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import build,launch
from common import HERE,read

class Preflight(unittest.TestCase):
 def test_impact_retry_preserves_the_same_job(self):
  p=read(HERE/'plan.json');job=read(HERE/'impact_job.json')
  def fixed(path):
   return {'plan.json':p,'impact_job.json':job,'first_completion.json':{'status':'all_raw_independently_verified'},'clock.json':{'deadline_utc':'2099-01-01T00:00:00+00:00'}}[Path(path).name]
  with patch.object(launch,'read',side_effect=fixed):
   launch.authorize(dict(job,is_retry=True))
   with self.assertRaises(AssertionError):launch.authorize(dict(job,is_retry=True,seed=1))
 def test_impact_pins_both_versions_in_one_notebook(self):
  import impact_build
  with tempfile.TemporaryDirectory() as folder:
   dest=Path(folder)/'impact';spec=impact_build.notebook(read(HERE/'impact_job.json'),dest,read(HERE/'clock.json'))
   self.assertEqual(spec['old_distribution']['distribution_version'],'1.1.0');self.assertEqual(spec['distribution']['distribution_version'],'1.2.0')
   self.assertEqual(len(spec['dataset_inputs']),2);self.assertIn('impact_worker.py',spec['helpers_sha256'])
   self.assertEqual(len(read(dest/'notebook.ipynb')['cells']),4)
 def test_saved_four_cells(self):
  with tempfile.TemporaryDirectory() as folder:
   dest=Path(folder)/'first';p=read(HERE/'plan.json');job=dict(id='first',cards=[p['first']],session_seconds=5400,output_cap_bytes=60*1024**2,all_raw_cap_bytes=64*1024**2)
   spec=build.notebook(job,dest,read(HERE/'clock.json'));self.assertEqual(len(read(dest/'notebook.ipynb')['cells']),4)
   self.assertEqual(spec['distribution']['distribution_version'],'1.2.0');self.assertIn('--force-reinstall',read(dest/'notebook.ipynb')['cells'][1]['source'])
   import ast,base64,gzip
   first=read(dest/'notebook.ipynb')['cells'][0]['source'];packed=next(n.value for n in ast.walk(ast.parse(first)) if isinstance(n,ast.Constant) and isinstance(n.value,str) and len(n.value)>10000)
   payload=json.loads(gzip.decompress(base64.b64decode(packed)));self.assertIn("'distribution_version': '1.2.0'",payload['OVERLAY']['src/result_metrics.py'])
 def test_followup_requires_real_recovery(self):
  p=read(HERE/'plan.json');job=dict(id='rest',cards=p['rest'],session_seconds=14400,all_raw_cap_bytes=96*1024**2)
  with patch.object(launch,'read',side_effect=lambda path: p if Path(path).name=='plan.json' else {'status':'not_recovered'}):
   with self.assertRaises(AssertionError):launch.authorize(job)
 def test_official_multiple_hit_not_clipped_and_time_limit_strict(self):
  spec=importlib.util.spec_from_file_location('independent_result',HERE/'helpers/check_result.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
  with tempfile.TemporaryDirectory() as temp:
   d=Path(temp);(d/'0').mkdir();card=dict(color='Red',seed=123)
   diag=dict(distribution_version='1.2.0',score_basis='hit_events/all_fighters_remaining_missiles',spent_time=800.,time_bonus=.1,hit_counts={'Red':2,'Blue':0},launched_missiles={'Red':1,'Blue':0},hit_rates={'Red':2.,'Blue':0.})
   result=dict(status='success',own='Red',win=1,loss=0,draw=0,details={'0':dict(error=False,scores={'Red':1.3,'Blue':-.3},endReason='ELIMINATION',diagnostics=diag)})
   metrics=dict(distribution_version='1.2.0',seed=123,team_action_seconds={'Red':[.1],'Blue':[.1]},creation_plus_first_action={'Red':.2,'Blue':.2},python_version=[3,10,12],peak_rss_bytes=1024**3,cpu_affinity=[0,1,2,3],includes_first_model_load=True,model_warmup=False)
   (d/'0/validation_results.json').write_text(json.dumps(result));(d/'match.log').write_text('');(d/'metrics.json').write_text(json.dumps(metrics));self.assertEqual(mod.check(d,card)['status'],'passed')
   metrics['creation_plus_first_action']['Red']=3.;(d/'metrics.json').write_text(json.dumps(metrics))
   with self.assertRaises(AssertionError):mod.check(d,card)

if __name__=='__main__':unittest.main()
