"""公開の掲載明細（重複を除く）で、1秒ごとの相手との試合に、こちらの戦闘機がどれだけ残ったかを提出ごとに数える（新しい対戦0、診断のみ）。
刻み（1秒／3秒）と提出の分け方は 12/01 の診断の関数（public_opponents.py）をそのまま使う。
numAlives は護衛対象機を含む数（最大5）：負けたチームは護衛が落ちているので戦闘機＝numAlives、勝ったチームは numAlives−1、
TIMEUP（護衛が両方残る）は両方 numAlives−1。出力 public_alive.json。"""
import json, statistics as st, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / '2026-12-01_public-opponent-diagnostic'))
import public_opponents as po  # noqa: E402

ORDER = ['r0', 's1a', 'p1', 'w1', 'd2', 'w2', 'q1', 'l2', 'e1', 's3', 'g2h']


def fighters(r):
    d = r['detail']; own = r['own']; opp = 'Red' if own == 'Blue' else 'Blue'
    a_own, a_opp = d['numAlives'][own], d['numAlives'][opp]
    if d['endReason'] == 'TIMEUP': return a_own - 1, a_opp - 1
    if r['result'] == 'Lose': return a_own, a_opp - 1
    if r['result'] == 'Win': return a_own - 1, a_opp
    return None


def mean_se(x):
    if not x: return None
    m = st.mean(x); se = st.stdev(x) / len(x) ** .5 if len(x) > 1 else None
    return dict(n=len(x), mean=round(m, 3), se=None if se is None else round(se, 3))


def main():
    rows = po.load_rows()
    by = defaultdict(lambda: defaultdict(list))
    for g, p, r in rows.values():
        d = r['detail']; u = po.seconds_per_step(d)
        if u != 1 or g not in ORDER: continue
        f = fighters(r)
        if f is None: continue
        res = r['result']
        by[g][f'{res}_own'].append(f[0]); by[g][f'{res}_opp'].append(f[1])
        by[g][f'{res}_t'].append(d['step_count'])
        by[g]['all_own'].append(f[0]); by[g]['all_opp'].append(f[1])
        by[g]['own_le1'].append(1 if f[0] <= 1 else 0)
    out = {}
    for g in ORDER:
        if g not in by: continue
        b = by[g]
        out[g] = dict(
            n_win=len(b['Win_own']), n_lose=len(b['Lose_own']), n_draw=len(b['Draw_own']),
            lose_own_fighters=mean_se(b['Lose_own']), lose_opp_fighters=mean_se(b['Lose_opp']),
            win_own_fighters=mean_se(b['Win_own']), win_opp_fighters=mean_se(b['Win_opp']),
            all_own_fighters=mean_se(b['all_own']), all_opp_fighters=mean_se(b['all_opp']),
            share_own_le1=mean_se(b['own_le1']),
            lose_own_hist={k: b['Lose_own'].count(k) for k in range(5)},
            lose_time_quartiles=[round(v) for v in st.quantiles(b['Lose_t'], n=4)] if len(b['Lose_t']) >= 4 else sorted(b['Lose_t']))
    (HERE / 'public_alive.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    for g, v in out.items():
        print(g, 'W/L/D', v['n_win'], v['n_lose'], v['n_draw'], '| lose own', v['lose_own_fighters'], 'opp', v['lose_opp_fighters'],
              '| win own', v['win_own_fighters'], '| own<=1', v['share_own_le1'], v['lose_own_hist'])


if __name__ == '__main__':
    main()
