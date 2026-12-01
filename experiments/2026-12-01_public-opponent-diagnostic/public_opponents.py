"""公開パッチ原票の再集計（新しい対戦0、判定に使わない）：相手の行動間隔（1秒／3秒）で試合を分ける。
公開明細の step_count は「両Agentの行動の刻み」で数えられ、1秒ごとに行動する相手（例：配布BenchMark）との試合では 1 step＝1秒、
3秒ごとの相手（R0系の学習Agent）との試合では 1 step＝3秒になる（手元の実ZIP7：BenchMark戦は step＝秒、H4/C0/自己対戦は step＝秒/3）。
試合ごとの刻みは次で決める：TIMEUPは step 1800→1秒・600→3秒。全滅判定で step>600 は1秒（3秒なら1800秒を越える）。
300≤step≤600 は、勝者の得点 0.6＋0.3×命中率＋時間点（900秒未満0.1、以後1800秒で0へ直線）から逆算した命中率が
「整数/整数（分母60以下）」になる刻みを採る（両方なら1秒）。step<300 は3秒（1秒なら300秒未満で護衛が落ちたことになるが、手元1,975試合の最短は396秒）。
出力 public_opponents.json。"""
import glob, json, os, re, statistics
from collections import Counter, defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
ORDER = ['r0', 's1a', 'p1', 'w1', 'd2', 'w2', 'q1', 'l2', 'e1']


def group_of(name):
    if 'rcap' in name: return 'rcap'
    if name.startswith('learnerr0_e30') or name.startswith('learnerr0_v120'): return 'r0'
    m = re.match(r'(?:learnerr0_)?([a-z0-9]+?)(?:_v120|_e30|_\d|\.txt)', name)
    return m.group(1) if m else name


def load_rows():
    rows = {}
    for p in sorted(glob.glob(str(ROOT / 'experiments/*public*/recovered/*.txt'))):
        for r in json.load(open(p))[1:]:
            rows.setdefault(json.dumps(r, sort_keys=True), (group_of(os.path.basename(p)), os.path.relpath(p, ROOT), r))
    return rows


def rational_hit_rate(score, bonus):
    hr = (score - 0.6 - bonus) / 0.3
    return -1e-9 <= hr <= 1 + 1e-9 and any(abs(hr * n - round(hr * n)) < 1e-7 for n in range(1, 61))


def bonus(t):
    return 0.1 * (1 if t < 900 else max(0, 2 - t / 900))


def seconds_per_step(d):
    st, er = d['step_count'], d['endReason']
    if er == 'TIMEUP': return {600: 3, 1800: 1}.get(st)
    if er != 'ELIMINATION': return None
    if st > 600: return 1
    if st < 300: return 3
    s = max(d['scores'].values())
    ok1, ok3 = rational_hit_rate(s, bonus(st)), rational_hit_rate(s, bonus(3 * st))
    return 3 if ok3 and not ok1 else 1


def wld(c):
    n = c['Win'] + c['Lose'] + c['Draw']
    return dict(win=c['Win'], lose=c['Lose'], draw=c['Draw'], n=n, win_rate=c['Win'] / n if n else None)


def main():
    rows = load_rows()
    by = defaultdict(Counter); times = defaultdict(list); same = defaultdict(Counter); unknown = 0
    for g, p, r in rows.values():
        d = r['detail']; u = seconds_per_step(d)
        if u is None: unknown += 1; continue
        if g in ORDER:
            by[(g, u)][r['result']] += 1
            if g != 'r0':
                by[('rule_based_total', u)][r['result']] += 1
                if u == 1 and d['endReason'] == 'ELIMINATION' and r['result'] in ('Win', 'Lose'):
                    times[r['result']].append(d['step_count'])
        if 'public-compare-e1' in p and g in ('e1', 'q1'):
            same[(g, u)][r['result']] += 1
    q = lambda x: [round(v) for v in statistics.quantiles(x, n=4)]
    out = dict(unique_rows=len(rows), unknown_unit=unknown,
               per_submission={f'{g}|{"1s" if u == 1 else "3s"}': wld(c) for (g, u), c in sorted(by.items(), key=lambda k: (str(k[0][0]), k[0][1]))},
               one_second_opponents_rule_based=dict(
                   loss_time_quartiles=q(times['Lose']), win_time_quartiles=q(times['Win']),
                   loss_before_600=sum(t < 600 for t in times['Lose']), loss_n=len(times['Lose']),
                   win_before_600=sum(t < 600 for t in times['Win']), win_n=len(times['Win'])),
               same_period_e1_q1={f'{g}|{"1s" if u == 1 else "3s"}': wld(c) for (g, u), c in sorted(same.items())})
    (Path(__file__).with_name('public_opponents.json')).write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    for k, v in out['per_submission'].items(): print(k, v['win'], v['lose'], v['draw'], round(v['win_rate'], 3))
    print(out['one_second_opponents_rule_based']); print(out['same_period_e1_q1'])


if __name__ == '__main__':
    main()
