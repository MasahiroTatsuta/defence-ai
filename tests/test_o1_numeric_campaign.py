import ast,importlib.util,sys,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
HERE=ROOT/'experiments/2026-10-28_o1-gpu-numeric-retry';sys.path.insert(0,str(HERE))
spec=importlib.util.spec_from_file_location('numeric_campaign_launch',HERE/'launch.py')
launch=importlib.util.module_from_spec(spec);spec.loader.exec_module(launch)

class CampaignTests(unittest.TestCase):
 def test_all_four_ledgers(self):
  with patch.object(launch,'collect',return_value={}) as c,patch.object(launch,'assess',return_value={}):launch.gpu_report({},2400,24400)
  self.assertEqual(set(c.call_args.args[0]),{HERE}|{ROOT/'experiments'/n for n in ('2026-10-28_o1-through-zip','2026-10-28_o1-gpu-first','2026-10-28_o1-gpu-retry')})
 def test_main_preparation_bounds(self):
  import build
  self.assertIn("900 if SPEC['mode']=='main' else 1500",build.SECOND)
  self.assertIn('time.monotonic()-START>1300',build.THIRD)
  for s in (build.FIRST,build.SECOND,build.THIRD,build.FOURTH):ast.parse(s,feature_version=(3,10))
 def test_diagnostic_changes_only(self):
  base=ROOT/'experiments/2026-10-28_o1-gpu-retry'
  with zipfile.ZipFile(base/'bundles/o1_learning_sources.zip') as a,zipfile.ZipFile(HERE/'bundles/o1_learning_sources.zip') as b:
   changed={n for n in a.namelist() if n!='source_manifest.json' and a.read(n)!=b.read(n)}
   self.assertEqual(changed,{'gpu_verify.py'})
   self.assertEqual(set(b.namelist())-set(a.namelist()),{'helpers/fixed_batch_numeric.py'})
 def test_actual_verifier_requires_strict_policy_class(self):
  text=(HERE/'gpu_verify.py').read_text()
  self.assertIn('issubclass(cls, PoolStrictModel)',text)
  self.assertIn('inspect_fixed_result(result, inspect_tensors)',text)
  self.assertNotIn('finite(result)',text)
  self.assertIn("with_suffix('.failure.json')",text)
 def test_main_not_dispatched(self):
  tree=ast.parse((HERE/'controller.py').read_text())
  self.assertFalse(any(isinstance(n,ast.Constant) and n.value=='main' for n in ast.walk(tree)))

if __name__=='__main__':unittest.main()
