# H-4最小試作：外周2機＋中央2機

状態：実装・ローカルの方策/集計テスト済み。Kaggleでの対戦は未実行。

- A：現行RuleBasedV1（アタッカー3＋ディフェンダー1）
- B：1・4号機が陣営座標(x=-40,y=±90)kmを経由し、敵護衛対象機の推定航跡へ進出。
  2・3号機は既存アタッカーの判断を維持する。番号で経路を割り当てるため、初期位置の左右での選抜ではない。
- 外周組は射程包絡線のみを理由とする後退とクランクを進出へ置換。MWSへの回避、場外対策、射撃しきい値、18km指定は維持。
- 囮として相手を引きつける効果やレーダを避けられることは未確認。これはH-4全体の完全再現ではなく最小試作。
- 各条件Red100＋Blue100＝200戦、合計400戦。別途4戦の疎通確認は本集計から除外。
- 差は新しく測ったB−Aで計算。独立ランダム試合であり同一seedのペア比較ではない。
- 差が2 SE以上の改善なら独立追試へ。2 SE未満なら現行維持。部分エラー、NaN、欠損、件数不足は判定を停止。
- 所要は過去の24秒/戦から約2.7時間＋セットアップ・疎通で約3時間が目安。環境・試合展開で変動。

Kaggle設定：Accelerator=None (CPU)、Internet=On、Dataset=masahirotatsuta/asrc-simulator-dist、
Secret=GITHUB_TOKEN。既存Notebookの古い対戦・掃引セルと一緒に実行しない。
このNotebookの全4セルをSave & Run Allで実行する。通常の対戦比較用であり、オフラインの提出最終検証ではない。
結果は/kaggle/working/h4_<実行日時>_<識別子>/。comparison.jsonとA_current.json・B_h4.json、manifest.jsonを回収する。
疎通4戦のログはpreflight/にある。1試合の進出状況は診断用で、到達率改善の証拠とは扱わない。
今回の対戦はRLを起動しない。RL再開前のDataset更新は別の未完了作業として残る。

2026-09-15修正：H4のDiscrete.nをPython intへ変換。疎通ログのint64 JSON保存エラーを修正し、対戦前のJSON化チェックを追加。

## セル1

```python
import os, subprocess, tempfile
from pathlib import Path

REPO = Path('/kaggle/working/defence-ai')
if not (REPO / '.git').exists():
    from kaggle_secrets import UserSecretsClient
    # トークンはURLやファイルに書かず、子プロセスの環境変数で渡す。
    with tempfile.TemporaryDirectory() as tmp:
        askpass = Path(tmp) / 'askpass.sh'
        askpass.write_text('#!/bin/sh\ncase "$1" in *Username*) echo x-access-token ;; *) printenv GITHUB_TOKEN ;; esac\n')
        askpass.chmod(0o700)
        env = dict(os.environ, GIT_ASKPASS=str(askpass), GIT_TERMINAL_PROMPT='0',
                   GITHUB_TOKEN=UserSecretsClient().get_secret('GITHUB_TOKEN'))
        try:
            subprocess.run(['git', '-c', 'credential.helper=', 'clone', '--quiet',
                            'https://github.com/MasahiroTatsuta/defence-ai.git', str(REPO)],
                           env=env, check=True)
        finally:
            env.pop('GITHUB_TOKEN', None)
os.chdir(REPO)
print('リポジトリ:', REPO, '（基準コードのハッシュはセル3で確認）')
```

## セル2

```python
import json, subprocess

subprocess.run(['bash', 'kaggle_nb/setup.sh', 'validate'], check=True)
PY = '/tmp/venv310/bin/python'
subprocess.run([PY, '-c', """
import sys
from importlib.metadata import version
assert sys.version_info[:2] == (3, 10), sys.version
expected = {'torch': '2.7.0', 'pandas': '2.1.4', 'scikit-learn': '1.6.1',
            'lightgbm': '4.5.0', 'timeout-decorator': '0.5.0',
            'opencv-python-headless': '4.11.0.86'}
for package, target in expected.items():
    actual = version(package)
    assert actual.split('+')[0] == target, (package, actual, target)
import ASRCAISim1
print('Python・利用ライブラリ・シミュレータimport: OK')
"""], check=True)
```

## セル3

```python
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

H4_SOURCE = r'''
"""H-4の最小試作。コピーしたRuleBasedV1内で__init__.pyとして使う。"""
import math

from .baseline_policy import (
    RoleBasedPolicy, getUserAgentClass, getUserAgentModelConfig,
    isUserAgentSingleAsset,
)


class H4Policy(RoleBasedPolicy):
    def __init__(self, args=None):
        super().__init__(args)
        self.flanked = set()
        self.last_time = {}

    def step(self, observation, reward, done, info,
             agentFullName, observation_space, action_space):
        action = super().step(observation, reward, done, info,
                              agentFullName, observation_space, action_space)
        own = observation["own"]
        idx = int(own[8])
        # 2・3号機は元のアタッカーのまま。敵を引きつける効果は実測で確かめる。
        if idx not in (1, 4):
            return action
        now = float(own[10])
        if done or now < self.last_time.get(agentFullName, -1):
            self.flanked.discard(agentFullName)
        self.last_time[agentFullName] = now
        # MWS回避・場外対策は基底方策をそのまま使う。
        if observation["threat"][0] > 0.5 or min(own[5:8]) < self.marginKm:
            return action
        # まず自陣側の外周へ。番号は左右の経路の割当であり、初期位置の左右ではない。
        lane = -90.0 if idx == 1 else 90.0
        if math.hypot(own[0] + 40.0, own[1] - lane) <= 10.0:
            self.flanked.add(agentFullName)
        escorted = observation["escorted"]
        if agentFullName not in self.flanked:
            az = math.degrees(math.atan2(lane - own[1], -40.0 - own[0]))
        elif escorted[0] > 0.5:
            az = float(escorted[1])
        else:
            az = math.degrees(math.atan2(lane - own[1], 100.0 - own[0]))
        # 外側2機は包絡線だけでの後退とクランクを進出へ置換。射撃判断は共通。
        # Discrete.nはnp.int64の場合がある。基底方策と同じくPython intへ揃える。
        action["turn"] = self._nearestTurnIndex(az, int(action_space["turn"].n))
        action["speed"] = self._speedIndex(int(action_space["speed"].n))
        action["alt"] = min(self.cruiseAltIndex, int(action_space["alt"].n) - 1)
        return action


def getUserPolicy(args=None):
    return H4Policy(args)
'''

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
```

## セル4

```python
import math, statistics
from collections import Counter

# 各条件Red100戦＋Blue100戦。2条件で計400戦。下の疎通4戦は集計外。
N = 100
manifest.update(num_per_color=N, jobs=4)
(OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2))

def run(command, logfile):
    with logfile.open('w') as log:
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, bufsize=1) as proc:
            for line in proc.stdout:
                print(line, end='', flush=True)
                log.write(line)
            code = proc.wait()
    if code:
        raise RuntimeError(f'終了コード{code}: {logfile}')

def valid_scores(scores):
    return (isinstance(scores, dict) and all(
        isinstance(scores.get(c), (int, float)) and math.isfinite(scores[c])
        for c in ('Red', 'Blue')))

# 全条件・両陣営で疎通。終了コード0でも結果JSON内のエラーを確認する。
for label, agent in AGENTS.items():
    for color in ('Red', 'Blue'):
        dest = OUT / 'preflight' / label / color
        run([PY, 'validate.py', '--myagent-module-path', str(agent),
             '--opponent-module-path', 'Agents/BenchMark', '--color', color,
             '--num-validation', '1', '--make-log', '1', '--result-dir', str(dest)],
            OUT / f'preflight_{label}_{color}.txt')
        r = json.loads((dest / '0/validation_results.json').read_text())
        details = list(r['details'].values())
        if r.get('status') != 'success' or len(details) != 1:
            raise RuntimeError(f'疎通失敗: {label}/{color}。{dest}を確認してください。')
        d = details[0]
        if (d.get('error') or d.get('red_error_message') or d.get('blue_error_message')
                or not valid_scores(d.get('scores'))):
            raise RuntimeError(f'疎通結果にエラー: {label}/{color}')

def read_complete(path, n):
    r = json.loads(path.read_text())
    rows = r['matches']
    bad = [m for m in rows if m.get('crashed') or m.get('error')
           or m.get('red_error_message') or m.get('blue_error_message')
           or m.get('status') != 'success' or not valid_scores(m.get('scores'))
           or m.get('outcome') not in ('win', 'loss', 'draw')]
    if len(rows) != 2*n or Counter(m.get('color') for m in rows) != {'Red': n, 'Blue': n} or bad:
        raise RuntimeError(f'{path.name}: 件数不足またはエラー{len(bad)}件。採用判定を中止します。')
    return rows

def stats(rows):
    values = [m['scores'][m['color']] for m in rows]
    return {'n': len(values), 'mean': statistics.mean(values),
            'se': statistics.stdev(values) / math.sqrt(len(values)),
            'outcomes': dict(Counter(m['outcome'] for m in rows)),
            'end_reasons': dict(Counter(m.get('endReason') for m in rows))}

results = {}
for label, agent in AGENTS.items():
    result_path = OUT / f'{label}.json'
    run([PY, 'kaggle_nb/run_matches.py', '--myagent-module-path', str(agent),
         '--opponent-module-path', 'Agents/BenchMark', '--num', str(N), '--jobs', '4',
         '--colors', 'Red,Blue', '--make-log', '0',
         '--work-dir', str(OUT / ('batch_' + label)), '--json-out', str(result_path)],
        OUT / f'{label}.txt')
    rows = read_complete(result_path, N)
    results[label] = {c: stats([m for m in rows if m['color'] == c]) for c in ('Red', 'Blue')}
    results[label]['total'] = stats(rows)

a, b = (results[k]['total'] for k in ('A_current', 'B_h4'))
diff = b['mean'] - a['mean']
se_diff = math.hypot(a['se'], b['se'])
if se_diff == 0:
    verdict = '分散ゼロのため通常のSE判定は保留。結果を確認する。'
elif diff >= 2*se_diff:
    verdict = 'H4は改善候補。別の独立200戦ずつで確認してから採用する。'
elif diff <= -2*se_diff:
    verdict = 'このH4試作は悪化。採用しない。'
else:
    verdict = '差を区別できない。現行を維持する。'
report = {'results': results, 'B_minus_A': diff, 'difference_se': se_diff,
          'approx_95pct_interval': [diff - 1.96*se_diff, diff + 1.96*se_diff],
          'verdict': verdict}
(OUT / 'comparison.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
for label, groups in results.items():
    for color, s in groups.items():
        print(f"{label:10} {color:5} n={s['n']} 平均={s['mean']:.4f} ±SE={s['se']:.4f} {s['outcomes']}")
print(f'差 B−A = {diff:+.4f} ± {se_diff:.4f} SE')
print(verdict)
print('結果フォルダ:', OUT)
```
