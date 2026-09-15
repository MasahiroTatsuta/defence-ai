"""確認Notebookのセル3と4を検証。シミュレータは記録済み結果を返すfixtureに置換する。"""
import ast
from contextlib import redirect_stdout
import hashlib
import importlib
import io
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / 'experiments/2026-09-15_h4-role-split/recovered/h4_20260914T184301Z_60bdcb'
nb = json.loads((ROOT / 'kaggle_nb/notebooks/h4_confirmation.ipynb').read_text())
codes = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
for i, code in enumerate(codes):
    compile(code, f'cell{i+1}', 'exec')

with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp) / 'repo'
    repo.mkdir()
    for name in ('Agents', 'common', 'src', 'tests'):
        shutil.copytree(ROOT / name, repo / name, ignore=shutil.ignore_patterns('__pycache__'))
    (repo / 'kaggle_nb').mkdir()
    shutil.copyfile(ROOT / 'kaggle_nb/run_matches.py', repo / 'kaggle_nb/run_matches.py')
    shutil.copyfile(ROOT / 'validate.py', repo / 'validate.py')
    # 対戦ライブラリだけをスタブ。NumPyとGymnasiumはKaggleと同バージョンの実物。
    (repo / 'ASRCAISim1').mkdir()
    (repo / 'ASRCAISim1/__init__.py').write_text('')
    (repo / 'ASRCAISim1/policy.py').write_text('class StandalonePolicy:\n    def __init__(self): pass\n')
    subprocess.run(['git', 'init', '-q', str(repo)], check=True)
    subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Notebook Test',
                    '-c', 'user.email=test@example.invalid', 'commit', '-q', '--allow-empty', '-m', 'fixture'], check=True)
    prepare = codes[2].replace("Path('/kaggle/working/defence-ai')", f'Path({str(repo)!r})')
    prepare = prepare.replace("'/tmp/venv310/bin/python'", repr(sys.executable))
    prepare = prepare.replace("Path('/kaggle/working')", f'Path({tmp!r})')
    scope = {}
    exec(compile(prepare, 'prepare-cell', 'exec'), scope)
    assert list(scope['AGENTS']) == ['B_h4', 'A_current']
    assert scope['RUN'].startswith('h4_confirm_')
    candidate_dir = repo / scope['AGENTS']['B_h4']
    for name, digest in scope['EXPECTED_CANDIDATE'].items():
        assert hashlib.sha256((candidate_dir / name).read_bytes()).hexdigest() == digest

    # 完走時の実観測を新Notebookの方策に渡し、行動範囲とJSON出力を全件確認。
    sys.path.insert(0, str(repo))
    from gymnasium import spaces
    import gymnasium
    import numpy as np
    assert gymnasium.__version__ == '1.2.2'
    assert np.__version__ == '1.26.4'
    module = importlib.import_module('.'.join(scope['AGENTS']['B_h4'].parts))
    space = spaces.Dict({k: spaces.Discrete(n) for k, n in
                        {'turn': 24, 'speed': 3, 'alt': 7, 'target': 6}.items()})
    actions_checked = 0
    for logfile in (FIXTURE / 'preflight').glob('*/*/0/log_0.json'):
        policy = module.getUserPolicy(json.loads((candidate_dir / 'args.json').read_text()))
        for snap in json.loads(logfile.read_text())['observations']:
            for obs in snap['data'].values():
                obs = {k: np.asarray(v, dtype=np.float32) for k, v in obs.items()}
                action = policy.step(obs, 0.0, False, {}, f"f{int(obs['own'][8])}", None, space)
                assert space.contains(action), action
                assert all(type(v) is int for v in action.values()), action
                json.dumps({'actions': [{'data': {'1': action}}]})
                actions_checked += 1

    # subprocess/Popen・保存・集計を本物のセル4で通す。対戦部分だけ記録データを返す。
    (repo / 'validate.py').write_text('''
import argparse, json, os, shutil
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--myagent-module-path'); p.add_argument('--color'); p.add_argument('--result-dir')
a,_=p.parse_known_args()
label=Path(a.myagent_module_path).name
source=Path(os.environ['H4_FIXTURE'])/'preflight'/label/a.color/'0'
dst=Path(a.result_dir)/'0'
shutil.copytree(source,dst)
if os.environ.get('H4_TEST_FAIL') == label:
    file=dst/'validation_results.json'
    data=json.loads(file.read_text()); data['status']='error'; file.write_text(json.dumps(data))
print('fixture preflight',label,a.color)
''')
    (repo / 'kaggle_nb/run_matches.py').write_text('''
import argparse, os, shutil
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--myagent-module-path'); p.add_argument('--json-out'); p.add_argument('--num',type=int)
a,_=p.parse_known_args()
assert a.num==100
label=Path(a.myagent_module_path).name
shutil.copyfile(Path(os.environ['H4_FIXTURE'])/(label+'.json'),a.json_out)
print('fixture batch',label)
''')
    os.environ['H4_FIXTURE'] = str(FIXTURE)
    with redirect_stdout(io.StringIO()):
        exec(compile(codes[3], 'evaluation-cell', 'exec'), scope)
    report = json.loads((scope['OUT'] / 'comparison.json').read_text())
    combined = json.loads((scope['OUT'] / 'combined.json').read_text())
    prior = json.loads((FIXTURE / 'comparison.json').read_text())
    assert math.isclose(report['B_minus_A'], prior['B_minus_A'])
    for label in ('A_current', 'B_h4'):
        assert combined['results'][label]['n'] == 400
        assert math.isclose(combined['results'][label]['mean'], prior['results'][label]['total']['mean'])
    # 平均の異なる標本の合成SEを、生の全データから計算した値と突き合わせる。
    parts = [[0.2, 0.4, 0.8], [0.3, 0.9, 0.6, 0.7]]
    inputs = [dict(n=len(p), mean=statistics.mean(p),
                   se=statistics.stdev(p)/math.sqrt(len(p)), outcomes={}) for p in parts]
    pooled = scope['pooled'](inputs)
    flat = sum(parts, [])
    assert math.isclose(pooled['mean'], statistics.mean(flat))
    assert math.isclose(pooled['se'], statistics.stdev(flat)/math.sqrt(len(flat)))
    # 終了コード0でも疎通JSONがerrorなら、比較開始前に停止する。
    scope['OUT'] = Path(tmp) / 'failed'
    scope['OUT'].mkdir()
    os.environ['H4_TEST_FAIL'] = 'B_h4'
    try:
        with redirect_stdout(io.StringIO()):
            exec(compile(codes[3], 'evaluation-cell', 'exec'), scope)
    except RuntimeError:
        assert not (scope['OUT'] / 'comparison.json').exists()
    else:
        raise AssertionError('Preflight error was ignored')
    finally:
        os.environ.pop('H4_TEST_FAIL', None)
        os.chdir(ROOT)
    print(f'PASS: real Gymnasium 1.2.2 / NumPy 1.26.4; {actions_checked} recorded observations serialize correctly.')
    print('PASS: full preparation; candidate/evaluation hashes; subprocess/save/summary; pooled SE; error stop.')
