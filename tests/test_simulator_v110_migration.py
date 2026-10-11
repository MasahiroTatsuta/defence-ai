"""新版の計数・旧版分離・同版wheel識別を検査。実ASRC/Ray/torchは起動しない。"""
import ast
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path
import random
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import zipfile
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.result_metrics import build_diagnostics


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


batch = module('v110_batch', ROOT / 'kaggle_nb/run_matches.py')
dist = module('v110_distribution', ROOT / 'kaggle_nb/distribution.py')
checker = module('v110_checker', ROOT / 'experiments/2026-10-12_simulator-v1.1.0-migration/check_result.py')


class MigrationTests(unittest.TestCase):
    def test_upstream_executable_code_preserved(self):
        with zipfile.ZipFile(ROOT / 'zip_data/simulator_dist_v1.1.0.zip') as archive:
            expected = ast.parse(archive.read('src/fight.py'))
        actual = ast.parse((ROOT / 'src/fight.py').read_text())
        actual.body = [n for n in actual.body if not (isinstance(n, ast.ImportFrom) and n.module == 'result_metrics')]
        run = next(n for n in next(n for n in actual.body if isinstance(n, ast.ClassDef) and n.name == 'Fight').body
                   if isinstance(n, ast.FunctionDef) and n.name == 'run')
        run.body = [n for n in run.body if not (isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Subscript)
            and isinstance(n.targets[0].value, ast.Name) and n.targets[0].value.id == 'detail'
            and isinstance(n.targets[0].slice, ast.Constant) and n.targets[0].slice.value == 'diagnostics')]
        self.assertEqual(ast.dump(actual), ast.dump(expected))

    def test_actual_run_counts_events_and_dead_fighter_remaining_missiles(self):
        # 実Fight.run本体をスタブ環境で実行する。初期数/死亡数からの命中近似を拒否する例。
        tree = ast.parse((ROOT / 'src/fight.py').read_text())
        run = next(n for n in next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Fight').body
                   if isinstance(n, ast.FunctionDef) and n.name == 'run')
        ns = dict(defaultdict=defaultdict, np=types.SimpleNamespace(sum=sum), Fighter=Fighter,
                  nljson=dict, Entity=types.SimpleNamespace(from_json=lambda x: x),
                  build_diagnostics=build_diagnostics, time=__import__('time'), traceback=__import__('traceback'),
                  random=random, policyMapper=lambda name: name, wrap_get_action_from_obs=lambda *args: {},
                  step_foward=lambda **kwargs: kwargs['func'](kwargs['args'], kwargs['time_out']))
        exec(compile(ast.Module(body=[run], type_ignores=[]), 'stub-Fight.run', 'exec'), ns)
        manager = Manager()
        policy = types.SimpleNamespace(reset=lambda: None)
        user_module = types.SimpleNamespace(getUserPolicy=lambda args: policy, getUserAgentClass=lambda args: None)
        fight = types.SimpleNamespace(env=Environment(manager),
            match_config=dict(teams={c: dict(userModelID=c, userModuleID='stub', args={}) for c in ('Red', 'Blue')},
                              time_out=3.0, make_log=False), importedUserModules={'stub': user_module})
        with contextlib.redirect_stdout(io.StringIO()):
            winner, detail = ns['run'](fight)
        self.assertEqual(winner, 'Red')
        self.assertEqual(detail['diagnostics']['hit_counts'], {'Red': 1, 'Blue': 0})
        self.assertEqual(detail['diagnostics']['launched_missiles'], {'Red': 4, 'Blue': 2})
        self.assertEqual(detail['diagnostics']['hit_rates']['Red'], 0.25)
        self.assertAlmostEqual(detail['scores']['Red'], 0.775)
        self.assertEqual(detail['scores']['Blue'], 1 - detail['scores']['Red'])
        self.assertEqual(detail['numAlives']['Blue'], 0)  # 敵2機喪失でも命中1のみ
        self.assertNotIn('hit_rate', detail)
        self.assertNotIn('time_bonus', detail)

    def test_diagnostics_have_no_input_or_rng_effect(self):
        teams = ['Blue', 'Red']
        initial, remaining, hits = dict(Blue=8, Red=8), dict(Blue=8, Red=8), {}
        snapshot = copy.deepcopy((teams, initial, remaining, hits))
        rng = random.getstate()
        d = build_diagnostics(teams, initial, remaining, hits, 1800, 'Draw')
        self.assertEqual((teams, initial, remaining, hits), snapshot)
        self.assertEqual(random.getstate(), rng)
        self.assertEqual(d['hit_rates'], dict(Blue=0.0, Red=0.0))
        self.assertEqual(d['time_bonus'], 0.0)
        for seconds, bonus in [(0, .1), (900, .1), (1350, .05), (1800, 0), (2100, 0)]:
            self.assertAlmostEqual(build_diagnostics(teams, initial, remaining, hits, seconds, 'Draw')['time_bonus'], bonus)

    def test_timeout_never_overwrites_other_team(self):
        tree = ast.parse((ROOT / 'src/fight.py').read_text())
        node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'step_foward')
        ns = {'TimeoutError': TimeoutError}
        exec(compile(ast.Module(body=[node], type_ignores=[]), 'stub-timeout', 'exec'), ns)
        sample = {'Red_A1': 1, 'Blue_A1': 2, 'Red_A2': 3}
        args = [None] * 10
        args[6] = types.SimpleNamespace(sample=lambda: sample.copy())
        def failure(*args):
            raise TimeoutError()
        for team in ('Red', 'Blue'):
            args[9] = team
            with contextlib.redirect_stdout(io.StringIO()):
                result = ns['step_foward'](failure, args, 3.0)
            self.assertEqual(result, {k: v for k, v in sample.items() if k.startswith(team)})

    def test_new_metrics_and_legacy_never_mix(self):
        d = build_diagnostics(['Red', 'Blue'], dict(Red=8, Blue=8), dict(Red=4, Blue=8), dict(Red=1), 600, 'Red')
        r = batch.extract_diagnostics({'diagnostics': d}, 'Red')
        self.assertEqual(r['my_hits'], 1)
        self.assertEqual(r['my_hit_rate_all'], .25)
        row = dict(r, color='Red', crashed=False, outcome='win', error=False, scores={'Red': .775, 'Blue': .225}, endReason='ELIMINATION')
        summary = batch.summarize([row, dict(row, scores={'Red': .725, 'Blue': .275})])
        self.assertAlmostEqual(summary['mean_score'], .75)
        self.assertAlmostEqual(summary['score_se'], .025)
        invalid = dict(row, error=True, outcome='error', scores={'Red': 0, 'Blue': 0})
        self.assertEqual(batch.summarize([row, invalid])['mean_score'], .775)
        errors_only = batch.summarize([invalid, dict(invalid, error=False, outcome='unknown')])
        self.assertEqual((errors_only['valid_n'], errors_only['error']), (0, 2))
        self.assertIsNone(errors_only['mean_score'])
        json.dumps(errors_only, allow_nan=False)
        self.assertIn('未計測', batch.fmt('失敗', errors_only))
        legacy = dict(row, **batch.extract_diagnostics({'hit_rate': .1}, 'Red'))
        with self.assertRaises(ValueError):
            batch.summarize([row, legacy])
        for value in (float('nan'), float('inf'), -1):
            bad = copy.deepcopy(d)
            bad['spent_time'] = value
            with self.assertRaises(ValueError):
                batch.extract_diagnostics({'diagnostics': bad}, 'Red')
        with self.assertRaises(ValueError):
            batch.extract_diagnostics({'diagnostics': {}}, 'Red')

    def test_process_and_validator_failures_never_become_performance(self):
        d = build_diagnostics(['Red', 'Blue'], dict(Red=8, Blue=8), dict(Red=4, Blue=8), dict(Red=1), 600, 'Red')
        detail = dict(scores={'Red': .775, 'Blue': .225}, diagnostics=d, error=False,
                      endReason='ELIMINATION')
        with tempfile.TemporaryDirectory() as folder:
            result = Path(folder) / 'Red_0/0/validation_results.json'
            result.parent.mkdir(parents=True)
            args = types.SimpleNamespace(work_dir=folder, myagent_module_path='MyAgent',
                                         opponent_module_path='Opponent', youth=0, make_log=0)
            for returncode, status, message in [(0, 'success', None), (1, 'success', None),
                                               (0, 'error', None), (0, 'success', 'TimeOut')]:
                with self.subTest(returncode=returncode, status=status, message=message):
                    result.write_text(json.dumps(dict(status=status, details={'0': dict(detail, red_error_message=message)})))
                    proc = types.SimpleNamespace(returncode=returncode, stderr='', stdout='')
                    with patch.object(batch.subprocess, 'run', return_value=proc):
                        row = batch._run_one(('Red', 0, args))
                    passed = returncode == 0 and status == 'success' and not message
                    self.assertEqual(row['error'], not passed)
                    summary = batch.summarize([row])
                    self.assertEqual(summary['valid_n'], int(passed))
                    self.assertEqual(summary['error'], int(not passed))
                    self.assertEqual(summary['mean_score'], .775 if passed else None)

    def test_same_version_wheels_and_installed_native_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            new, old, installed = root / 'new', root / 'old', root / 'site'
            new.mkdir(); old.mkdir(); installed.mkdir()
            name = 'asrcaisim1-2.0.1-py3-none-any.whl'
            with zipfile.ZipFile(new / name, 'w') as wheel:
                wheel.writestr('ASRCAISim1/libCore.so', b'new-native-code')
                wheel.writestr('ASRCAISim1/core.py', b'x = 1\n')
            (new / 'requirements.txt').write_text(name + '\n')
            (old / name).write_bytes(b'old-same-version')
            (old / 'requirements.txt').write_bytes((new / 'requirements.txt').read_bytes())
            manifest = dict(distribution_version='1.1.0', wheels={name: dist.sha(new / name)},
                            requirements_sha256=dist.sha(new / 'requirements.txt'))
            self.assertEqual(dist.select_distribution(root, manifest).resolve(), new.resolve())
            with self.assertRaises(ValueError):
                dist.select_distribution(root, manifest, old)
            (root / 'alias').symlink_to(new, target_is_directory=True)
            (new / 'loop').symlink_to(root, target_is_directory=True)
            self.assertEqual(dist.select_distribution(root, manifest).resolve(), new.resolve())
            with zipfile.ZipFile(new / name) as wheel:
                wheel.extractall(installed)
            report = dist.verify_installed_wheels(new, manifest, installed)
            self.assertEqual(report[name]['installed_files_checked'], 2)
            (installed / 'ASRCAISim1/libCore.so').write_bytes(b'old-native-code')
            with self.assertRaises(ValueError):
                dist.verify_installed_wheels(new, manifest, installed)


class Fighter:
    def __init__(self, team, remaining, alive):
        self.team, self.numMsls, self.remMsls, self.alive = team, 8, 8, True
        self.final_remaining, self.final_alive = remaining, alive
    def getTeam(self):
        return self.team
    def isAlive(self):
        return self.alive


class Manager:
    def __init__(self):
        self.fighters = [Fighter('Red', 5, False), Fighter('Red', 7, True),
                         Fighter('Blue', 7, False), Fighter('Blue', 7, False)]
        self.callback = None
        self.ruler = types.SimpleNamespace(winner='Red', score={'Red': 0, 'Blue': 0}, manager=self,
                                           getEndReason=lambda: 'ELIMINATION', endReason=types.SimpleNamespace(name='ELIMINATION'))
    def getAssets(self, predicate):
        return [lambda f=f: f for f in self.fighters if predicate(f)]
    def getAgents(self):
        return []
    def getRuler(self):
        return lambda: self.ruler
    def addEventHandler(self, name, callback):
        assert name == 'Hit'
        self.callback = callback
    def getElapsedTime(self):
        return 600
    def getManagerConfig(self):
        return lambda: {}


class Environment:
    def __init__(self, manager):
        self.manager = manager
        self.observation_space, self.action_space = {}, {}
        self.policyMapper = lambda name: name
    def reset(self):
        return {}, {}
    def get_observation_space(self):
        return {}
    def get_action_space(self):
        return {}
    def step(self, actions):
        for f in self.manager.fighters:
            f.remMsls, f.alive = f.final_remaining, f.final_alive
        self.manager.callback({'wpn': types.SimpleNamespace(getTeam=lambda: 'Red')})
        return {}, {}, {'__all__': True}, {'__all__': False}, {}


if __name__ == '__main__':
    unittest.main()
