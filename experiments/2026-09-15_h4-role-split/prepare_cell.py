# 既存のリポジトリ取得・setup.sh validateのセルの後で実行する。
import os, json, shutil, hashlib, subprocess, uuid
from pathlib import Path
from datetime import datetime, timezone

REPO = Path('/kaggle/working/defence-ai')
PY = '/tmp/venv310/bin/python'
os.chdir(REPO)
os.environ.update(OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
subprocess.run([PY, 'tests/test_rulebased_v1_policy.py'], check=True)

RUN = 'h4_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:6]
OUT = Path('/kaggle/working') / RUN
WORK = Path('_sweep') / RUN
OUT.mkdir()
WORK.mkdir(parents=True)
BASE = Path('Agents/RuleBasedV1')

# 引き継ぎ時のコードと同じ基準で比較する。文書だけの更新は許容する。
EXPECTED = {
    '__init__.py': '9adcb498fe24f3914be65472f6b623d721f48fed3ffa1a3bdf6a05fe695ab2e7',
    'agent.py': '58b3a56f7911b424f5842cca0b9c5eccf46040676076ab1758f23bc76b20d7c5',
    'args.json': '655ed9735435207368629957050e2405bd39581862da24a30a42bafbf84e8ea4',
    'config.json': '7ae285da505f6dc5ffb1b06b0d06043d76a45a74d472fa575b46743c3136edc3',
}
for name, digest in EXPECTED.items():
    if hashlib.sha256((BASE / name).read_bytes()).hexdigest() != digest:
        raise RuntimeError(f'基準コードが違います: {name}。古いNotebook／変更済みAgentか確認してください。')
AGENTS = {label: WORK / label for label in ('A_current', 'B_h4')}
for dst in AGENTS.values():
    shutil.copytree(BASE, dst, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
b = AGENTS['B_h4']
(b / '__init__.py').rename(b / 'baseline_policy.py')
params = json.loads((b / 'args.json').read_text())
params['numAttackers'] = 4  # 2・3号機は既存アタッカー、1・4号機を外周進出へ
(b / 'args.json').write_text(json.dumps(params, indent=2))

# H4_SOURCEは配布Notebookではこの位置に埋め込まれる。
(b / '__init__.py').write_text(H4_SOURCE)
# 実物のDiscrete.nを使い、対戦開始前に行動ログのJSON化を確認する。
subprocess.run([PY, '-c', '''
import importlib, json, sys
import numpy as np
from gymnasium import spaces
module = importlib.import_module(sys.argv[1])
params = json.loads(open(sys.argv[2]).read())
space = {k: spaces.Discrete(n) for k, n in
         {'turn': 24, 'speed': 3, 'alt': 7, 'target': 6}.items()}
for idx in (1, 2, 3, 4):
    for warning, margin in ((0, 150), (1, 150), (0, 10)):
        own = np.zeros(13, dtype=np.float32)
        own[0], own[5:8], own[8], own[9], own[11] = -100, margin, idx, 8, 0.01
        obs = {'own': own, 'escorted': np.zeros(6), 'enemy': np.zeros(6),
               'threat': np.array([warning, 20.0])}
        action = module.getUserPolicy(params).step(obs, 0.0, False, {}, 'test', None, space)
        json.dumps({'actions': [{'data': {'1': action}}]})
        assert all(type(v) is int and space[k].contains(v) for k, v in action.items()), action
print('H4: 実際のDiscreteによる行動値・JSONログ確認 OK')
''', '.'.join(b.parts), str(b / 'args.json')], check=True)
for label, path in AGENTS.items():
    shutil.copytree(path, OUT / label)

manifest = {
    'run': RUN, 'git_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
    'baseline_sha256': EXPECTED, 'conditions': {k: str(v) for k, v in AGENTS.items()},
    'note': 'Independent randomized matches; not paired seeds. Preflight excluded.',
}
# 計測コード・設定・比較相手も記録する。
paths = [Path('validate.py'), *Path('src').glob('*.py'), *Path('common').glob('*.json'),
         Path('kaggle_nb/run_matches.py'), *Path('Agents/BenchMark').glob('*')]
manifest['evaluation_sha256'] = {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in paths if p.is_file()}
(OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2))
(OUT / 'installed_packages.txt').write_text(subprocess.check_output([PY, '-m', 'pip', 'freeze'], text=True))
print('準備完了。保存先:', OUT)
