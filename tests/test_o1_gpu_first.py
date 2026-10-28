"""初回GPU疎通限定・旧台帳継承の回帰。ネットワーク/ML起動なし。"""
import ast
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
HERE=ROOT/'experiments/2026-10-28_o1-gpu-first'
sys.path.insert(0,str(HERE))
spec=importlib.util.spec_from_file_location('o1_first_launch_test',HERE/'launch.py')
launch=importlib.util.module_from_spec(spec);spec.loader.exec_module(launch)

class FirstTests(unittest.TestCase):
    def test_main_rejected_before_api(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp,patch.object(launch,'HERE',Path(tmp)),patch.object(launch,'get',side_effect=AssertionError('network')):
            with self.assertRaises(AssertionError):launch._prepare('main')

    def test_previous_bookings_included(self):
        with patch.object(launch,'collect',return_value={}) as collect,patch.object(launch,'assess',return_value={}) as assess:
            launch.gpu_report({},2808,25200)
        self.assertEqual(set(collect.call_args.args[0]),{HERE,ROOT/'experiments/2026-10-28_o1-through-zip'})
        self.assertEqual(assess.call_args.kwargs['future_seconds'],25200)

    def test_controller_stops_at_smoke(self):
        tree=ast.parse((HERE/'controller.py').read_text())
        stages=[n for n in ast.walk(tree) if isinstance(n,ast.Tuple)
            and all(isinstance(a,ast.Constant) for a in n.elts)
            and any(a.value=='sources' for a in n.elts)]
        self.assertEqual([ast.literal_eval(n) for n in stages],[('sources','smoke')])
        catches=[n for n in ast.walk(tree) if isinstance(n,ast.ExceptHandler)]
        self.assertTrue(any('ReservationError' in ast.dump(n.type) for n in catches if n.type))

if __name__=='__main__':unittest.main()
