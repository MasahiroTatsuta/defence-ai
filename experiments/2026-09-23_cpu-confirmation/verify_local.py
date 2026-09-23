"""実回収物と疑似実行による検査。torch・Ray・シミュレータは起動しない。"""
import contextlib
import copy
import io
import json
import math
from pathlib import Path
import shutil
import statistics
import tempfile
import time

from analyze_confirmation import MODEL, PLANNED_MATCHES, analyze, schedule
from build_notebook import build, CPU, ROOT


def execute(code, namespace):
    with contextlib.redirect_stdout(io.StringIO()):
        exec(code, namespace)


def verify_decisions():
    def fixture(mean):
        return dict(status='passed', planned_matches=PLANNED_MATCHES, error_matches=0,
            active_match=None, matches=[dict(model=MODEL, repeat=r, opponent=o, color=c,
                score=mean+(-0.1 if r % 2 else 0.1), outcome='win') for r, o, c in schedule()])
    for mean, expected in [(0.65, 'h4_advantage_candidate'), (0.35, 'h4_disadvantage'), (0.51, 'inconclusive')]:
        state = fixture(mean)
        report = analyze(state)
        assert report['complete'] and report['primary']['decision'] == expected
        scores = [r['score'] for r in state['matches'] if r['opponent'] == 'H4']
        assert math.isclose(report['primary']['se'], statistics.stdev(scores)/math.sqrt(80))
    # 80戦側で既に大差でも、計160戦完走までは保留。
    state = fixture(0.65)
    for change in [dict(status='evaluating'), dict(status='failed'), dict(status='budget_exhausted'),
                   dict(error_matches=1), dict(active_match='still_running'), dict(planned_matches=80),
                   dict(matches=state['matches'][:-1]), dict(matches=state['matches']+[state['matches'][0]])]:
        assert analyze(dict(state, **change))['primary']['decision'] == 'pending'
    # Red/Blueの大差を検出したら、総平均が高くても原因確認を優先。
    for row in state['matches']:
        row['score'] += 0.15 if row['color'] == 'Red' else -0.15
    assert analyze(state)['primary']['decision'] == 'diagnostic_review_required'
    for row in state['matches']:
        row['score'] = 0.5
    assert analyze(state)['primary']['decision'] == 'pending'  # SE=0は無限大にしない。


def main():
    verify_decisions()
    codes, files = build()
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        inputs, working = temp/'input', temp/'working'
        inputs.mkdir()
        working.mkdir()
        (inputs/'long').mkdir()
        weight = inputs/'long/Learner-50.pth'
        weight.symlink_to(CPU/'payload/eval/CpuCheckpoint/model.pth')
        (inputs/'alias').symlink_to(inputs/'long', target_is_directory=True)
        (inputs/'loop').symlink_to(inputs, target_is_directory=True)
        first = codes[0].replace("os.walk('/kaggle/input',", f"os.walk({str(inputs)!r},").replace(
            "OUT = Path('/kaggle/working')", f"OUT = Path({str(working)!r})")
        ns = {}
        execute(first, ns)
        assert set(ns['state']['checkpoint_sources']) == {MODEL}
        assert not (ns['REPO']/'CpuShort').exists()
        # 全payloadが今回同梱物と一致。方策と評価器はbuild側で実測済みhashと照合。
        for name, content in files.items():
            assert (ns['PAYLOAD']/name).read_text() == content
            if name.endswith('.py'):
                compile(content, name, 'exec')
        calls = []
        def setup_run(command, logfile, **kwargs):
            calls.append(command)
            logfile.write_text('fixture only\n')
            return 0.1
        def distribution(*args):
            dist = temp/'dist'
            dist.mkdir(exist_ok=True)
            return dist
        ns['run'], ns['select_distribution'] = setup_run, distribution
        wheels = ns['WHEEL_HASHES']
        ns['WHEEL_HASHES'] = {}  # wheel選択器は変更せず、ここではセル連結・コマンドを検査。
        execute(codes[1], ns)
        ns['WHEEL_HASHES'] = wheels
        execute(codes[2], ns)
        assert ns['state']['status'] == 'ready_to_evaluate'
        assert any('torch==2.7.0+cpu' in c for c in calls)
        assert [c[-1] for c in calls if 'check_environment.py' in c[1]] == [MODEL]
        assert not any('train' in c for c in calls)
        ready = copy.deepcopy(ns['state'])
        initial_out = ns['OUT']
        seen = []
        def match_run(command, logfile, **kwargs):
            assert kwargs['timeout'] == 600 and kwargs['deadline'] == ns['DEADLINE']
            assert command[command.index('--time-out')+1] == '3.0'
            assert command[command.index('--memory-limit')+1] == '7.5'
            assert command[command.index('--myagent-module-path')+1] == MODEL
            color = command[command.index('--color')+1]
            opponent = command[command.index('--opponent-module-path')+1].split('/')[-1]
            repeat = int(logfile.parent.name.split('_')[0])
            seen.append((repeat, opponent, color))
            source = CPU/'matches'/f'{repeat % 10}_{MODEL}_{opponent}_{color}'
            shutil.copytree(source/'0', logfile.parent/'0')
            shutil.copy2(source/'metrics.json', logfile.parent/'metrics.json')
            shutil.copy2(source/'match.log', logfile)
            return 0.1
        ns['run'] = match_run
        execute(codes[3], ns)
        assert ns['state']['status'] == 'passed' and len(ns['state']['matches']) == 160
        assert seen == list(schedule()) and len(set(seen)) == 160
        for offset in range(0, 160, 4):
            assert {(o, c) for _, o, c in seen[offset:offset+4]} == {
                (o, c) for o in ('H4', 'BenchMark') for c in ('Red', 'Blue')}
        report = json.loads((ns['OUT']/'aggregate.json').read_text())
        assert report['complete'] and report['error_matches'] == 0
        for opponent in ('BenchMark', 'H4'):
            assert report['groups'][f'{opponent}/all']['n'] == 80
            assert all(report['groups'][f'{opponent}/{color}']['n'] == 40 for color in ('Red', 'Blue'))
            scores = [r['score'] for r in ns['state']['matches'] if r['opponent'] == opponent]
            assert report['groups'][f'{opponent}/all']['mean'] == statistics.mean(scores)
            assert report['groups'][f'{opponent}/all']['se'] == statistics.stdev(scores)/math.sqrt(80)

        def reset(label, budget=3600):
            ns['state'] = copy.deepcopy(ready)
            ns['OUT'] = temp/label
            ns['OUT'].mkdir()
            ns['DEADLINE'] = time.monotonic()+budget
            ns['run'] = match_run
        reset('budget', 60)
        execute(codes[3], ns)
        assert ns['state']['status'] == 'budget_exhausted' and not ns['state']['matches']
        assert json.loads((ns['OUT']/'aggregate.json').read_text())['primary']['decision'] == 'pending'
        reset('partial_budget')
        def budget_run(*args, **kwargs):
            elapsed = match_run(*args, **kwargs)
            ns['DEADLINE'] = time.monotonic()+60
            return elapsed
        ns['run'] = budget_run
        execute(codes[3], ns)
        assert ns['state']['status'] == 'budget_exhausted' and len(ns['state']['matches']) == 1
        reset('failure')
        def failing(*args, **kwargs):
            if len(ns['state']['matches']) == 1:
                raise TimeoutError('fixture timeout')
            return match_run(*args, **kwargs)
        ns['run'] = failing
        try:
            execute(codes[3], ns)
            raise AssertionError('exception swallowed')
        except TimeoutError:
            pass
        state = json.loads((ns['OUT']/'summary.json').read_text())
        assert state['status'] == 'failed' and len(state['matches']) == 1
        assert state['error_matches'] == 1 and state['active_match']
        assert json.loads((ns['OUT']/'aggregate.json').read_text())['primary']['decision'] == 'pending'
        # セル4の手動再実行で前回結果を破壊しない。
        ns['state']['status'] = 'ready_to_evaluate'
        try:
            execute(codes[3], ns)
            raise AssertionError('rerun accepted')
        except AssertionError as exc:
            assert str(exc) != 'rerun accepted'
        assert len(ns['state']['matches']) == 1
        # 不正結果は成功行へ混ぜず、既存の検査器が拒否することを確認。
        for kind in ('timeout', 'nan', 'action_error', 'missing_metrics'):
            broken = temp/kind
            shutil.copytree(CPU/'matches/0_CpuCheckpoint_H4_Red', broken)
            result_path = broken/'0/validation_results.json'
            result = json.loads(result_path.read_text())
            detail = next(iter(result['details'].values()))
            if kind == 'timeout':
                with (broken/'match.log').open('a') as f:
                    f.write('\nTimeOut\n')
            elif kind == 'nan':
                detail['scores']['Red'] = float('nan')
                result_path.write_text(json.dumps(result))
            elif kind == 'action_error':
                detail['blue_error_message'] = 'fixture error'
                result_path.write_text(json.dumps(result))
            else:
                (broken/'metrics.json').unlink()
            try:
                ns['check_result'](broken, 'Red')
                raise AssertionError(f'{kind} accepted')
            except (ValueError, FileNotFoundError):
                pass
        # 短時間重みなしで成功済み。固定長時間重み欠落/破損は準備段階で停止。
        weight.unlink()
        for corrupt in (False, True):
            if corrupt:
                weight.write_bytes(b'wrong weight')
            bad = {}
            try:
                execute(first, bad)
                raise AssertionError('missing/corrupt accepted')
            except FileNotFoundError:
                assert bad['state']['status'] == 'failed'
        assert (initial_out/'summary.json').is_file()
    notebook = ROOT/'kaggle_nb/notebooks/cpu_confirmation.ipynb'
    assert notebook.stat().st_size < 1_000_000
    markdown = (notebook.parent/'cpu_confirmation_cells.md').read_text()
    assert all(f'```python\n{code.rstrip()}\n```' in markdown for code in codes)
    print('PASS: fixed input/hash, 4 cells, 160 balanced fixtures, SE/decision gates, budget/error retention, invalid results, missing/corrupt weight, notebook/Markdown parity')


if __name__ == '__main__':
    main()
