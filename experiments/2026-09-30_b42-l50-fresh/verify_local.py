"""4セル×4分割の代用実行、実ログ検査器、統計/異常停止を検査。実torch/ASRCは起動しない。"""
import contextlib
import copy
import io
import math
from pathlib import Path
import shutil
import sys
import tempfile
import time
import types
from unittest.mock import patch

from build_notebook import build, ROOT, HERE, PREVIOUS, ARCHIVE, read, digest
sys.path.append(str(ARCHIVE/'helpers'))
import artifacts
import check_outputs as outputs
from check_result import check_result
from fresh_analysis import analyze, validate_part, evidence
from trace_io import save
import verify_results


def reject(fn):
    try: fn()
    except (AssertionError, RuntimeError, ValueError, TimeoutError, FileNotFoundError): return
    raise AssertionError('invalid input accepted')


def execute(code, ns):
    with contextlib.redirect_stdout(io.StringIO()): exec(code, ns)


def main():
    notebooks, spec = build()
    assert [len(p['schedule']) for p in spec['parts']] == [48, 40, 40, 40]
    assert {s[4] for s in spec['schedule']} == {'L50', 'B42'}
    assert len({s[1] for s in spec['schedule'] if s[0] == 'evaluation'}) == 20
    # 本評価では各陣営/相手について、先に実行する候補は10 seedずつ。
    for color in spec['colors']:
        for opponent in spec['opponents']:
            firsts = [p['schedule'][i][4] for p in spec['parts'] for i in range(0, len(p['schedule']), 2)
                      if p['schedule'][i][0] == 'evaluation' and p['schedule'][i][2:4] == [color, opponent]]
            assert firsts.count('L50') == firsts.count('B42') == 10
    # 実シミュレーションの検証済み8ログで、引き続き同じチェッカーが使えることを確認。
    actual = read(ARCHIVE/'summary.json')
    real_rows = [r for r in actual['matches'] if r['seed'] == 26092916 and r['candidate'] in spec['candidates']]
    assert len(real_rows) == 8
    for row in real_rows:
        dest = ARCHIVE/row['directory']
        checked = dict(check_result(dest, row['color']), **outputs.check_outputs(dest, row))
        assert all(row[k] == v for k, v in checked.items())
    print('PASS: 検証済み実ログ8戦の再検査（追加戦の実シミュレーションではない）', flush=True)
    states = []
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        inputs = tmp/'inputs'
        bundle = inputs/'preparation'
        bundle.mkdir(parents=True)
        prep = ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3/submission_runtime_bundle'
        for name in ('payload', 'helpers', 'bundle_manifest.json'): (bundle/name).symlink_to(prep/name)
        (bundle/'runtime.tar.gz').write_bytes(b'fixture: runtime not restored')
        (bundle/'learner50_20260923_candidate.zip').symlink_to(ROOT/'submissions/learner50_20260923_candidate.zip')
        inventory = read(PREVIOUS/'recovery_inventory.json')
        for name, item in inventory.items():
            if name.startswith('weights_input/'):
                path = inputs/'defence-ai11'/name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.symlink_to(ROOT/item['stored'])
        work = tmp/'work'
        work.mkdir()
        fault = None
        calls = []
        namespaces = []
        for part, codes in enumerate(notebooks, 1):
            first = codes[0].replace("Path('/kaggle/working')", f'Path({str(work)!r})').replace("'/kaggle/input'", repr(str(inputs)))
            runtime = types.ModuleType('runtime')
            runtime.save = save
            runtime.run = lambda *a, **kw: None
            ns = {}
            with patch.object(artifacts, 'probe_offline', lambda: {'fixture': True}), patch.dict(sys.modules, {'runtime': runtime}):
                execute(first, ns)
            assert ns['BUNDLE'] == bundle and ns['state']['matches'] == []
            assert ns['state']['weight_input']['kind'] == 'directory'

            def fake(cmd, logfile, **kw):
                if cmd[1].endswith('restore_runtime.py') or cmd[1:3] == ['-m', 'pip']:
                    logfile.write_text('fixture'); return .1
                if cmd[1].endswith('check_runtime.py'):
                    shutil.copyfile(ARCHIVE/'environment.json', cmd[2]); return .1
                dest = Path(cmd[2])
                phase, opponent, seed, color, candidate = dest.name.split('_')
                assert cmd[4] == 'A' and kw['timeout'] == 600 and kw['deadline'] == ns['DEADLINE']
                assert kw['env']['PYTHONHASHSEED'] == seed and kw['env']['CUDA_VISIBLE_DEVICES'] == ''
                assert cmd[cmd.index('--time-out')+1] == '3.0' and cmd[cmd.index('--memory-limit')+1] == '7.5'
                agent = ns['REPO']/'SubmissionAgent'
                assert digest((agent/'model.pth').read_bytes()) == spec['weight_manifest']['candidates'][candidate]['sha256']
                assert digest((agent/'__init__.py').read_bytes()) == spec['agent_sha256']['eager_dependency']
                calls.append([phase, int(seed), color, opponent, candidate])
                if fault == 'process': raise RuntimeError('fixture process failure')
                source = ARCHIVE/f'matches/evaluation_{opponent}_26092916_{color}_L50'
                for name in ('0/validation_results.json', 'metrics.json', 'rng_initial.json', 'initial_config.json',
                             'trace_manifest.json', 'decision_manifest.json', 'match.log'):
                    target = dest/name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source/name, target)
                rng = read(dest/'rng_initial.json')
                rng.update(seed=int(seed), pythonhashseed=seed)
                save(dest/'rng_initial.json', rng)
                # 模擬フレームを物理の実測と混同しない。一時ディレクトリから外へ保存しない。
                (dest/'trace.jsonl.gz').write_bytes(b'fixture: no new simulation')
                if fault in ('warm', 'outside_timer'):
                    m = read(dest/'metrics.json')
                    m['cold_model_verified' if fault == 'warm' else 'includes_first_model_load'] = False
                    save(dest/'metrics.json', m)
                if fault == 'helper': (ns['HELPERS']/'cold_action_timing.py').write_text('tampered')
                if fault == 'pair' and candidate == 'B42': (dest/'rng_initial.json').write_text('{}')
                if fault == 'nan':
                    result = read(dest/'0/validation_results.json')
                    next(iter(result['details'].values()))['scores'][color] = float('nan')
                    save(dest/'0/validation_results.json', result)
                return .1

            ns['run'] = fake
            execute(codes[1], ns)
            execute(codes[2], ns)
            with patch.object(outputs, 'check_outputs', lambda *a: {}): execute(codes[3], ns)
            validate_part(ns['state'], spec)
            assert read(ns['OUT']/'analysis.json')['primary'] == 'not_evaluable'
            assert read(ns['OUT']/'analysis.json')['selection_candidates'] == []
            states.append(copy.deepcopy(ns['state']))
            namespaces.append(ns)
        assert calls == spec['schedule'] and sum(len(s['matches']) for s in states) == 168
        assert sum(len(s['paired_checks']) for s in states) == 84
        assert analyze(states, spec)['primary'] == 'not_evaluable'
        assert analyze(states, spec, recovered=True)['status'] == 'complete_recovered'
        # 回収器も全4分割を検査。新規の物理ログだけ代用し、それ以外のファイルSHA/結果は実検査。
        with patch.object(verify_results, 'check_outputs', lambda *a: {}):
            recovered = [verify_results.verify_part(n['OUT'], spec) for n in namespaces]
            assert analyze(recovered, spec, recovered=True)['status'] == 'complete_recovered'
            root = namespaces[0]['OUT']
            metric = root/states[0]['matches'][0]['directory']/'metrics.json'
            original = metric.read_bytes()
            metric.write_bytes(original+b'\n')
            reject(lambda: verify_results.verify_part(root, spec))
            metric.write_bytes(original)
            helper = root/'helpers/compare_validate.py'
            original = helper.read_bytes()
            helper.write_bytes(original+b'\n')
            reject(lambda: verify_results.verify_part(root, spec))
            helper.write_bytes(original)
        # 完了の代用結果から異常ケースを作り、成功・部分候補へ変換されないことを確認。
        for mutation in ('missing_part', 'duplicate_part', 'missing', 'duplicate', 'order', 'failed', 'plan', 'origin', 'code',
                         'weight', 'seed', 'nan', 'time', 'memory', 'pair', 'smoke', 'path'):
            bad = copy.deepcopy(states)
            row = bad[0]['matches'][0]
            if mutation == 'missing_part': bad.pop()
            if mutation == 'duplicate_part': bad[1] = copy.deepcopy(bad[0])
            if mutation == 'missing': bad[0]['matches'].pop()
            if mutation == 'duplicate': bad[0]['matches'].append(copy.deepcopy(row))
            if mutation == 'order': bad[0]['matches'].reverse()
            if mutation == 'failed': bad[0]['status'] = 'failed'
            if mutation == 'plan': bad[0]['plan_id'] = 'changed'
            if mutation == 'origin': row['provenance']['inherited'] = True
            if mutation == 'code': row['provenance']['agent_files']['__init__.py'] = 'changed'
            if mutation == 'weight': row['weight_sha256'] = 'changed'
            if mutation == 'seed': row['seed'] = 26092910
            if mutation == 'nan': row['score'] = float('nan')
            if mutation == 'time': row['max_team_action_seconds'] = 3.0
            if mutation == 'memory': row['peak_rss_bytes'] = 7.5*1024**3
            if mutation == 'pair': bad[0]['paired_checks'][0]['matched'] = False
            if mutation == 'smoke': row['phase'] = 'evaluation'
            if mutation == 'path': row['directory'] = '../../outside'
            report = analyze(bad, spec, recovered=True)
            assert report['primary'] == 'not_evaluable' and not report['selection_candidates'], mutation
        # 同じセル4でプロセス・初回ロード・SHA・予算・ペア・NaNの即停止を検査。
        ns = namespaces[-1]
        ns['PART'] = 1
        for fault in ('process', 'warm', 'outside_timer', 'helper', 'budget', 'pair', 'nan'):
            helper = ns['HELPERS']/'cold_action_timing.py'
            good = helper.read_bytes()
            ns['OUT'] = tmp/f'cpu_b42_l50_p1_fixture_{fault}'
            ns['OUT'].mkdir()
            ns['state'] = dict(status='ready_to_evaluate', matches=[], paired_checks=[], error_matches=0, active_match=None,
                part=1, planned_matches=48, run_id=ns['OUT'].name, comparison=spec, plan_id=spec['plan_id'])
            ns['DEADLINE'] = time.monotonic()+(1 if fault == 'budget' else 21600)
            with patch.object(outputs, 'check_outputs', lambda *a: {}): reject(lambda: execute(notebooks[0][3], ns))
            assert ns['state']['status'] == 'failed'
            assert len(ns['state']['matches']) == (1 if fault == 'pair' else 0)
            assert read(ns['OUT']/'analysis.json')['primary'] == 'not_evaluable'
            helper.write_bytes(good)
        print('PASS: 4セル×4回 / 168代用対戦 / 84対 / 原本Input選択 / 異常停止 / 旧標本・欠損・重複拒否', flush=True)

    def synthetic(mode):
        data = copy.deepcopy(states)
        for state in data:
            for row in state['matches']:
                wiggle = .005 if row['seed'] % 2 else -.005
                row['score'] = .4
                if row['candidate'] == 'B42':
                    row['score'] = (.6 if row['opponent'] == 'H4' else .4)+wiggle
                    if mode == 'uncertain' and row['opponent'] == 'H4': row['score'] = .4+wiggle
                    if mode == 'bench_adverse' and row['opponent'] == 'BenchMark': row['score'] = .2+wiggle
                    if mode == 'color_adverse' and row['opponent'] == 'H4': row['score'] = (.3 if row['color'] == 'Red' else .9)+wiggle
                    if mode == 'zero_positive' and row['opponent'] == 'H4': row['score'] = .6
                    if mode == 'zero_negative' and row['opponent'] == 'BenchMark': row['score'] = .2
                if row['phase'] == 'smoke': row['score'] = 0. if row['candidate'] == 'B42' else 1.
        return data

    for mode in ('positive', 'uncertain', 'bench_adverse', 'color_adverse', 'zero_positive', 'zero_negative'):
        report = analyze(synthetic(mode), spec, recovered=True)
        assert report['status'] == 'complete_recovered'
        assert report['selection_candidates'] == (['B42'] if mode == 'positive' else []), (mode, report)
        assert report['auto_adopt'] is False
        assert report['groups']['B42']['H4']['seed_balanced_score']['n'] == 20
        if mode == 'positive':
            delta = report['comparisons']['H4']['delta']
            assert math.isclose(delta['mean'], .2) and math.isclose(delta['se'], .005/math.sqrt(19))
            assert report['excluded_smoke_matches'] == 8
    assert evidence(dict(mean=.2, se=.1)) == 'positive_2se'
    assert evidence(dict(mean=-.2, se=.1)) == 'negative_2se'
    assert evidence(dict(mean=.199, se=.1)) == 'uncertain'
    assert not any(n in sys.modules for n in ('torch', 'ray', 'tensorflow', 'ASRCAISim1'))
    for part, codes in enumerate(notebooks, 1):
        md = (ROOT/f'kaggle_nb/notebooks/cpu_b42_l50_part{part}_cells.md').read_text()
        assert all('\n'+c.rstrip()+'\n```' in md for c in codes)
    print('PASS: seed単位SE / 2 SE境界 / 部分判定禁止 / 悪化・SE=0 / 疎通除外 / 実torch等未起動', flush=True)


if __name__ == '__main__': main()
