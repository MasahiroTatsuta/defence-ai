# H4：初期位置に近い側への経路割当

前回400戦はエラー0。経由点省略はH4の0.6038に対し0.5107（差-4.30 SE）で不採用。
次は経由点(x=-40,y=±90)kmを残し、1・4号機の左右割当だけを変更する。

| 条件 | 左右の割当 | 本試験 |
|---|---|---:|
| A_h4 | 確定H4と同一。1号機はy=-90、4号機はy=+90 | Red100＋Blue100 |
| B_near_lane | 各機の初回観測yの符号で近い側へ。試合中は固定 | Red100＋Blue100 |

狙いは反対側へ横切る移動を減らすこと。回収した疎通ログでも番号と初期位置の左右は一致しない。
ただし両機が同じ側を選ぶ場合があり、両側へ分かれる効果を失う可能性がある。
この実験では経路割当方式全体を比較し、距離短縮だけの効果とは解釈しない。
y=0では元の番号割当を使用。警報中も初期側を記録し、中央線を越えても切り替えない。
経由点通過の判定、内側2・3号機、射撃、MWS回避、場外対策、高度・速度は維持する。
主指標は平均スコア差とSE。2 SE以上の改善なら独立追試、それ以外は確定H4を維持する。

Kaggle：CPU、Internet ON、Dataset masahirotatsuta/asrc-simulator-dist、Secret GITHUB_TOKEN。
既存Notebookのセル1・2はそのまま、**セル3・4を両方置換**してSave & Run All。
または添付用h4_near_lane.ipynbを取り込み、全4セルを実行する。GitHubへのpushは不要。
行動値のJSON検査→両条件・両陣営のログ付き疎通4戦→本試験400戦。約3時間が目安。
終了コードだけでなく結果内のエラー・件数・NaNも確認してから比較する。
出力はh4_lane_<日時>_<識別子>/。comparison.json、diagnostics.json、manifest.json、各条件JSONを回収する。
ローカル検証は方策とセル処理の検証であり、新しいKaggle対戦はまだ実行していない。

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
import os, json, shutil, hashlib, subprocess, uuid
from pathlib import Path
from datetime import datetime, timezone
REPO = Path('/kaggle/working/defence-ai')
PY = '/tmp/venv310/bin/python'
os.chdir(REPO)
os.environ.update(OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
subprocess.run([PY, 'tests/test_rulebased_v1_policy.py'], check=True)
RUN = 'h4_lane_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:6]
OUT = Path('/kaggle/working') / RUN
WORK = Path('_sweep') / RUN
OUT.mkdir()
WORK.mkdir(parents=True)
BASE = Path('Agents/RuleBasedV1')
EXPECTED_BASE = {
    "__init__.py": "9adcb498fe24f3914be65472f6b623d721f48fed3ffa1a3bdf6a05fe695ab2e7",
    "agent.py": "58b3a56f7911b424f5842cca0b9c5eccf46040676076ab1758f23bc76b20d7c5",
    "args.json": "655ed9735435207368629957050e2405bd39581862da24a30a42bafbf84e8ea4",
    "config.json": "7ae285da505f6dc5ffb1b06b0d06043d76a45a74d472fa575b46743c3136edc3"
}
EXPECTED_EVALUATION = {
    "validate.py": "9983374a3b646c5e97e2c4a3a9e65f7085589307eb32688c4d8d25414bd9db62",
    "src/validator.py": "b5a5ac534d3402a14593040a00854d6bbecdc68738f81186c17604b194758e1e",
    "src/utils.py": "132ed8618b60b6e0a166eab3d90cdc3fa5108f515c5ce61d02d6f435fa69416c",
    "src/fight.py": "092c6e3df38ed42b4fc2eb0e490db6c8e8c961c3ac0a3f440f0631c17b482b34",
    "common/R8_contest_youth_mission_config.json": "8bb64bf0cc1a4faa2194ba80d9c33942a9fe54cdd7c288808f4c916e684459f0",
    "common/R8_contest_open_mission_config.json": "e0ea4fe466ecf046b0fb5f277448492b91695bbea4afcf45d47c8dc96cc8087a",
    "common/R8_contest_youth_asset_placeholder.json": "ba3c0ce69e1c891e235ae3125c481012a051fd41745f1d32a788bda2f2357cce",
    "common/R8_contest_open_asset_placeholder.json": "34fbd2fd2e7684fbc504312a30dc9d5e559c2796efd85c2c4e2123ea6077e6c9",
    "kaggle_nb/run_matches.py": "48bbdecc35540bd38902fd92802c64466e3f3af97f58a09885908d3a6ac381a9",
    "Agents/BenchMark/args.json": "e0968d07d33b0e7384fba7eacf021c4fac42ff30b6ac55e83b85230415532b11",
    "Agents/BenchMark/config.json": "e06e107df3297f7e68b3a0a96339c4ffe2bf0a662e52dd10c9d4237c8d88d52c",
    "Agents/BenchMark/__init__.py": "e04d9261ab137c01c171dc090c871b1ccbdb102475be658e3c943b1930b6fe31"
}
EXPECTED_H4 = {
    "args.json": "22ca17d2d2f9f44e52f96ca9f40a32d1d60b647eadb504a1a2a54eddea7ced07",
    "baseline_policy.py": "9adcb498fe24f3914be65472f6b623d721f48fed3ffa1a3bdf6a05fe695ab2e7",
    "config.json": "7ae285da505f6dc5ffb1b06b0d06043d76a45a74d472fa575b46743c3136edc3",
    "__init__.py": "042a57daab944b3859a05ee86f79b38d51e4dd7bb1a20a8e51e529953c9b30b7",
    "agent.py": "58b3a56f7911b424f5842cca0b9c5eccf46040676076ab1758f23bc76b20d7c5"
}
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
LANE_SOURCE = r'''
"""H-4の最小試作。コピーしたRuleBasedV1内で__init__.pyとして使う。"""
import math

from .baseline_policy import (
    RoleBasedPolicy, getUserAgentClass, getUserAgentModelConfig,
    isUserAgentSingleAsset,
)


class H4Policy(RoleBasedPolicy):
    def __init__(self, args=None):
        super().__init__(args)
        self.nearInitialLane = bool((args or {}).get("nearInitialLane", False))
        self.initial_lanes = {}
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
            self.initial_lanes.pop(agentFullName, None)
        self.last_time[agentFullName] = now
        # 初回観測で側を確定し、警報や中央線横断でも変更しない。
        default_lane = -90.0 if idx == 1 else 90.0
        if agentFullName not in self.initial_lanes:
            y = float(own[1])
            self.initial_lanes[agentFullName] = -90.0 if y < 0 else (90.0 if y > 0 else default_lane)
        # MWS回避・場外対策は基底方策をそのまま使う。
        if observation["threat"][0] > 0.5 or min(own[5:8]) < self.marginKm:
            return action
        # 経由点は維持。ONなら初期位置側、OFFなら確定H4と同じ番号割当。
        lane = self.initial_lanes[agentFullName] if self.nearInitialLane else default_lane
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

for name, digest in EXPECTED_BASE.items():
    if hashlib.sha256((BASE / name).read_bytes()).hexdigest() != digest:
        raise RuntimeError(f'旧基準のコードが異なります: {name}')
for name, digest in EXPECTED_EVALUATION.items():
    if hashlib.sha256(Path(name).read_bytes()).hexdigest() != digest:
        raise RuntimeError(f'評価環境のコードが異なります: {name}')
AGENTS = {label: WORK / label for label in ('A_h4', 'B_near_lane')}
for label, dst in AGENTS.items():
    shutil.copytree(BASE, dst, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    (dst / '__init__.py').rename(dst / 'baseline_policy.py')
    params = json.loads((dst / 'args.json').read_text())
    params['numAttackers'] = 4
    if label == 'B_near_lane':
        params['nearInitialLane'] = True
    (dst / 'args.json').write_text(json.dumps(params, indent=2))
    (dst / '__init__.py').write_text(H4_SOURCE if label == 'A_h4' else LANE_SOURCE)
    shutil.copytree(dst, OUT / label)
for name, digest in EXPECTED_H4.items():
    if hashlib.sha256((AGENTS['A_h4'] / name).read_bytes()).hexdigest() != digest:
        raise RuntimeError(f'対照H4が完走版と異なります: {name}')

# 両方策を実物の行動空間で検査。被弾警報・境界・通常進出でJSON化を確認する。
for label, path in AGENTS.items():
    subprocess.run([PY, '-c', '''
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
''', str(path)], check=True)

manifest = dict(run=RUN, phase='near_initial_lane', reference_run='h4_confirm_20260915T051504Z_c189c9',
    git_head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
    baseline_sha256=EXPECTED_BASE, evaluation_sha256=EXPECTED_EVALUATION,
    conditions={k:str(v) for k,v in AGENTS.items()},
    condition_sha256={label:{p.name:hashlib.sha256(p.read_bytes()).hexdigest()
        for p in path.iterdir() if p.is_file()} for label,path in AGENTS.items()},
    note='Independent random matches, not paired seeds; preflight excluded.')
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
(OUT/'installed_packages.txt').write_text(subprocess.check_output([PY,'-m','pip','freeze'],text=True))
print('準備完了:',OUT)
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

a, b = (results[k]['total'] for k in ('A_h4', 'B_near_lane'))
diff = b['mean'] - a['mean']
se_diff = math.hypot(a['se'], b['se'])
if se_diff == 0:
    verdict = '分散ゼロのため通常のSE判定は保留。結果を確認する。'
elif diff >= 2*se_diff:
    verdict = '初期位置側への割当は改善候補。独立追試で確認してから採用する。'
elif diff <= -2*se_diff:
    verdict = '初期位置側への割当は悪化。確定H4を維持する。'
else:
    verdict = '差を区別できない。確定H4を維持する。'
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
```
