# H4確認実験：方策固定で独立追試

初回は現行0.4645、H4 0.5996、差+0.1351（6.5 SE）。各200戦・エラー0。
次は方策・パラメータを一切変えず、別のランダム試合で各200戦を確認する。
今回はB(H4)→A(現行)の順序。疎通は両条件・両陣営の計4戦を行い、本集計から除外する。

設定：CPU、Internet ON、Dataset masahirotatsuta/asrc-simulator-dist、Secret GITHUB_TOKEN。
全4セルをSave & Run Allで実行。旧実験の実行セルと混ぜない。
既存Notebookならセル1・2は同じ。セル3・4を両方置き換える。
Kaggleで400戦を完走した方策をそのまま埋め込み、コードのhash一致と行動のJSON保存を確認する。
ローカルではASRCAISim1による対戦は実行できないため、次回のKaggle疎通確認も残している。

追試単独でB−Aが2 SE以上の改善なら採用候補。初回の良い数字で追試の不一致を隠さない。
comparison.jsonは今回400戦、combined.jsonは初回を含む累計800戦。
実行名はh4_confirm_<日時>_<識別子>。結果フォルダを回収する。目安約3時間。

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

RUN = 'h4_confirm_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:6]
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
AGENTS = {label: WORK / label for label in ('B_h4', 'A_current')}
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
# 完走した初回と同一の方策・設定・計測コードであることを確認。
EXPECTED_CANDIDATE = {'args.json': '22ca17d2d2f9f44e52f96ca9f40a32d1d60b647eadb504a1a2a54eddea7ced07', 'baseline_policy.py': '9adcb498fe24f3914be65472f6b623d721f48fed3ffa1a3bdf6a05fe695ab2e7', 'config.json': '7ae285da505f6dc5ffb1b06b0d06043d76a45a74d472fa575b46743c3136edc3', '__init__.py': '042a57daab944b3859a05ee86f79b38d51e4dd7bb1a20a8e51e529953c9b30b7', 'agent.py': '58b3a56f7911b424f5842cca0b9c5eccf46040676076ab1758f23bc76b20d7c5'}
for name, digest in EXPECTED_CANDIDATE.items():
    if hashlib.sha256((b / name).read_bytes()).hexdigest() != digest:
        raise RuntimeError(f'H4のコードが初回と違います: {name}')
EXPECTED_EVALUATION = {'validate.py': '9983374a3b646c5e97e2c4a3a9e65f7085589307eb32688c4d8d25414bd9db62', 'src/fight.py': '092c6e3df38ed42b4fc2eb0e490db6c8e8c961c3ac0a3f440f0631c17b482b34', 'src/utils.py': '132ed8618b60b6e0a166eab3d90cdc3fa5108f515c5ce61d02d6f435fa69416c', 'src/validator.py': 'b5a5ac534d3402a14593040a00854d6bbecdc68738f81186c17604b194758e1e', 'common/R8_contest_youth_asset_placeholder.json': 'ba3c0ce69e1c891e235ae3125c481012a051fd41745f1d32a788bda2f2357cce', 'common/R8_contest_youth_mission_config.json': '8bb64bf0cc1a4faa2194ba80d9c33942a9fe54cdd7c288808f4c916e684459f0', 'common/R8_contest_open_mission_config.json': 'e0ea4fe466ecf046b0fb5f277448492b91695bbea4afcf45d47c8dc96cc8087a', 'common/R8_contest_open_asset_placeholder.json': '34fbd2fd2e7684fbc504312a30dc9d5e559c2796efd85c2c4e2123ea6077e6c9', 'kaggle_nb/run_matches.py': '48bbdecc35540bd38902fd92802c64466e3f3af97f58a09885908d3a6ac381a9', 'Agents/BenchMark/args.json': 'e0968d07d33b0e7384fba7eacf021c4fac42ff30b6ac55e83b85230415532b11', 'Agents/BenchMark/__init__.py': 'e04d9261ab137c01c171dc090c871b1ccbdb102475be658e3c943b1930b6fe31', 'Agents/BenchMark/config.json': 'e06e107df3297f7e68b3a0a96339c4ffe2bf0a662e52dd10c9d4237c8d88d52c'}
if manifest['evaluation_sha256'] != EXPECTED_EVALUATION:
    raise RuntimeError('計測コード／BenchMark／ミッションが初回から変わっています。確認してから実行してください。')
manifest.update(phase='confirmation', previous_run='h4_20260914T184301Z_60bdcb', execution_order=list(AGENTS), candidate_sha256=EXPECTED_CANDIDATE)
(OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2))
PRIOR = {'results': {'A_current': {'Red': {'n': 100, 'mean': 0.4713313924727103, 'se': 0.01990359591587438, 'outcomes': {'win': 31, 'loss': 42, 'draw': 27}, 'end_reasons': {'ELIMINATION': 69, 'PENALTY': 4, 'TIMEUP': 27}}, 'Blue': {'n': 100, 'mean': 0.4577050763931108, 'se': 0.02102070840674026, 'outcomes': {'loss': 47, 'win': 33, 'draw': 20}, 'end_reasons': {'ELIMINATION': 79, 'TIMEUP': 20, 'PENALTY': 1}}, 'total': {'n': 200, 'mean': 0.4645182344329105, 'se': 0.014445978571629556, 'outcomes': {'win': 64, 'loss': 89, 'draw': 47}, 'end_reasons': {'ELIMINATION': 148, 'PENALTY': 5, 'TIMEUP': 47}}}, 'B_h4': {'Red': {'n': 100, 'mean': 0.5967062868706502, 'se': 0.02110933510116583, 'outcomes': {'win': 71, 'loss': 24, 'draw': 5}, 'end_reasons': {'ELIMINATION': 92, 'TIMEUP': 5, 'PENALTY': 3}}, 'Blue': {'n': 100, 'mean': 0.6024407513870419, 'se': 0.02116754344958446, 'outcomes': {'win': 73, 'loss': 24, 'draw': 3}, 'end_reasons': {'ELIMINATION': 95, 'TIMEUP': 3, 'PENALTY': 2}}, 'total': {'n': 200, 'mean': 0.599573519128846, 'se': 0.014910930320904446, 'outcomes': {'win': 144, 'loss': 48, 'draw': 8}, 'end_reasons': {'ELIMINATION': 187, 'TIMEUP': 8, 'PENALTY': 5}}}}, 'B_minus_A': 0.13505528469593553, 'difference_se': 0.020761072706554636, 'approx_95pct_interval': [0.09436358219108845, 0.1757469872007826], 'verdict': 'H4は改善候補。別の独立200戦ずつで確認してから採用する。'}
(OUT / 'prior_comparison.json').write_text(json.dumps(PRIOR, ensure_ascii=False, indent=2))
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
    verdict = '独立追試でもH4が2 SE以上改善。採用候補として保存する。'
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
# 初回と追試を混同しないよう、追試単独と累計を別ファイルへ保存する。
def pooled(parts):
    n = sum(p['n'] for p in parts)
    mean = sum(p['n'] * p['mean'] for p in parts) / n
    m2 = sum((p['n'] - 1) * p['n'] * p['se']**2
             + p['n'] * (p['mean'] - mean)**2 for p in parts)
    outcomes = Counter()
    for p in parts:
        outcomes.update(p['outcomes'])
    return dict(n=n, mean=mean, se=math.sqrt(m2 / (n-1) / n), outcomes=dict(outcomes))

combined = {label: pooled([PRIOR['results'][label]['total'], results[label]['total']])
            for label in ('A_current', 'B_h4')}
combined_diff = combined['B_h4']['mean'] - combined['A_current']['mean']
combined_se = math.hypot(combined['B_h4']['se'], combined['A_current']['se'])
(OUT / 'combined.json').write_text(json.dumps({
    'prior_run': manifest['previous_run'], 'confirmation_run': RUN,
    'results': combined, 'B_minus_A': combined_diff, 'difference_se': combined_se,
    'confirmation_verdict': verdict,
}, ensure_ascii=False, indent=2))
print('初回＋追試（各400戦）の平均:', {k: round(v['mean'], 4) for k,v in combined.items()})
print('採用判断には、上の追試単独の判定を使ってください。')
```
