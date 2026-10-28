"""予約再配分が全8hと本学習/検査の下限を守ることをstdlibで検査。"""
import ast,importlib.util,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from kaggle_nb.o1_gpu_budget import plan,MAIN_COMPONENTS,MAIN_LEASE,SMOKE_LEASE
HERE=ROOT/'experiments/2026-10-28_o1-gpu-retry';sys.path.insert(0,str(HERE))
spec=importlib.util.spec_from_file_location('o1_retry_budget_fixture',HERE/'launch.py')
launch=importlib.util.module_from_spec(spec);spec.loader.exec_module(launch)

class BudgetTests(unittest.TestCase):
 def test_plan(self):
  p=plan(1362.776);self.assertTrue(p['fits']);self.assertEqual(p['total_upper_bound_seconds'],28762.776)
  self.assertEqual(p['margin_seconds'],37.224);self.assertEqual(MAIN_LEASE,25000);self.assertEqual(SMOKE_LEASE,2400)
 def test_no_reduced_training_or_checks(self):
  self.assertEqual(MAIN_COMPONENTS['two_training_arms'],2*11220)
  self.assertEqual(MAIN_COMPONENTS['setup'],1500);self.assertEqual(MAIN_COMPONENTS['environment'],300)
  self.assertEqual(MAIN_COMPONENTS['final_checks_and_drain'],600)
  self.assertEqual(MAIN_LEASE-60-(100+1500+300),2*11220+600)
  p=plan(1362.776);self.assertEqual(p['main_training_per_arm_seconds'],10800)
  self.assertEqual((p['smoke_matches_per_arm'],p['smoke_min_updates_per_arm']),(4,32))
 def test_budget_boundary(self):
  self.assertTrue(plan(1400)['fits']);self.assertFalse(plan(1400.001)['fits'])
  for bad in (-1,float('nan'),float('inf')):
   with self.subTest(bad=bad),self.assertRaises(ValueError):plan(bad)
 def test_all_past_ledgers_included(self):
  with patch.object(launch,'collect',return_value={}) as c,patch.object(launch,'assess',return_value={}):
   launch.gpu_report({},2400,25000)
  self.assertEqual(set(c.call_args.args[0]),{HERE,ROOT/'experiments/2026-10-28_o1-through-zip',ROOT/'experiments/2026-10-28_o1-gpu-first'})
 def test_stop_and_main_scope(self):
  import tempfile
  with tempfile.TemporaryDirectory() as tmp,patch.object(launch,'HERE',Path(tmp)),patch.object(launch,'get',side_effect=AssertionError('network')):
   (Path(tmp)/'STOP_NEW_POSTS.json').write_text('{}')
   with self.assertRaises(RuntimeError):launch.prepare('smoke')
  with tempfile.TemporaryDirectory() as tmp,patch.object(launch,'HERE',Path(tmp)):
   with self.assertRaises(AssertionError):launch._prepare('main')
 def test_main_time_guards_and_native_gate_unchanged(self):
  import build
  self.assertIn('time.monotonic()-START>100',build.FIRST)
  self.assertIn('time.monotonic()-START>1900',build.THIRD)
  native=(HERE/'run_native.py').read_text()
  self.assertIn('(2-ordinal)*11220+600',native)
  self.assertIn('report["elapsed_seconds"] < 10800',native)
  for code in (build.FIRST,build.SECOND,build.THIRD,build.FOURTH):ast.parse(code,feature_version=(3,10))
 def test_no_old_future_25200_in_dispatch(self):
  text=(HERE/'launch.py').read_text();self.assertNotIn('25200',text)
  self.assertIn("MAIN_LEASE if execution['kind']=='smoke' else 0",text)

if __name__=='__main__':unittest.main()
