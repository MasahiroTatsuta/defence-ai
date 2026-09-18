# H4の相手変更・陣営対称性の確認（CPU）

H4はBenchMark相手で改善を再現したが、相手変更に対する強さは未測定。
CPUで必要な検証が全て済んだとは扱わない。GPU本学習の前に、この確認を優先する。
H4の方策・設定は全条件で確定版の同一bytesを使い、相手だけを変更する。

| 条件 | 自分 | 相手 | 戦数 |
|---|---|---|---:|
| A_benchmark | H4 | BenchMark | Red100＋Blue100 |
| B_legacy | H4 | 旧RuleBasedV1 | Red100＋Blue100 |
| C_mirror | H4 | 同じH4 | Red100＋Blue100 |

BenchMark戦は同時期の基準測定、旧版戦は別のルールベースへの適応、同型戦は陣営・実装の偏りの診断。
相手が違うので3条件の平均差を「方策の改善量」と解釈しない。新方策の採用判定は行わない。
H4同士は総合平均0.5付近を期待するが、有限標本ではずれる。3 SE以上のずれを診断フラグにする。
自分がRed/Blueの時の平均も出し、Red−Blue差が3 SE以上なら追加調査のフラグにする。
統計フラグは実装不具合や強さの証明ではない。ゲーム自体の非対称性・標本誤差も調べる。

両陣営のログ付き疎通6戦→40戦単位で3条件交互に5巡、計600戦。
直近夜間実験は600戦で5時間45分だったが、対戦相手により所要時間は変わる。
カーネル起動から8時間の期限、次巡の予測時間、随時保存の仕組みを維持。
予定600戦に届かなければ完了ブロックだけを保存し、総括判定を保留する。

CPU / Internet ON / 既存DatasetとGITHUB_TOKEN。**4セル全部を差し替え、新しいSave & Run All**。
出力はh4_cross_<日時>_<識別子>/。cross_opponents.json・summary.json・chunks/を回収する。
基準方策と相手方策をNotebookへ同梱するのでGitHubへのpushは不要。

その後に残るCPU作業：学習済みモデルの評価、敗因分析、オフライン・時間/メモリ制約・提出zipの確認。
GPUの短い疎通は別Notebookとして準備するが、今回の600戦と混ぜない。

## セル1

```python
# Save & Run Allで新しいセッションを開始してください。
import os, time
import psutil
# セル4開始時ではなくNotebookカーネルの起動時刻から予算を数える。
SESSION_STARTED_AT = psutil.Process(os.getpid()).create_time()
SESSION_BUDGET_SECONDS = 8 * 3600
print('対戦はカーネル起動から8時間まで。9時間上限に1時間の余裕を確保。')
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
assert 'SESSION_STARTED_AT' in globals(), '夜間版セル1からSave & Run Allしてください'
import os, json, shutil, hashlib, subprocess, uuid
from pathlib import Path
from datetime import datetime, timezone
REPO = Path('/kaggle/working/defence-ai')
PY = '/tmp/venv310/bin/python'
os.chdir(REPO)
os.environ.update(OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
subprocess.run([PY, 'tests/test_rulebased_v1_policy.py'], check=True)
RUN = 'h4_cross_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:6]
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

for name, digest in EXPECTED_BASE.items():
    if hashlib.sha256((BASE / name).read_bytes()).hexdigest() != digest:
        raise RuntimeError(f'旧基準のコードが異なります: {name}')
for name, digest in EXPECTED_EVALUATION.items():
    if hashlib.sha256(Path(name).read_bytes()).hexdigest() != digest:
        raise RuntimeError(f'評価環境のコードが異なります: {name}')
AGENTS = {label: WORK / label for label in ('A_benchmark', 'B_legacy', 'C_mirror')}
for label, dst in AGENTS.items():
    shutil.copytree(BASE, dst, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    (dst / '__init__.py').rename(dst / 'baseline_policy.py')
    params = json.loads((dst / 'args.json').read_text())
    params['numAttackers'] = 4
    (dst / 'args.json').write_text(json.dumps(params, indent=2))
    (dst / '__init__.py').write_text(H4_SOURCE)
    shutil.copytree(dst, OUT / label)
for name, digest in EXPECTED_H4.items():
    if hashlib.sha256((AGENTS['A_benchmark'] / name).read_bytes()).hexdigest() != digest:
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

manifest = dict(run=RUN, phase='cross_opponents', reference_run='h4_confirm_20260915T051504Z_c189c9',
    git_head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
    baseline_sha256=EXPECTED_BASE, evaluation_sha256=EXPECTED_EVALUATION,
    conditions={k:str(v) for k,v in AGENTS.items()},
    condition_sha256={label:{p.name:hashlib.sha256(p.read_bytes()).hexdigest()
        for p in path.iterdir() if p.is_file()} for label,path in AGENTS.items()},
    note='Independent random matches, not paired seeds; preflight excluded.')
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
(OUT/'installed_packages.txt').write_text(subprocess.check_output([PY,'-m','pip','freeze'],text=True))
print('準備完了:',OUT)

# 3条件とも同一H4を使う。旧版は未変更のBASE、同型戦は凍結コピー。
for path in AGENTS.values():
    for name,digest in EXPECTED_H4.items():
        assert hashlib.sha256((path/name).read_bytes()).hexdigest()==digest
OPPONENTS = {'A_benchmark':'Agents/BenchMark', 'B_legacy':str(BASE),
             'C_mirror':str(AGENTS['A_benchmark'])}
manifest['opponents'] = OPPONENTS
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
```

## セル4

```python
import json, math, os, signal, statistics, subprocess, time
from collections import Counter

# このセルは夜間版セル1〜3の後に実行する。
assert tuple(AGENTS) == ('A_benchmark', 'B_legacy', 'C_mirror')
assert 'SESSION_STARTED_AT' in globals(), '夜間版セル1から実行してください'
DEADLINE = time.monotonic() + max(0, SESSION_BUDGET_SECONDS - (time.time() - SESSION_STARTED_AT))
SAVE_RESERVE = 120
SCREEN_ROUNDS = (20, 20, 20, 20, 20)  # 1条件・1陣営あたり100戦
SCHEDULE = list(AGENTS)
state = dict(status='running', phase='preflight', completed_blocks=[],
             elapsed_seconds_at_cell4=time.time() - SESSION_STARTED_AT,
             session_budget_seconds=SESSION_BUDGET_SECONDS,
             max_main_matches=600, max_preflight_matches=6,
             stop_reason=None)
seconds_per_match = [35.0]  # 直近実測は約29秒/戦（4並列の壁時計時間）

def save(path, data):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False))
    tmp.replace(path)

# 再実行で同じ試合を上書き・重複集計しない。
with (OUT / 'overnight_started.json').open('x') as f:
    json.dump(dict(started=time.time(), session_started=SESSION_STARTED_AT), f)
(OUT / 'chunks').mkdir()
manifest.update(screen_rounds=list(SCREEN_ROUNDS),
                jobs=4, session_started=SESSION_STARTED_AT,
                session_budget_seconds=SESSION_BUDGET_SECONDS,
                diagnostic_threshold_se=3.0)
save(OUT / 'manifest.json', manifest)

class BudgetStop(Exception):
    pass

def remaining():
    return DEADLINE - time.monotonic()

def stop_group(proc):
    # run_matchesとそのvalidate子プロセスを同じグループごと終了する。
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    # 親だけ終了していても孫が残る場合に備え、グループへKILLを送る。
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait(timeout=5)

def run(command, logfile, max_seconds):
    if remaining() <= SAVE_RESERVE:
        raise BudgetStop('セッション時間予算に到達')
    begin = time.monotonic()
    timeout_at = min(DEADLINE - SAVE_RESERVE, begin + max_seconds)
    heartbeat = begin
    print('開始:', logfile.name, '残り約', round(remaining() / 60), '分', flush=True)
    # PIPEの行待ちを避け、出力が止まった子も時間制限で終了できるようにする。
    with logfile.open('w') as log:
        proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                start_new_session=True)
        try:
            while proc.poll() is None:
                now = time.monotonic()
                if now >= timeout_at:
                    stop_group(proc)
                    if now >= DEADLINE - SAVE_RESERVE:
                        raise BudgetStop('時間予算で実行中ブロックを停止。途中JSONは保存済み分を保持')
                    raise RuntimeError(f'処理時間超過: {logfile.name}。採用判定を停止')
                if now - heartbeat >= 60:
                    print(logfile.name, '実行中 / 残り約', round(remaining() / 60), '分', flush=True)
                    heartbeat = now
                time.sleep(min(2, max(0.01, timeout_at - now)))
            if proc.returncode:
                raise RuntimeError(f'終了コード{proc.returncode}: {logfile}')
        finally:
            if proc.poll() is None:
                stop_group(proc)
    return time.monotonic() - begin

def valid_scores(scores):
    return isinstance(scores, dict) and all(
        type(scores.get(c)) in (int, float) and math.isfinite(scores[c])
        for c in ('Red', 'Blue'))

def read_complete(path, n):
    rows = json.loads(path.read_text())['matches']
    bad = [m for m in rows if m.get('crashed') or m.get('error')
           or m.get('red_error_message') or m.get('blue_error_message')
           or m.get('status') != 'success' or not valid_scores(m.get('scores'))
           or m.get('outcome') not in ('win', 'loss', 'draw')]
    if len(rows) != 2*n or Counter(m.get('color') for m in rows) != {'Red': n, 'Blue': n} or bad:
        raise RuntimeError(f'{path.name}: 件数/陣営不一致または異常{len(bad)}件')
    return rows

def stats(rows):
    scores = [m['scores'][m['color']] for m in rows]
    return dict(n=len(rows), mean=statistics.mean(scores),
                se=statistics.stdev(scores) / math.sqrt(len(scores)),
                outcomes=dict(Counter(m['outcome'] for m in rows)))

def check_round_budget(labels, n):
    # 判定値を見ず、速度だけで次の一巡を始めるか決める。
    forecast = max(seconds_per_match) * (2*n) * len(labels) * 1.35
    if remaining() < forecast + SAVE_RESERVE:
        raise BudgetStop(f'次の一巡の見積{forecast/60:.0f}分が残り予算に収まらない')

def stage(phase, labels, rounds):
    rows = {label: [] for label in labels}
    for i, n in enumerate(rounds):
        check_round_budget(labels, n)
        # 一条件を全部先に回さず、巡ごとに順番を変えて交互に実行。
        order = labels[i % len(labels):] + labels[:i % len(labels)]
        for label in order:
            stem = f'{phase}_{i+1:02d}_{label}'
            path = OUT / 'chunks' / f'{stem}.json'
            duration = run([PY, '-u', 'kaggle_nb/run_matches.py',
                '--myagent-module-path', str(AGENTS[label]),
                '--opponent-module-path', OPPONENTS[label], '--num', str(n),
                '--jobs', '4', '--colors', 'Red,Blue', '--make-log', '0',
                '--work-dir', str(OUT / ('work_' + stem)), '--json-out', str(path)],
                OUT / 'chunks' / f'{stem}.txt', max_seconds=45*60)
            block = read_complete(path, n)
            rows[label].extend(block)
            seconds_per_match.append(duration / (2*n))
            state['completed_blocks'].append(dict(phase=phase, label=label, round=i+1,
                n=len(block), seconds=duration, path=str(path.relative_to(OUT))))
            save(OUT / f'{phase}_progress.json', dict(complete=False, matches=rows))
            save(OUT / 'summary.json', state)
            print('保存:', stem, len(block), '戦', flush=True)
    # 予定戦数を全て終えた段階でのみ比較。途中の成績では打ち切らない。
    assert all(len(r) == 2*sum(rounds) for r in rows.values())
    save(OUT / f'{phase}_progress.json', dict(complete=True, matches=rows))
    return rows

def main():
    # ログ保存の不具合を隠さないよう、全条件でmake-log=1を維持。
    for label, agent in AGENTS.items():
        for color in ('Red', 'Blue'):
            dest = OUT / 'preflight' / label / color
            run([PY, '-u', 'validate.py', '--myagent-module-path', str(agent),
                 '--opponent-module-path', OPPONENTS[label], '--color', color,
                 '--num-validation', '1', '--make-log', '1', '--result-dir', str(dest)],
                OUT / f'preflight_{label}_{color}.txt', max_seconds=10*60)
            r = json.loads((dest / '0/validation_results.json').read_text())
            details = list(r['details'].values())
            if r.get('status') != 'success' or len(details) != 1:
                raise RuntimeError(f'疎通失敗: {label}/{color}')
            d = details[0]
            if (any(d.get(k) for k in ('error', 'red_error_message', 'blue_error_message'))
                    or not valid_scores(d.get('scores'))):
                raise RuntimeError(f'疎通結果の異常: {label}/{color}')
    state['phase'] = 'screening'
    rows = stage('screening', SCHEDULE, SCREEN_ROUNDS)
    report = dict(complete=True, adoption_decision=False, results={})
    for label, matches in rows.items():
        total = stats(matches)
        colors = {c:stats([m for m in matches if m['color']==c]) for c in ('Red','Blue')}
        diff = colors['Red']['mean']-colors['Blue']['mean']
        se = math.hypot(colors['Red']['se'],colors['Blue']['se'])
        result = dict(opponent=OPPONENTS[label], total=total, by_color=colors,
                      red_minus_blue=diff, color_difference_se=se,
                      color_diagnostic_flag=abs(diff)>3*se)
        if label=='C_mirror':
            result['mirror_mean_minus_half']=total['mean']-0.5
            result['mirror_diagnostic_flag']=abs(total['mean']-0.5)>3*total['se']
        report['results'][label]=result
    save(OUT/'cross_opponents.json',report)
    print('相手別の確認結果:',json.dumps(report,ensure_ascii=False),flush=True)
    state.update(status='complete',stop_reason='相手別の600戦を完了。方策変更の採用判定は行わない')

save(OUT / 'summary.json', state)
try:
    main()
except BudgetStop as exc:
    state.update(status='budget_stopped', stop_reason=str(exc))
    print('時間予算で終了。未完了段階の採用判定は保留:', exc, flush=True)
except Exception as exc:
    state.update(status='error', stop_reason=f'{type(exc).__name__}: {exc}')
    raise
finally:
    state['elapsed_seconds_total'] = time.time() - SESSION_STARTED_AT
    state['complete_main_matches'] = sum(b['n'] for b in state['completed_blocks'])
    save(OUT / 'summary.json', state)
    print('終了:', state['status'], state['stop_reason'], flush=True)
    print('保存先:', OUT, flush=True)
```
