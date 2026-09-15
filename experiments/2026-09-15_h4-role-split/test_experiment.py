"""ローカル用。シミュレータなしで方策の分岐と集計の拒否条件を検証する。"""
import copy
import importlib.util
import json
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
import unittest
import numpy as np
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
helpers = runpy.run_path(str(ROOT / 'tests/test_rulebased_v1_policy.py'))
obs = helpers['make_obs']
act = helpers['act']
base = helpers['rb']
params = json.loads((ROOT / 'Agents/RuleBasedV1/args.json').read_text())
scratch = tempfile.TemporaryDirectory()
package = Path(scratch.name) / 'h4trial'
shutil.copytree(ROOT / 'Agents/RuleBasedV1', package, ignore=shutil.ignore_patterns('__pycache__'))
(package / '__init__.py').rename(package / 'baseline_policy.py')
shutil.copyfile(HERE / 'h4_policy.py', package / '__init__.py')
spec = importlib.util.spec_from_file_location('h4trial', package / '__init__.py')
module = importlib.util.module_from_spec(spec)
sys.modules['h4trial'] = module
spec.loader.exec_module(module)


def candidate():
    return module.H4Policy(dict(params, numAttackers=4))


class PolicyTests(unittest.TestCase):
    def test_numpy_discrete_sizes_produce_json_serializable_actions(self):
        # Gymnasium Discrete.nはNumPy整数。従来のスタブのPython intでは再現しなかった。
        for dtype in (int, np.int32, np.int64):
            space = {k: SimpleNamespace(n=dtype(n)) for k, n in
                     {'turn': 24, 'speed': 3, 'alt': 7, 'target': 6}.items()}
            for idx in (1, 2, 3, 4):
                for kw in ({}, {'minRNormE': 0.01}, {'threatAz': 20},
                           {'marginSide': 10, 'y': 140}):
                    with self.subTest(dtype=dtype, idx=idx, kw=kw):
                        action = candidate().step(obs(idx=idx, x=-100, **kw),
                                                  0.0, False, {}, 'f', None, space)
                        self.assertEqual(json.loads(json.dumps(action)), action)
                        for key, value in action.items():
                            self.assertIs(type(value), int)
                            self.assertTrue(0 <= value < space[key].n)

    def test_inner_aircraft_match_current_policy_in_multiple_situations(self):
        for idx in (2, 3):
            for kw in ({}, {'minRNormE': 0.01}, {'threatAz': 45},
                       {'escorted': (30, 60, 2)}, {'marginSide': 10, 'y': 140}):
                with self.subTest(idx=idx, kw=kw):
                    o = obs(idx=idx, **kw)
                    self.assertEqual(act(candidate(), o), act(base.RoleBasedPolicy(params), o))

    def test_outer_paths_are_mirrored_and_go_forward(self):
        for idx, sign in ((1, -1), (4, 1)):
            a = act(candidate(), obs(idx=idx, x=-100, minRNormE=0.01))
            self.assertGreater(sign*a['az'], 0)
            self.assertLess(abs(a['az']), 90)
            self.assertEqual(a['alt'], 5)

    def test_outer_keeps_warning_and_boundary_actions(self):
        for idx in (1, 4):
            for kw in ({'threatAz': 20}, {'marginSide': 10, 'y': 140},
                       {'marginFront': 10}, {'marginBack': 10},
                       {'marginSide': 10, 'marginFront': 10, 'y': -140}):
                with self.subTest(idx=idx, kw=kw):
                    o = obs(idx=idx, **kw)
                    reference = base.RoleBasedPolicy(dict(params, numAttackers=4))
                    self.assertEqual(act(candidate(), o), act(reference, o))

    def test_waypoint_latches_per_aircraft_and_resets_when_time_rewinds(self):
        p = candidate()
        o = obs(idx=1, x=-40, y=-90)
        o['own'][10] = 0.2
        self.assertEqual(act(p, o, 'f1')['az'], 0)
        self.assertIn('f1', p.flanked)
        self.assertNotIn('f4', p.flanked)
        o = obs(idx=1, x=-20, y=-90)
        o['own'][10] = 0.3
        self.assertEqual(act(p, o, 'f1')['az'], 0)
        o = obs(idx=1, x=-100)
        act(p, o, 'f1')
        self.assertNotIn('f1', p.flanked)

    def test_target_tracking_only_after_waypoint(self):
        p = candidate()
        a = act(p, obs(idx=1, x=-100, escorted=(30, 60, 2)), 'f1')
        self.assertLess(a['az'], 0)
        a = act(p, obs(idx=1, x=-40, y=-90, escorted=(30, 60, 2)), 'f1')
        self.assertEqual(a['az'], 30)
        self.assertEqual(a['target'], 2)

    def test_shooting_retained_and_warning_suppresses_it(self):
        for idx in (1, 4):
            self.assertEqual(act(candidate(), obs(idx=idx, x=-100,
                             enemy=(30, 60, 2), minRNormE=0.01))['target'], 2)
            self.assertEqual(act(candidate(), obs(idx=idx, x=-100,
                             enemy=(30, 60, 2), threatAz=20))['target'], 0)

    def test_outer_does_not_crank_after_launch(self):
        p = candidate()
        a = act(p, obs(idx=1, x=-100, remMsls=8), 'f1')
        b = act(p, obs(idx=1, x=-100, remMsls=7), 'f1')
        self.assertEqual(a['az'], b['az'])


# 実行セルから関数だけを抽出し、本番と同じ集計コードを検証する。
import ast
import math
import statistics
from collections import Counter
tree = ast.parse((HERE / 'evaluate_cell.py').read_text())
function_tree = ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef)
                               and n.name in ('valid_scores', 'read_complete', 'stats')], type_ignores=[])
scope = dict(math=math, statistics=statistics, json=json, Counter=Counter)
exec(compile(function_tree, 'evaluate_cell.py', 'exec'), scope)


class ResultTests(unittest.TestCase):
    def test_valid_results_and_bad_results(self):
        good = [{'color': c, 'crashed': False, 'status': 'success',
                 'outcome': 'draw', 'scores': {'Red': 0.5, 'Blue': 0.5}}
                for c in ('Red', 'Blue') for _ in range(2)]
        path = Path(scratch.name) / 'results.json'
        path.write_text(json.dumps({'matches': good}))
        rows = scope['read_complete'](path, 2)
        self.assertEqual(scope['stats'](rows)['mean'], 0.5)
        self.assertEqual(scope['stats'](rows)['se'], 0)
        for patch in ({'crashed': True}, {'error': True}, {'status': 'error'},
                      {'red_error_message': 'timeout'}, {'outcome': 'unknown'},
                      {'scores': {'Red': float('nan'), 'Blue': 0.5}},
                      {'scores': {'Red': 0.5}}, {'color': 'Blue'}):
            with self.subTest(patch=patch):
                rows = copy.deepcopy(good)
                rows[0].update(patch)
                path.write_text(json.dumps({'matches': rows}))
                with self.assertRaises(RuntimeError):
                    scope['read_complete'](path, 2)
        path.write_text(json.dumps({'matches': good[:-1]}))
        with self.assertRaises(RuntimeError):
            scope['read_complete'](path, 2)


if __name__ == '__main__':
    try:
        unittest.main()
    finally:
        scratch.cleanup()
