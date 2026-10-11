"""4セルの接続・7診断原票・段階停止をfixtureで確認。実モデルや対戦は実行しない。"""
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import types
from unittest.mock import patch

from build_notebook import build, ROOT, HERE, OLD_BUNDLE, sha


def execute(code, namespace):
    with contextlib.redirect_stdout(io.StringIO()):
        exec(code, namespace)


def save(path, data):
    Path(path).write_text(json.dumps(data, allow_nan=False) + '\n')


def write_match(path, card, executable):
    path.mkdir(parents=True, exist_ok=True)
    (path / '0').mkdir()
    # 手計算した例。敵機喪失数等から作らず、イベント命中1/発射4を固定。
    d = dict(schema='v1.1.0-hit-events-v1', distribution_version='1.1.0',
             score_basis='hit_events/all_fighters_remaining_missiles',
             hit_counts={'Red': 1, 'Blue': 0}, launched_missiles={'Red': 4, 'Blue': 2},
             hit_rates={'Red': .25, 'Blue': 0.0}, winner_hit_rate=.25, spent_time=600.0, time_bonus=.1)
    result = dict(status='success', own=card['color'], win=int(card['color'] == 'Red'),
                  loss=int(card['color'] == 'Blue'), draw=0,
                  details={'0': dict(scores={'Red': .775, 'Blue': .225}, endReason='ELIMINATION',
                                     error=False, red_error_message='', blue_error_message='', diagnostics=d)})
    save(path / '0/validation_results.json', result)
    save(path / 'metrics.json', dict(distribution_version='1.1.0', seed=card['seed'], peak_rss_bytes=900000000,
        python_version=[3, 10, 12], python_executable=executable,
        cpu_affinity=[0, 1, 2, 3], includes_first_model_load=True, model_warmup=False,
        team_action_seconds={'Red': [.3, .02], 'Blue': [.2, .01]}))
    (path / 'match.log').write_text('fixture only, no simulation executed\n')


def main():
    spec, codes = build()
    fake_runtime = types.ModuleType('runtime')
    fake_runtime.save = save
    fake_runtime.run = lambda *args, **kwargs: None
    groups = []
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        inputs, work = root / 'input', root / 'work'
        inputs.mkdir(); work.mkdir()
        bundle = inputs / 'old_bundle'
        bundle.mkdir()
        for name in list(spec['old_bundle_files']) + [spec['zip_name'], 'bundle_manifest.json']:
            p = bundle / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.symlink_to(ROOT / 'submissions' / name if name == spec['zip_name'] else OLD_BUNDLE / name)
        (bundle / 'runtime.tar.gz').write_bytes(b'fixture runtime archive: never execute')
        (inputs / 'new_distribution').symlink_to(ROOT / 'dist/linux', target_is_directory=True)
        (inputs / 'old_distribution').symlink_to(ROOT / 'zip_data/pre-v1.1.0-5aeecd6/dist/linux', target_is_directory=True)
        ns = {}
        first = codes[0].replace("Path('/kaggle/working')", f'Path({str(work)!r})').replace(
            "'/kaggle/input'", repr(str(inputs)))
        with patch.dict(sys.modules, {'runtime': fake_runtime}), patch('socket.create_connection', side_effect=OSError('fixture offline')):
            execute(first, ns)
        assert ns['state']['status'] == 'inputs_checked'
        assert ns['DIST'].resolve() == (ROOT / 'dist/linux').resolve()
        assert sha(ns['ZIP']) == spec['zip_sha256']
        assert sha(ns['REPO'] / 'SubmissionAgent/model.pth') == spec['agent_files']['model.pth']
        assert not (ns['REPO'] / 'CpuCheckpoint').exists()
        for name, expected in spec['overlay_sha256'].items():
            assert sha(ns['REPO'] / name) == expected
        groups.append('all input pins, new distribution selected, exact ZIP/weight/overlays')
        ns['VENV'] = root / 'defence_submission_venv310'
        commands = []
        def fake_run(command, logfile, **kwargs):
            commands.append(command)
            assert kwargs['deadline'] == ns['DEADLINE']
            logfile.write_text('fixture command: never execute\n')
            if command[1].endswith('restore_runtime.py'):
                (ns['VENV'] / 'bin').mkdir(parents=True)
                (ns['VENV'] / 'bin/python').write_text('fixture python: never execute')
            elif command[1:4] == ['-m', 'pip', 'install']:
                assert {'--no-index', '--no-deps', '--force-reinstall'} <= set(command)
                assert command[7:] == [str(ns['DIST'] / n) for n in spec['distribution']['wheels']]
                assert kwargs['env']['PIP_NO_INDEX'] == '1'
            elif command[1].endswith('check_runtime.py'):
                save(Path(command[2]), dict(distribution_version='1.1.0', fixture=True))
            elif command[1].endswith('validate_instrumented.py'):
                card = spec['schedule'][len(ns['state']['diagnostic_matches'])]
                assert command[3] == str(card['seed'])
                assert command[command.index('--time-out') + 1] == '3.0'
                assert command[command.index('--memory-limit') + 1] == '7.5'
                assert kwargs['timeout'] == 20*60
                write_match(logfile.parent, card, ns['PY'])
            elif command[1].endswith('check_result.py'):
                assert command[0] == ns['PY']
                metrics = json.loads((Path(command[2]) / 'metrics.json').read_text())
                assert metrics['python_executable'] == command[0]
                checked = ns['check_result'](command[2], json.loads(Path(command[3]).read_text()))
                checked.update(verification_python=[3, 10, 12], verification_executable=command[0])
                save(Path(command[4]), checked)
            elif command[1].endswith('pack_runtime.py'):
                Path(command[2]).write_bytes(b'fixture pack: never restore')
            return .1
        ns['run'] = fake_run
        execute(codes[1], ns)
        assert ns['state']['status'] == 'new_wheels_installed'
        groups.append('offline no-deps force reinstall of exactly nine pinned wheels')
        execute(codes[2], ns)
        assert ns['state']['status'] == 'ready_to_evaluate'
        with patch('artifacts.system_fingerprint', return_value={'fixture': True}):
            execute(codes[3], ns)
        assert ns['state']['status'] == 'v1.1.0_smoke_complete_pending_recovery'
        assert len(ns['state']['diagnostic_matches']) == 7 and ns['state']['error_matches'] == 0
        assert ns['state']['performance_samples_added'] == 0 and not ns['state']['auto_adopt']
        assert len([c for c in commands if c[1].endswith('validate_instrumented.py')]) == 7
        assert len([c for c in commands if c[1].endswith('check_result.py') and c[0] == ns['PY']]) == 7
        groups.append('four cells connect, raw score checks, seven diagnostics, zero performance/adoption')
        # エラー原票を成功に変換しない。最初の1戦で失敗したら残り6戦を開始しない。
        success_out = ns['OUT']
        ns['OUT'] = root / 'failed'; ns['OUT'].mkdir()
        ns['state'].update(status='ready_to_evaluate', diagnostic_matches=[], error_matches=0, active_match=None)
        attempted = []
        def fail_first(command, logfile, **kwargs):
            attempted.append(command)
            logfile.write_text('fixture simulated failure\n')
            raise RuntimeError('fixture failure')
        ns['run'] = fail_first
        try:
            execute(codes[3], ns)
        except RuntimeError:
            pass
        else:
            raise AssertionError('failure swallowed')
        failure = json.loads((ns['OUT'] / 'summary.json').read_text())
        assert failure['status'] == 'failed' and failure['error_matches'] == 1
        assert not failure['diagnostic_matches'] and len(attempted) == 1
        assert len(list((ns['OUT'] / 'matches').glob('*/match.log'))) == 1
        groups.append('first match failure stops all six later matches and preserves failure log')
        # 独立原票checkerの負例とDraw/零発射/時間点境界の正例。
        checker = ns['check_result']
        original = success_out / 'matches/00_BenchMark_BenchMark_Red'
        for i, mutate in enumerate([
            lambda r, m: r.update(status='error'),
            lambda r, m: r['details']['0']['scores'].update(Red=.9),
            lambda r, m: r['details']['0']['diagnostics']['hit_rates'].update(Red=.5),
            lambda r, m: m['team_action_seconds']['Blue'].__setitem__(0, 3.01),
            lambda r, m: m.update(peak_rss_bytes=8*1024**3),
            lambda r, m: m.update(model_warmup=True),
            lambda r, m: m.update(seed=0),
            lambda r, m: m.update(python_version=[3, 12, 12]),
        ]):
            target = root / f'bad{i}'
            shutil.copytree(original, target)
            r = json.loads((target / '0/validation_results.json').read_text())
            m = json.loads((target / 'metrics.json').read_text())
            mutate(r, m)
            save(target / '0/validation_results.json', r); save(target / 'metrics.json', m)
            try:
                checker(target, spec['schedule'][0])
            except (AssertionError, ValueError):
                pass
            else:
                raise AssertionError(f'invalid raw result accepted: {i}')
        for i, seconds in enumerate((900, 1350, 1800)):
            target = root / f'draw{i}'
            shutil.copytree(original, target)
            r = json.loads((target / '0/validation_results.json').read_text())
            r.update(win=0, loss=0, draw=1)
            d = r['details']['0']
            d.update(scores={'Red': .5, 'Blue': .5}, endReason='TIMEUP')
            d['diagnostics'].update(hit_counts={'Red': 0, 'Blue': 0}, launched_missiles={'Red': 0, 'Blue': 0},
                hit_rates={'Red': 0., 'Blue': 0.}, winner_hit_rate=0., spent_time=seconds,
                time_bonus=.1 * min(1, max(0, 2-seconds/900)))
            save(target / '0/validation_results.json', r)
            assert checker(target, spec['schedule'][0])['status'] == 'passed'
        groups.append('raw checker rejects eight invalid cases; Python 3.10 workers; draw/zero shots/time boundaries pass')
    report = dict(status='local_fixture_passed_only', groups=groups, group_count=len(groups),
                  notebook_sha256=spec['notebook_sha256'], diagnostic_matches_executed=0,
                  real_model_executed=False, real_simulator_executed=False, external_operations=0,
                  note='実Kaggle/NN/対戦は未実行。fixture成功は提出互換性を保証しない。')
    save(HERE / 'local_fixture_verification.json', report)
    print('PASS:', len(groups), 'fixture groups; real matches/model/Ray = 0')


if __name__ == '__main__':
    main()
