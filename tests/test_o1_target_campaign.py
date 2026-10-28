import ast,importlib.util,sys,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
HERE=ROOT/'experiments/2026-10-28_o1-gpu-target-retry';sys.path.insert(0,str(HERE))
spec=importlib.util.spec_from_file_location('target_campaign_launch',HERE/'launch.py')
launch=importlib.util.module_from_spec(spec);spec.loader.exec_module(launch)

class TargetCampaign(unittest.TestCase):
 def test_all_five_roots(self):
  with patch.object(launch,'collect',return_value={}) as c,patch.object(launch,'assess',return_value={}):launch.gpu_report({},1950,24400)
  self.assertEqual(len(set(c.call_args.args[0])),5)
  self.assertIn(ROOT/'experiments/2026-10-28_o1-gpu-numeric-retry',c.call_args.args[0])
 def test_budget_counts_unchanged(self):
  from kaggle_nb.o1_gpu_budget_v3 import plan
  p=plan(2430.944);self.assertTrue(p['fits']);self.assertEqual(p['total_upper_bound_seconds'],28780.944)
  self.assertEqual((p['smoke_matches_per_arm'],p['smoke_min_updates_per_arm'],p['main_training_per_arm_seconds']),(4,32,10800))
 def test_only_verifier_and_helper_changed(self):
  base=ROOT/'experiments/2026-10-28_o1-gpu-numeric-retry'
  with zipfile.ZipFile(base/'bundles/o1_learning_sources.zip') as a,zipfile.ZipFile(HERE/'bundles/o1_learning_sources.zip') as b:
   changed={n for n in a.namelist() if n!='source_manifest.json' and a.read(n)!=b.read(n)}
   self.assertEqual(changed,{'gpu_verify.py'});self.assertEqual(set(b.namelist())-set(a.namelist()),{'helpers/fixed_batch_targets.py'})
 def test_storage_gate_preparation_and_push_only(self):
  tree=ast.parse((HERE/'launch.py').read_text());functions={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
  for name in ('_prepare','_push'):
   self.assertIn('storage_report',ast.dump(functions[name]))
  self.assertNotIn('storage_report',ast.dump(functions['recover']))
 def test_actor_target_not_selected_by_tail(self):
  text=(HERE/'gpu_verify.py').read_text();self.assertIn("trace_plan['actor_value_index']",text)
  self.assertIn("trace_plan['return_indices']",text);self.assertNotIn("target_calls[-2]",text)

if __name__=='__main__':unittest.main()
