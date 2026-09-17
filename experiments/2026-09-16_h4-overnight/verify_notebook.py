"""実観測による方策検査、Notebook全体のfixture検査、実プロセスの時間制限検査。"""
import ast
from contextlib import redirect_stdout
import importlib
import io
import json
import math
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / 'experiments/2026-09-16_h4-near-lane/recovered/h4_lane_20260916T062339Z_4f635a'
nb = json.loads((ROOT / 'kaggle_nb/notebooks/h4_overnight.ipynb').read_text())
codes = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
for i, code in enumerate(codes):
    compile(code, f'cell{i+1}', 'exec')

with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp) / 'repo'
    repo.mkdir()
    for name in ('Agents', 'common', 'src', 'tests'):
        shutil.copytree(ROOT / name, repo / name, ignore=shutil.ignore_patterns('__pycache__'))
    (repo / 'kaggle_nb').mkdir()
    for name in ('validate.py', 'kaggle_nb/run_matches.py'):
        shutil.copyfile(ROOT / name, repo / name)
    (repo / 'ASRCAISim1').mkdir()
    (repo / 'ASRCAISim1/__init__.py').write_text('')
    (repo / 'ASRCAISim1/policy.py').write_text('class StandalonePolicy:\n    def __init__(self): pass\n')
    subprocess.run(['git', 'init', '-q', str(repo)], check=True)
    subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Notebook Test', '-c',
                    'user.email=test@example.invalid', 'commit', '-q', '--allow-empty', '-m', 'fixture'], check=True)
    prepare = codes[2].replace("Path('/kaggle/working/defence-ai')", f'Path({str(repo)!r})')
    prepare = prepare.replace("'/tmp/venv310/bin/python'", repr(sys.executable))
    prepare = prepare.replace("Path('/kaggle/working')", f'Path({tmp!r})')
    scope = dict(SESSION_STARTED_AT=time.time(), SESSION_BUDGET_SECONDS=8*3600)
    exec(compile(prepare, 'prepare-cell', 'exec'), scope)
    sys.path.insert(0, str(repo))
    from gymnasium import spaces
    import gymnasium
    import numpy as np
    assert gymnasium.__version__ == '1.2.2' and np.__version__ == '1.26.4'
    modules = {k: importlib.import_module('.'.join(v.parts)) for k, v in scope['AGENTS'].items()}
    params = {k: json.loads((v / 'args.json').read_text()) for k, v in scope['AGENTS'].items()}
    space = spaces.Dict({k: spaces.Discrete(n) for k, n in
                       {'turn': 24, 'speed': 3, 'alt': 7, 'target': 6}.items()})
    def step(p, obs, done=False):
        a = p.step(obs, 0.0, done, {}, f"f{int(obs['own'][8])}", None, space)
        assert space.contains(a) and all(type(v) is int for v in a.values())
        json.dumps({'actions': [{'data': {'1': a}}]}, allow_nan=False)
        return a
    checked = 0
    for log in (FIXTURE / 'preflight').glob('*/*/0/log_0.json'):
        policies = {k: m.getUserPolicy(params[k]) for k, m in modules.items()}
        off = modules['B_all_flank'].getUserPolicy(dict(params['B_all_flank'], innerRole='attack'))
        defender = modules['C_inner_defend'].RoleBasedPolicy(dict(params['C_inner_defend'], numAttackers=0))
        for snap in json.loads(log.read_text())['observations']:
            for obs in snap['data'].values():
                obs = {k: np.asarray(v, dtype=np.float32) for k, v in obs.items()}
                actions = {k: step(p, obs) for k, p in policies.items()}
                a, b, c = (actions[k] for k in modules)
                d = step(defender, obs)
                assert step(off, obs) == a
                if int(obs['own'][8]) in (1, 4):
                    assert a == b == c, 'Outer pair must be unchanged'
                else:
                    assert c == d, 'Inner defenders must use baseline defender policy'
                    if obs['threat'][0] > 0.5 or min(obs['own'][5:8]) < 30:
                        assert b == a
                assert b['target'] == a['target']
                checked += 1
    for idx, lane in ((2, -90), (3, 90)):
        p = modules['B_all_flank'].getUserPolicy(params['B_all_flank'])
        own = np.zeros(13, dtype=np.float32)
        own[0], own[5:8], own[8], own[9], own[11] = -100, 150, idx, 8, 1
        obs = dict(own=own, enemy=np.zeros(6), escorted=np.zeros(6), threat=np.zeros(2))
        assert step(p, obs)['turn'] == p._nearestTurnIndex(math.degrees(math.atan2(lane, 60)), 24)
        own[0], own[1], own[10] = -40, lane, 0.2
        step(p, obs)
        assert f'f{idx}' in p.flanked
        own[0], own[1], own[10] = -100, 0, 0
        step(p, obs)
        assert f'f{idx}' not in p.flanked
        p.flanked.add(f'f{idx}')
        step(p, obs, done=True)
        assert f'f{idx}' not in p.flanked

    # 対戦の代わりに既存疎通結果と、既知の分布を返す子プロセスを使う。
    (repo / 'validate.py').write_text('''
import argparse, json, os, shutil
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--myagent-module-path');p.add_argument('--color');p.add_argument('--result-dir')
a,_=p.parse_known_args();dst=Path(a.result_dir)/'0'
shutil.copytree(Path(os.environ['H4_FIXTURE'])/'preflight/A_h4'/a.color/'0',dst)
if os.environ['H4_MODE']=='preflight_error':
    f=dst/'validation_results.json';d=json.loads(f.read_text());d['status']='error';f.write_text(json.dumps(d))
''')
    (repo / 'kaggle_nb/run_matches.py').write_text('''
import argparse, json, os
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--myagent-module-path');p.add_argument('--num',type=int);p.add_argument('--json-out')
a,_=p.parse_known_args();label=Path(a.myagent_module_path).name
mode=os.environ['H4_MODE'];rows=[]
for color in ('Red','Blue'):
    for i in range(a.num):
        better=(label=='B_all_flank' and mode in ('improve','confirm_fail'))
        if 'confirmation' in a.json_out and mode=='confirm_fail':better=False
        score=(0.8 if better else 0.4)+(i%2)*0.1
        scores={color:score, ('Blue' if color=='Red' else 'Red'):1-score}
        rows.append(dict(color=color,status='success',crashed=False,error=False,
                         scores=scores,outcome='win' if score>0.5 else ('draw' if score==0.5 else 'loss')))
if mode=='nan':rows[0]['scores']['Red']=float('nan')
if mode=='missing':rows.pop()
if mode=='match_error':rows[0]['error']=True
Path(a.json_out).write_text(json.dumps(dict(matches=rows)))
''')
    os.environ['H4_FIXTURE'] = str(FIXTURE)
    # 通常の2秒pollだけ短縮。他の時間管理・判定コードは本番と同じ。
    evaluation = codes[3].replace('time.sleep(min(2,', 'time.sleep(min(0.01,')
    def execute(mode, extra=None, code=evaluation):
        out = Path(tmp) / mode
        out.mkdir()
        local = dict(scope, OUT=out, SESSION_STARTED_AT=time.time())
        if extra:
            local.update(extra)
        os.environ['H4_MODE'] = mode
        failure = None
        try:
            with redirect_stdout(io.StringIO()):
                exec(compile(code, 'evaluate-cell', 'exec'), local)
        except Exception as exc:
            failure = exc
        return local, json.loads((out / 'summary.json').read_text()), failure
    equal, summary, failure = execute('equal')
    assert failure is None and summary['status'] == 'complete' and summary['complete_main_matches'] == 600
    assert not (equal['OUT'] / 'confirmation.json').exists()
    improved, summary, failure = execute('improve')
    assert failure is None and summary['complete_main_matches'] == 800
    confirm = json.loads((improved['OUT'] / 'confirmation.json').read_text())
    assert confirm['improved'] and confirm['candidate'] == 'B_all_flank'
    assert confirm['A']['n'] == confirm['B']['n'] == 100
    failed, summary, failure = execute('confirm_fail')
    assert failure is None and summary['complete_main_matches'] == 800
    assert not json.loads((failed['OUT'] / 'confirmation.json').read_text())['improved']
    for mode in ('preflight_error', 'nan', 'missing', 'match_error'):
        local, summary, failure = execute(mode)
        assert isinstance(failure, RuntimeError) and summary['status'] == 'error'
        assert not (local['OUT'] / 'screening.json').exists()
    local, summary, failure = execute('exhausted', dict(SESSION_STARTED_AT=time.time()-8*3600))
    assert failure is None and summary['status'] == 'budget_stopped' and summary['complete_main_matches'] == 0
    local, summary, failure = execute('forecast_stop', dict(SESSION_BUDGET_SECONDS=600))
    assert failure is None and summary['status'] == 'budget_stopped' and summary['complete_main_matches'] == 0
    # 最初の1ブロック保存直後に残時間をなくす。未完了の段階は比較しない。
    partial_code = evaluation.replace("print('保存:', stem", "DEADLINE_UNUSED = None\n            globals()['DEADLINE'] = time.monotonic()\n            print('保存:', stem")
    local, summary, failure = execute('partial_stop', code=partial_code)
    assert failure is None and summary['status'] == 'budget_stopped' and summary['complete_main_matches'] == 40
    assert not (local['OUT'] / 'screening.json').exists()
    assert not json.loads((local['OUT'] / 'screening_progress.json').read_text())['complete']

    # 実際の無出力プロセスと孫プロセスを停止する（シミュレータは起動しない）。
    watchdog = {k: globals()[k] for k in ('os', 'signal', 'subprocess', 'time')}
    tree = ast.parse(codes[3])
    wanted = {'BudgetStop', 'remaining', 'stop_group', 'run'}
    defs = ast.Module(body=[n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in wanted], type_ignores=[])
    exec(compile(defs, 'watchdog', 'exec'), watchdog)
    watchdog.update(DEADLINE=time.monotonic()+1.5, SAVE_RESERVE=0)
    pidfile = Path(tmp) / 'child.pid'
    childcode = 'import time; time.sleep(60)'
    parentcode = f"import subprocess,sys,time,pathlib;p=subprocess.Popen([sys.executable,'-c',{childcode!r}]);pathlib.Path({str(pidfile)!r}).write_text(str(p.pid));time.sleep(60)"
    try:
        watchdog['run']([sys.executable, '-c', parentcode], Path(tmp)/'silent.txt', 60)
    except watchdog['BudgetStop']:
        pass
    else:
        raise AssertionError('Silent process did not time out')
    pid = int(pidfile.read_text())
    # zombieは終了済みとして扱う。走行中の子孫が残っていないことを確認。
    result = subprocess.run(['ps', '-p', str(pid), '-o', 'stat='], capture_output=True, text=True)
    assert result.returncode != 0 or result.stdout.strip().startswith('Z'), result.stdout
    watchdog.update(DEADLINE=time.monotonic()+60)
    try:
        watchdog['run']([sys.executable, '-c', childcode], Path(tmp)/'hung.txt', 0.2)
    except RuntimeError:
        pass
    else:
        raise AssertionError('Per-command timeout failed')
    os.chdir(ROOT)
    print(f'PASS: {checked} recorded observations, 5 policies, JSON, action space, role invariants and resets.')
    print('PASS: full cells 3/4, 600/800 schedules, independent confirmation, errors/NaN/missing rows, budget partial save.')
    print('PASS: real silent process and descendant deadline termination; per-command timeout.')
