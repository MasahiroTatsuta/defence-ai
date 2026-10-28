import ast,copy,importlib.util,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
HERE=ROOT/'experiments/2026-10-28_o1-gpu-recheck';sys.path.insert(0,str(HERE))
from saved_pair_input import locate_and_check
spec=importlib.util.spec_from_file_location('recheck_launch_fixture',HERE/'launch.py')
launch=importlib.util.module_from_spec(spec);spec.loader.exec_module(launch)
class Recheck(unittest.TestCase):
 def test_full_original_input_is_validated(self):
  original=ROOT/'experiments/2026-10-28_o1-gpu-target-retry/runs/002_smoke/job01/recovered/files'
  proof=json.loads((HERE/'training_reference.json').read_bytes());folder,receipt=locate_and_check(original,proof)
  self.assertEqual(receipt['completed_training_matches'],8);self.assertEqual(receipt['additional_training_matches'],0)
  self.assertEqual(receipt['original_remote_status'],'error');self.assertTrue(receipt['failed_notebook_not_marked_complete'])
 def test_tampered_manifest_refused(self):
  original=ROOT/'experiments/2026-10-28_o1-gpu-target-retry/runs/002_smoke/job01/recovered/files'
  p=json.loads((HERE/'training_reference.json').read_bytes());p['manifest']['smoke/O1/arm_report.json']['sha256']='0'*64
  with self.assertRaises(ValueError):locate_and_check(original,p)
 def test_recheck_budget(self):
  from kaggle_nb.o1_gpu_recheck_budget import plan
  p=plan(3467.341);self.assertTrue(p['fits']);self.assertEqual(p['total_upper_bound_seconds'],28767.341)
  self.assertTrue(p['verification_only']);self.assertEqual(p['additional_training_matches'],0)
 def test_all_six_original_roots(self):
  with patch.object(launch,'collect',return_value={}) as c,patch.object(launch,'assess',return_value={}):launch.gpu_report({},900,24400)
  self.assertEqual(len(c.call_args.args[0]),6)
 def test_no_training_in_driver(self):
  s=(HERE/'recheck_native.py').read_text();self.assertNotIn('launch_arm.py',s);self.assertNotIn('run_arm(',s)
  self.assertIn('gpu_verify.py',s);self.assertIn('additional_training_matches=0',s)
 def test_notebook_bounds(self):
  import build
  for s in (build.FIRST,build.SECOND,build.THIRD,build.FOURTH):ast.parse(s,feature_version=(3,10))
  self.assertIn('timeout=540',build.SECOND);self.assertIn('timeout=120',build.THIRD);self.assertIn('timeout=90',build.FOURTH)
  self.assertIn('recheck_native.py',build.THIRD);self.assertNotIn("RUNTIME/'run_native.py'",build.THIRD)
 def test_original_output_names_preserve_checkpoint_binding(self):
  s=(HERE/'launch.py').read_text();self.assertIn("spec['run_name'] = training['run_name']",s)
  import build
  self.assertIn("OUT.name==SPEC['training_reference']['run_name']",build.FIRST)
 def test_replay_projection_in_real_builder(self):
  s=(HERE/'terminal_batch.py').read_text();self.assertIn('player_replay_moments(raw_moments, players[0], args)',s)
  self.assertIn('kept_original_indices=original_indices',s)

if __name__=='__main__':unittest.main()
