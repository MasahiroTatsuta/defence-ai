import json, math, os, signal, statistics, subprocess, time
from collections import Counter

# このセルは夜間版セル1〜3の後に実行する。
assert tuple(AGENTS) == ('A_h4', 'B_all_flank', 'C_inner_defend')
assert 'SESSION_STARTED_AT' in globals(), '夜間版セル1から実行してください'
DEADLINE = time.monotonic() + max(0, SESSION_BUDGET_SECONDS - (time.time() - SESSION_STARTED_AT))
SAVE_RESERVE = 120
SCREEN_ROUNDS = (20, 20, 20, 20, 20)  # 1条件・1陣営あたり100戦
CONFIRM_ROUNDS = (20, 20, 10)        # 1条件・1陣営あたり50戦
SCHEDULE = list(AGENTS)
state = dict(status='running', phase='preflight', completed_blocks=[],
             elapsed_seconds_at_cell4=time.time() - SESSION_STARTED_AT,
             session_budget_seconds=SESSION_BUDGET_SECONDS,
             max_main_matches=800, max_preflight_matches=6,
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
manifest.update(screen_rounds=list(SCREEN_ROUNDS), confirm_rounds=list(CONFIRM_ROUNDS),
                jobs=4, session_started=SESSION_STARTED_AT,
                session_budget_seconds=SESSION_BUDGET_SECONDS,
                screening_threshold_se=2.24, confirmation_threshold_se=2.0)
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

def compare(a, b, threshold):
    sa, sb = stats(a), stats(b)
    diff = sb['mean'] - sa['mean']
    se = math.hypot(sa['se'], sb['se'])
    return dict(A=sa, B=sb, difference=diff, difference_se=se,
                threshold_se=threshold,
                interval=[diff - threshold*se, diff + threshold*se],
                improved=se > 0 and diff >= threshold*se,
                worse=se > 0 and diff <= -threshold*se)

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
                '--opponent-module-path', 'Agents/BenchMark', '--num', str(n),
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
                 '--opponent-module-path', 'Agents/BenchMark', '--color', color,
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
    comparisons = {label: compare(rows['A_h4'], rows[label], 2.24) for label in SCHEDULE[1:]}
    report = dict(complete=True, comparisons=comparisons,
                  by_color={label: {color: stats([m for m in r if m['color'] == color])
                                   for color in ('Red', 'Blue')} for label, r in rows.items()})
    save(OUT / 'screening.json', report)
    print('探索結果:', json.dumps(comparisons, ensure_ascii=False), flush=True)
    eligible = [label for label, r in comparisons.items() if r['improved']]
    if not eligible:
        state.update(status='complete', stop_reason='改善候補なし。確定H4を維持')
        return
    candidate = max(eligible, key=lambda label: comparisons[label]['difference'])
    state.update(phase='confirmation', candidate=candidate)
    save(OUT / 'summary.json', state)
    # 全追試が収まる見込みでなければ、候補として保存して次回へ回す。
    check_round_budget([candidate, 'A_h4'], sum(CONFIRM_ROUNDS))
    independent = stage('confirmation', [candidate, 'A_h4'], CONFIRM_ROUNDS)
    result = compare(independent['A_h4'], independent[candidate], 2.0)
    result.update(complete=True, candidate=candidate,
                  note='独立追試のみの判定。探索データと混ぜない。')
    save(OUT / 'confirmation.json', result)
    verdict = '独立追試でも改善。採用候補として回収時に確認' if result['improved'] else '改善を再確認できず。確定H4を維持'
    state.update(status='complete', stop_reason=verdict)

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
