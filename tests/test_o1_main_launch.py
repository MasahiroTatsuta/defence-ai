import ast,importlib.util,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));HERE=ROOT/'experiments/2026-10-29_o1-main';sys.path.insert(0,str(HERE))
spec=importlib.util.spec_from_file_location('o1_main_fixture',HERE/'launch.py');launch=importlib.util.module_from_spec(spec);spec.loader.exec_module(launch)
class Main(unittest.TestCase):
 def test_all_eight_ledgers(self):
  with patch.object(launch,'collect',return_value={}) as c,patch.object(launch,'assess',return_value={}):launch.gpu_report({},24400,0)
  self.assertEqual(len(c.call_args.args[0]),8)
 def test_main_only(self):
  with tempfile.TemporaryDirectory() as t,patch.object(launch,'HERE',Path(t)),patch.object(launch,'get',side_effect=AssertionError('network')):
   for kind in ('sources','smoke'):
    with self.assertRaises(AssertionError):launch._prepare(kind)
 def test_uses_training_builder_not_recheck(self):
  import build
  self.assertIn("RUNTIME/'run_native.py'",build.THIRD);self.assertNotIn('recheck_native.py',build.THIRD)
  self.assertIn('time.monotonic()-START>1300',build.THIRD)
  self.assertIn("900 if SPEC['mode']=='main' else 1500",build.SECOND)
 def test_requires_composite_smoke_gate(self):
  s=(HERE/'launch.py').read_text();self.assertIn("accepted['training_matches_accepted']==8",s)
  self.assertIn('additional_matches_in_recheck',s)
 def test_controller_main_only(self):
  tree=ast.parse((HERE/'controller.py').read_text());stages=[n for n in ast.walk(tree) if isinstance(n,ast.Tuple) and len(n.elts)==1 and isinstance(n.elts[0],ast.Constant) and n.elts[0].value=='main']
  self.assertEqual(len(stages),1)
if __name__=='__main__':unittest.main()
