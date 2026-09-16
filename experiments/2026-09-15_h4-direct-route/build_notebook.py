"""完走済みNotebookと固定した方策から、直行経路比較の全セルを生成する。"""
import json
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
REC = ROOT / 'experiments/2026-09-15_h4-confirmation/recovered/h4_confirm_20260915T051504Z_c189c9'
nb = json.loads((REC / 'defence-ai.ipynb').read_text())
old = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
manifest = json.loads((REC / 'manifest.json').read_text())
h4 = (REC / 'B_h4/__init__.py').read_text()
direct = (HERE / 'route_policy.py').read_text()

prepare = '''import os, json, shutil, hashlib, subprocess, uuid
from pathlib import Path
from datetime import datetime, timezone
REPO = Path('/kaggle/working/defence-ai')
PY = '/tmp/venv310/bin/python'
os.chdir(REPO)
os.environ.update(OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
subprocess.run([PY, 'tests/test_rulebased_v1_policy.py'], check=True)
RUN = 'h4_route_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:6]
OUT = Path('/kaggle/working') / RUN
WORK = Path('_sweep') / RUN
OUT.mkdir()
WORK.mkdir(parents=True)
BASE = Path('Agents/RuleBasedV1')
'''
prepare += 'EXPECTED_BASE = ' + json.dumps(manifest['baseline_sha256'], indent=4) + '\n'
prepare += 'EXPECTED_EVALUATION = ' + json.dumps(manifest['evaluation_sha256'], indent=4) + '\n'
prepare += 'EXPECTED_H4 = ' + json.dumps(manifest['candidate_sha256'], indent=4) + '\n'
prepare += "H4_SOURCE = r'''" + h4 + "'''\n"
prepare += "DIRECT_SOURCE = r'''" + direct + "'''\n"
prepare += '''
for name, digest in EXPECTED_BASE.items():
    if hashlib.sha256((BASE / name).read_bytes()).hexdigest() != digest:
        raise RuntimeError(f'旧基準のコードが異なります: {name}')
for name, digest in EXPECTED_EVALUATION.items():
    if hashlib.sha256(Path(name).read_bytes()).hexdigest() != digest:
        raise RuntimeError(f'評価環境のコードが異なります: {name}')
AGENTS = {label: WORK / label for label in ('A_h4', 'B_direct')}
for label, dst in AGENTS.items():
    shutil.copytree(BASE, dst, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    (dst / '__init__.py').rename(dst / 'baseline_policy.py')
    params = json.loads((dst / 'args.json').read_text())
    params['numAttackers'] = 4
    if label == 'B_direct':
        params['skipFlankWaypoint'] = True
    (dst / 'args.json').write_text(json.dumps(params, indent=2))
    (dst / '__init__.py').write_text(H4_SOURCE if label == 'A_h4' else DIRECT_SOURCE)
    shutil.copytree(dst, OUT / label)
for name, digest in EXPECTED_H4.items():
    if hashlib.sha256((AGENTS['A_h4'] / name).read_bytes()).hexdigest() != digest:
        raise RuntimeError(f'対照H4が完走版と異なります: {name}')

# 両方策を実物の行動空間で検査。被弾警報・境界・通常進出でJSON化を確認する。
for label, path in AGENTS.items():
    subprocess.run([PY, '-c', \'\'\'
import importlib, json, sys
import numpy as np
from gymnasium import spaces
from pathlib import Path
path = Path(sys.argv[1])
module = importlib.import_module('.'.join(path.parts))
config = json.loads((path/'config.json').read_text())
args = json.loads((path/'args.json').read_text())
space = spaces.Dict({k: spaces.Discrete(n) for k,n in {
    'turn':len(config['turnTable']), 'speed':len(config['speedTable']),
    'alt':len(config['altTable']), 'target':1+config['maxEnemyNum']}.items()})
for idx in (1,2,3,4):
    for warning,margin in ((0,150),(1,150),(0,10)):
        own=np.zeros(13,dtype=np.float32)
        own[0],own[5:8],own[8],own[9],own[11]=-100,margin,idx,8,0.01
        obs={'own':own,'escorted':np.zeros(6),'enemy':np.zeros(6),'threat':np.array([warning,20.0])}
        action=module.getUserPolicy(args).step(obs,0.0,False,{},'f',None,space)
        json.dumps({'actions':[{'data':{'1':action}}]})
        assert space.contains(action) and all(type(v) is int for v in action.values()), action
print(sys.argv[1], '行動範囲・JSON保存 OK')
\'\'\', str(path)], check=True)

manifest = dict(run=RUN, phase='direct_route', reference_run='h4_confirm_20260915T051504Z_c189c9',
    git_head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
    baseline_sha256=EXPECTED_BASE, evaluation_sha256=EXPECTED_EVALUATION,
    conditions={k:str(v) for k,v in AGENTS.items()},
    condition_sha256={label:{p.name:hashlib.sha256(p.read_bytes()).hexdigest()
        for p in path.iterdir() if p.is_file()} for label,path in AGENTS.items()},
    note='Independent random matches, not paired seeds; preflight excluded.')
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
(OUT/'installed_packages.txt').write_text(subprocess.check_output([PY,'-m','pip','freeze'],text=True))
print('準備完了:',OUT)
'''

# 完走した2条件比較の実行・エラー判定を再利用する。
evaluate = old[3].split('# 初回と追試を混同しないよう')[0]
evaluate = evaluate.replace('A_current', 'A_h4').replace('B_h4', 'B_direct')
evaluate = evaluate.replace('独立追試でもH4が2 SE以上改善。採用候補として保存する。',
                            '経由点省略は改善候補。独立追試で確認してから採用する。')
evaluate = evaluate.replace('このH4試作は悪化。採用しない。', '経由点省略は悪化。経由点ありのH4を維持する。')
evaluate = evaluate.replace('差を区別できない。現行を維持する。', '差を区別できない。経由点ありのH4を維持する。')
evaluate += '''
# 決着の早さは勝利試合を分けて確認。早く負けたことを高速化と取り違えない。
diagnostics = {}
for label in AGENTS:
    rows = read_complete(OUT / f'{label}.json', N)
    wins = [m for m in rows if m['outcome']=='win']
    times = [m['spentTime'] for m in wins if isinstance(m.get('spentTime'),(int,float))
             and math.isfinite(m['spentTime'])]
    diagnostics[label] = dict(wins=len(wins), losses=sum(m['outcome']=='loss' for m in rows),
        wins_under900=sum(t < 900 for t in times), win_time_samples=len(times),
        mean_win_time=statistics.mean(times) if times else None)
(OUT/'diagnostics.json').write_text(json.dumps(diagnostics,ensure_ascii=False,indent=2))
print('補助指標（主判定は平均スコア）:', diagnostics)
'''
intro = '''# H4の経由点省略：2条件比較

H4は初回と追試で改善を確認済み（累計400戦の平均0.6101、勝率74.75%）。
次は既存H4を対照に、1・4号機の迂回経由点を省く変更だけを検証する。

| 条件 | 進出経路 | 戦数 |
|---|---|---:|
| A_h4 | 確認済みH4。まず(x=-40,y=±90)kmを経由 | 200 |
| B_direct | 経由点を省略。推定敵護衛対象機が見えればその方向、見えなければ(x=100,y=±90)kmへ | 200 |

内側2・3号機、射撃、MWS回避、場外対策、高度、速度は同じ。
前進距離を短縮する一方、中央寄りを通って損失が増える可能性もあるため、速さだけで採用しない。
主指標は今回のB−Aの平均スコア差とSE。2 SE以上改善なら追試、そうでなければ既存H4を維持。
勝率、900秒以内の勝利数、勝利試合の平均決着時間は補助指標。

Kaggle：CPU / Internet ON / Dataset masahirotatsuta/asrc-simulator-dist / Secret GITHUB_TOKEN。
全4セルをSave & Run Allで実行。既存Notebookではセル1・2を残し、セル3・4を両方置換する。
両条件・両陣営の疎通4戦後、各Red100＋Blue100戦、計400戦。約3時間が目安。
方策はセル内に同梱。GitHubへのpushは不要。
出力はh4_route_<日時>_<識別子>/。comparison.json、diagnostics.json、各条件のjson、manifest.jsonを回収する。
'''
codes = [old[0], old[1], prepare, evaluate]
for i, code in enumerate(codes, 1):
    compile(code, f'cell{i}', 'exec')
out = dict(nbformat=4, nbformat_minor=4,
    metadata={'kernelspec': {'display_name':'Python 3','language':'python','name':'python3'},
              'language_info':{'name':'python'}},
    cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))]
    + [dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=c.splitlines(True)) for c in codes])
(ROOT/'kaggle_nb/notebooks/h4_direct_route.ipynb').write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n')
md = intro
for i, code in enumerate(codes, 1):
    md += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
(ROOT/'kaggle_nb/notebooks/h4_direct_route_cells.md').write_text(md)
(HERE/'plan.md').write_text(intro)
print('Generated: h4_direct_route.ipynb / h4_direct_route_cells.md; all 4 cells compile.')
