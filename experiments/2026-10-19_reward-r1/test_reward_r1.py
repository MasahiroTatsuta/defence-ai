"""stdlib/stub検査のみ。torch、Ray、ASRCをimport/起動しない。"""
import ast
import copy
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze_rewards as analysis
import compare_scores as compare
import gpu_verify
import prepare
import reward_factor


class Scalar:
    def __init__(self, value, expression=None):
        self.value = value
        self.expression = expression if expression is not None else value

    def __add__(self, other):
        other = other if isinstance(other, Scalar) else Scalar(other)
        return Scalar(self.value + other.value, ('+', self.expression, other.expression))

    def __radd__(self, other):
        return Scalar(other).__add__(self)

    def sum(self):
        return self

    def item(self):
        return self.value


def inspector(value):
    return [k for k, v in value.items() if not math.isfinite(v.value)]


def input_rows(stage='exploration', phase='all'):
    keys = sorted(compare.planned(stage, phase))
    seeds = sorted({k[1] for k in keys})
    return [dict(stage=k[0], seed=k[1], opponent=k[2], color=k[3], variant=k[4],
                 score=0.4 if k[4] in ('C0', 'R0') else 0.55 + .01 * (seeds.index(k[1]) % 4),
                 verified=True, offline=True, cold=True, error=False,
                 artifact_sha256=hashlib.sha256(str(k).encode()).hexdigest(),
                 action_max_seconds=1.2, peak_rss_gib=.9) for k in keys]


class ActorTests(unittest.TestCase):
    def setUp(self):
        self.stub = patch.dict(sys.modules, numeric_diagnostics=SimpleNamespace(current=lambda: None, inspect_tensors=inspector))
        self.stub.start()
        self.addCleanup(self.stub.stop)
        self.adv = {'value': Scalar(2, 'value'), 'return': Scalar(-3, 'return')}
        self.batch = {'imitation': Scalar(0)}

    def test_r0_preserves_original_order(self):
        old = sum(self.adv.values())
        new = reward_factor.actor_advantage(self.adv, {'actor_return_weight': 1}, self.batch)
        self.assertEqual((new.value, new.expression), (old.value, old.expression))

    def test_r1_removes_only_return_addition(self):
        result = reward_factor.actor_advantage(self.adv, {'actor_return_weight': 0}, self.batch)
        self.assertEqual(result.expression, ('+', 0, 'value'))
        self.assertEqual(result.value, 2)
        self.assertEqual(list(self.adv), ['value', 'return'])

    def test_invalid_factor_fails_closed(self):
        for value in [True, False, None, '0', -1, .5, 2, math.nan, math.inf]:
            with self.subTest(value=value), self.assertRaises((KeyError, ValueError)):
                reward_factor.coefficient({'actor_return_weight': value})

    def test_missing_factor_is_not_silently_r0(self):
        with self.assertRaises(KeyError):
            reward_factor.coefficient({})

    def test_nan_return_is_rejected_for_both_arms(self):
        for alpha in (0, 1):
            adv = dict(self.adv)
            adv['return'] = Scalar(math.nan)
            with self.assertRaises(ValueError):
                reward_factor.actor_advantage(adv, {'actor_return_weight': alpha}, self.batch)

    def test_imitation_is_rejected(self):
        with self.assertRaises(ValueError):
            reward_factor.actor_advantage(self.adv, {'actor_return_weight': 0}, {'imitation': Scalar(1)})
        with self.assertRaises(ValueError):
            reward_factor.coefficient({'actor_return_weight': 1, 'policy_to_imitate': ['Expert']})

    def test_unexpected_or_reordered_heads_rejected(self):
        for adv in ({'value': Scalar(1)}, dict(reversed(list(self.adv.items())))):
            with self.assertRaises(ValueError):
                reward_factor.actor_advantage(adv, {'actor_return_weight': 1}, self.batch)

    def test_capture_disabled_does_not_import_torch(self):
        with patch.dict('os.environ', {}, clear=True):
            reward_factor.capture_smoke_batch(None, None, None)
        self.assertNotIn('torch', sys.modules)


class PreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (prepare.SOURCE / 'repo/handyrl/train.py').read_text()
        cls.base = json.loads((prepare.SOURCE / 'main/B/config.json').read_bytes())

    def test_frozen_source_pins(self):
        for name, digest in prepare.PINS.items():
            self.assertEqual(prepare.sha(prepare.SOURCE / name), digest)

    def test_patched_actor_and_original_critics_priority(self):
        changed = prepare.patch_train(self.source)
        old, new = ast.parse(self.source), ast.parse(changed)
        def fn(tree, name):
            return next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
        self.assertEqual(ast.dump(fn(old, 'compose_losses')), ast.dump(fn(new, 'compose_losses')))
        compute = fn(new, 'compute_loss')
        replacement = 0
        for node in ast.walk(compute):
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'summed_advantages' for t in node.targets):
                self.assertEqual(ast.unparse(node.value), 'actor_advantage(advantages, args, batch)')
                node.value = ast.parse('sum(advantages.values())', mode='eval').body
                replacement += 1
        self.assertEqual(replacement, 1)
        self.assertEqual(ast.dump(fn(old, 'compute_loss')), ast.dump(compute))

    def test_unexpected_patch_anchor_rejected(self):
        for source in [self.source.replace('sum(advantages.values())', 'sum(other.values())'), self.source + self.source]:
            with self.assertRaises(ValueError):
                prepare.patch_train(source)

    def test_configs_only_factor_and_output_differ(self):
        for mode in ('main', 'smoke'):
            configs = prepare.make_pair(self.base, Path('/runtime') / mode, mode, Path('/runtime'))
            left, right = copy.deepcopy(configs['R0']), copy.deepcopy(configs['R1'])
            self.assertNotEqual(left.pop('save_dir'), right.pop('save_dir'))
            self.assertEqual(left['train_args']['Learner'].pop('actor_return_weight'), 1)
            self.assertEqual(right['train_args']['Learner'].pop('actor_return_weight'), 0)
            self.assertEqual(left, right)
            for cfg in configs.values():
                self.assertEqual(cfg['pool']['arm'], 'B')
                self.assertEqual(cfg['match_maker_args']['pool'], cfg['pool'])
                self.assertEqual(cfg['train_args']['Learner']['r1_capture_smoke'], mode == 'smoke')
                self.assertEqual(cfg['train_args']['Learner']['gamma'], .997)
                self.assertIn('/runtime/repo/C0/model.pth', cfg['policy_config']['Learner']['initial_weight'])

    def test_actual_matchmaker_keeps_opponent_cycle(self):
        class Base:
            def setAgent(self, *args):
                return {'Blue': dict(Policy='Learner', Weight=-1), 'Red': dict(Policy='Initial', Weight=-1)}
        source = ast.parse((prepare.SOURCE / 'helpers/pool_models.py').read_text())
        node = next(n for n in source.body if isinstance(n, ast.ClassDef) and n.name == 'PoolMatchMaker')
        namespace = dict(R8ContestTwoTeamCombatMatchMaker=Base, copy=copy)
        exec(compile(ast.Module(body=[node], type_ignores=[]), '<actual PoolMatchMaker>', 'exec'), namespace)
        for cfg in prepare.make_pair(self.base, Path('/r'), 'main', Path('/r')).values():
            mm = namespace['PoolMatchMaker']()
            mm.config, mm.teams = cfg['match_maker_args'], ['Blue', 'Red']
            actual = []
            for idx in range(4):
                mm.pool_index = idx
                match = mm.setAgent({}, None, 1)
                learner = next(team for team, p in match.items() if p['Policy'] == 'Learner')
                actual.append((learner, mm.pool_opponent['Policy']))
            self.assertEqual(actual, [('Blue', 'H4'), ('Red', 'H4'), ('Blue', 'FrozenL50'), ('Red', 'FrozenL50')])

    def test_new_scenario_ranges_do_not_overlap_cpu_or_previous_training(self):
        smoke, main = [prepare.make_pair(self.base, Path('/r'), mode, Path('/r'))['R0']['pool'] for mode in ('smoke', 'main')]
        reserved = set(range(26101900, 26101900 + 2048)) | set(range(26110100, 26110191))
        smoke_range = set(range(smoke['seed'], smoke['seed'] + smoke['max_issued']))
        main_range = set(range(main['seed'], main['seed'] + main['max_issued']))
        self.assertFalse(smoke_range & main_range or reserved & (smoke_range | main_range))

    def test_replay_actor_seeding_uses_fixed_args(self):
        source = prepare.patch_replay((prepare.SOURCE / 'repo/handyrl/ReplayBuffer.py').read_text())
        node = next(n for n in ast.parse(source).body if isinstance(n, ast.ClassDef) and n.name == 'ReplayBuffer')
        calls = []
        from collections import deque
        namespace = dict(random=SimpleNamespace(seed=lambda x: calls.append(('python', x))),
                         np=SimpleNamespace(random=SimpleNamespace(seed=lambda x: calls.append(('numpy', x)))), deque=deque)
        exec(compile(ast.Module(body=[node], type_ignores=[]), '<actual ReplayBuffer>', 'exec'), namespace)
        namespace['ReplayBuffer']({'r1_replay_seed': 26124001})
        self.assertEqual(calls, [('python', 26124001), ('numpy', 26124001)])
        for seed in (True, -1, 2**32, '1'):
            with self.assertRaises(ValueError):
                namespace['ReplayBuffer']({'r1_replay_seed': seed})

    def test_full_runtime_preparation_without_model_load(self):
        with tempfile.TemporaryDirectory(prefix='reward_r1_') as directory:
            destination = Path(directory) / 'payload'
            outputs = prepare.prepare(destination, Path('/kaggle/working/reward_r1'))
            self.assertIn('repo/C0/model.pth', outputs)
            self.assertIn('helpers/launch_arm.py', outputs)
            self.assertIn('reference_train.py', outputs)
            self.assertEqual(prepare.sha(destination / 'reference_train.py'), prepare.PINS['repo/handyrl/train.py'])
            for name, digest in outputs.items():
                self.assertEqual(prepare.sha(destination / name), digest)
            with self.assertRaises(FileExistsError):
                prepare.prepare(destination, Path('/kaggle/working/reward_r1'))
        self.assertNotIn('torch', sys.modules)

    def test_gpu_harness_extracts_both_actual_loss_functions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'patched.py'
            path.write_text(prepare.patch_train(self.source))
            namespace = gpu_verify.extract(path, {})
            self.assertTrue(callable(namespace['compose_losses']))
            self.assertTrue(callable(namespace['compute_loss']))

    def test_gpu_execution_rejected_on_local_mac(self):
        with patch.object(sys, 'platform', 'darwin'), self.assertRaises(RuntimeError):
            gpu_verify.verify(None, None, None, None, None)
        from run_smoke import run
        with patch.object(sys, 'platform', 'darwin'), self.assertRaises(RuntimeError):
            run(None)


class ComparisonTests(unittest.TestCase):
    def test_full_plan_sizes_and_success(self):
        for stage, count in [('exploration', 510), ('confirmation', 1260)]:
            rows = input_rows(stage)
            result = compare.evaluate(rows, stage, 'all')
            self.assertEqual(result['rows'], count)
            self.assertEqual(result['status'], 'passed')
            self.assertEqual(result['seed_units'], 20 if stage == 'exploration' else 50)

    def test_primary_gate_uses_seed_units(self):
        rows = input_rows(phase='primary')
        result = compare.evaluate(rows, 'exploration', 'primary')
        self.assertEqual((result['rows'], result['seed_units']), (240, 20))
        expected = compare.estimate([.15 + .01 * (i % 4) for i in range(20)])
        self.assertAlmostEqual(result['estimates']['R1-R0/primary']['se'], expected['se'])

    def test_zero_se_cannot_pass_positive_gate(self):
        rows = input_rows(phase='primary')
        for row in rows:
            row['score'] = .75 if row['variant'] == 'R1' else .5
        result = compare.evaluate(rows, 'exploration', 'primary')
        self.assertEqual(result['status'], 'not_passed')
        self.assertEqual(result['estimates']['R1-R0/primary']['se'], 0)

    def test_missing_duplicate_extra_rejected(self):
        rows = input_rows(phase='primary')
        for changed in [rows[:-1], rows + [rows[0]], rows + input_rows()[-1:]]:
            with self.assertRaises(ValueError):
                compare.evaluate(changed, 'exploration', 'primary')

    def test_invalid_and_limit_violations_rejected(self):
        rows = input_rows(phase='primary')
        for name, value in [('score', math.nan), ('score', True), ('error', True), ('verified', False),
                            ('offline', False), ('cold', False), ('action_max_seconds', 3.0001),
                            ('peak_rss_gib', 7.5001), ('artifact_sha256', '')]:
            changed = copy.deepcopy(rows)
            changed[0][name] = value
            with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                compare.evaluate(changed, 'exploration', 'primary')

    def test_heldout_color_harm_cannot_hide_in_mixture(self):
        rows = input_rows()
        for row in rows:
            if row['variant'] == 'R1' and row['opponent'] == 'A25':
                row['score'] = .3 if row['color'] == 'Red' else .9
        result = compare.evaluate(rows, 'exploration', 'all')
        self.assertEqual(result['status'], 'not_passed')
        self.assertFalse(result['checks']['R1-R0/A25/Red/no_negative_2se'])
        self.assertTrue(result['checks']['R1-R0/heldout_nonnegative'])

    def test_r1_must_also_beat_c0(self):
        rows = input_rows(phase='primary')
        for row in rows:
            if row['variant'] == 'C0':
                row['score'] = .9
        result = compare.evaluate(rows, 'exploration', 'primary')
        self.assertTrue(result['checks']['R1-R0/primary_positive_2se'])
        self.assertFalse(result['checks']['R1-C0/primary_positive_2se'])
        self.assertEqual(result['status'], 'not_passed')


class AnalysisTests(unittest.TestCase):
    def test_all_raw_sha_and_discounted_reconstruction(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'analysis'
            analysis.main(output)
            summary = analysis.read(output / 'summary.json')
            self.assertEqual(sum(s['files'] for s in summary['sources']), 392)
            self.assertEqual(sum(s['bytes'] for s in summary['sources']), 26803273)
            self.assertEqual(sum(m['component_receipts'] for m in summary['matches']), 25125)
            self.assertEqual([m['undelivered_components'] for m in summary['matches']], [0] * 4)
            self.assertEqual(sum(m['outcome'] == 'loss' for m in summary['matches']), 2)
            self.assertTrue(all(float(m['focal_agent_mean_reward']) > 0 for m in summary['matches']))
            for name in ('agents.csv', 'terms.csv'):
                self.assertEqual((output / name).read_bytes(), (HERE / 'analysis' / name).read_bytes())

    def test_category_distinguishes_victim_and_shooter(self):
        self.assertEqual(analysis.category('MyReward02', 'self.pHitE_head'), 'being_hit')
        self.assertEqual(analysis.category('MyReward02', 'self.pHit_head'), 'shoot_down')
        with self.assertRaises(ValueError):
            analysis.category('MyReward02', 'new_unknown_term')


if __name__ == '__main__':
    unittest.main(verbosity=2)
