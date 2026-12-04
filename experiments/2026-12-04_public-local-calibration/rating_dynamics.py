"""公開レーティングの動き方の推定（新しい対戦0、通信0、手元の原票だけ）。

前提の確認（このスクリプトの1章）：
- 1回の公開の更新（ラウンド）で、各提出は相手5組×両色＝10試合をする。record の勝敗は「相手1組（2試合）」ごとに、こちらの2試合の得点の和が1.0を超えれば勝ち、
  ちょうど1.0なら分け、未満なら負け。掲載明細の10件は最新のラウンドの10試合（色が必ず5・5、同じ相手の2試合は相手の型が同じ）。
  検証：dn＝5の区間93のうち、型をそろえた組み合わせで record の増分を再現できるものが89（record をシャッフルすると平均40）。
- 投稿直後の最初の記録は必ず n＝8（最初のラウンドは8組）。

2章：1組あたりのレーティングの変化の大きさが戦数 n とともに縮む形を、Elo型の期待値つきで当てはめる：
  Δr（区間） ＝ Σ_組 k(n)·(S − E(r))、k(n) ＝ c·n^(−a)、E(r) ＝ 1/(1+10^((R̄−r)/400))
  S は組の結果（勝1・分.5・負0）か、組の得点の和/2（連続）か。dn＝5の区間（明細がその5組そのもの）で両方を当てはめて比べる。
3章：当てはめた式で、新しい投稿のレーティングがn＝30・60・120でどれだけぶれるか、+30点の差を見分けるのに何組要るかを模擬する。
出力：rating_dynamics.json"""
import json, math, random, statistics as st, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from public_load import load  # noqa: E402
sys.path.insert(0, str(HERE.parents[0] / '2026-12-01_public-opponent-diagnostic'))
from public_opponents import seconds_per_step  # noqa: E402

V120_START = time.mktime(time.strptime('2026-11-12 00:00', '%Y-%m-%d %H:%M'))


def intervals(files, series):
    byp = {f['path']: f for f in files}
    out = []
    for s in series:
        pts = s['points']
        for a, b in zip(pts, pts[1:]):
            dn = b['n'] - a['n']
            if dn <= 0:
                continue
            ds = byp[b['path']]['details']
            scont = None
            if dn == 5:
                scont = sum(d['detail']['scores'].get(d['own'], 0.0) for d in ds) / 2.0
            out.append(dict(sid=s['id'], cand=s['cand'], t0=a['time'], t1=b['time'], n0=a['n'], n1=b['n'], dn=dn,
                            r0=a['rating'], r1=b['rating'], dr=b['rating'] - a['rating'],
                            S=(b['win'] - a['win']) + 0.5 * (b['draw'] - a['draw']), Scont=scont, v120=a['time'] >= V120_START))
    return out


def E(r, Rbar):
    return 1.0 / (1.0 + 10 ** ((Rbar - r) / 400.0))


def predict(iv, c, a, Rbar, key='S'):
    nmid = iv['n0'] + iv['dn'] / 2.0
    return c * nmid ** (-a) * (iv[key] - iv['dn'] * E(iv['r0'], Rbar))


def fit(ivs, key='S'):
    """格子探索＋局所の細かい探索（stdlibのみ）。最小二乗。"""
    best = None
    for a in [x / 20 for x in range(0, 31)]:            # 0..1.5
        for Rbar in range(1450, 1801, 10):
            # c は線形なので閉じた形で
            xs = [(iv['n0'] + iv['dn'] / 2.0) ** (-a) * (iv[key] - iv['dn'] * E(iv['r0'], Rbar)) for iv in ivs]
            sxx = sum(x * x for x in xs)
            if sxx <= 0:
                continue
            c = sum(x * iv['dr'] for x, iv in zip(xs, ivs)) / sxx
            sse = sum((iv['dr'] - c * x) ** 2 for x, iv in zip(xs, ivs))
            if best is None or sse < best[0]:
                best = (sse, c, a, Rbar)
    sse, c, a, Rbar = best
    tss = sum((iv['dr'] - st.mean([v['dr'] for v in ivs])) ** 2 for iv in ivs)
    return dict(c=c, a=a, Rbar=Rbar, sse=sse, r2=1 - sse / tss, n=len(ivs), resid_sd=math.sqrt(sse / max(1, len(ivs) - 3)))


def simulate(c, a, Rbar, true_r, n_end, spread=150.0, start=1500.0, reps=4000, seed=7, first=8, step=5):
    """新しい投稿：開始1500、最初に8組、以後5組ずつ。相手のレーティングは R̄ を中心に正規（spread）で、組の勝ち確率は真の強さで決まる（分けは無視）。"""
    rng = random.Random(seed)
    res = {}
    checkpoints = sorted(set(n_end))
    for _ in range(reps):
        r, n = start, 0
        sched = [first] + [step] * 200
        for m in sched:
            dr = 0.0
            for _ in range(m):
                opp = rng.gauss(Rbar, spread)
                p = 1.0 / (1.0 + 10 ** ((opp - true_r) / 400.0))
                s = 1.0 if rng.random() < p else 0.0
                e = 1.0 / (1.0 + 10 ** ((opp - r) / 400.0))
                dr += c * (n + m / 2.0) ** (-a) * (s - e)
            r += dr; n += m
            if n in checkpoints:
                res.setdefault(n, []).append(r)
            if n >= max(checkpoints):
                break
    return {n: dict(mean=st.mean(v), sd=st.pstdev(v), q10=sorted(v)[len(v) // 10], q90=sorted(v)[9 * len(v) // 10]) for n, v in res.items()}


def main():
    files, series, details = load()
    ivs = intervals(files, series)
    out = {}
    # 1. 組の数とラウンドの間隔（v1.2.0期、稼働中の系列）
    per_day = []
    for s in series:
        p = [x for x in s['points'] if x['time'] >= V120_START]
        if len(p) >= 2 and p[-1]['n'] - p[0]['n'] >= 20:
            # 枠から外れていた期間（L2・E1・S3の入れ替え）を避け、連続した区間だけで数える：12時間以上あいた区間は除く
            seg = [(b['n'] - a['n'], (b['time'] - a['time']) / 86400) for a, b in zip(p, p[1:]) if (b['time'] - a['time']) / 3600 <= 30]
            n = sum(x for x, _ in seg); d = sum(y for _, y in seg)
            if d > 0.5:
                per_day.append(dict(series=s['id'], pairs=n, days=round(d, 2), pairs_per_day=round(n / d, 2)))
    out['pairs_per_day'] = per_day
    # 2. 当てはめ
    v120 = [iv for iv in ivs if iv['v120']]
    five = [iv for iv in v120 if iv['dn'] == 5 and iv['Scont'] is not None]
    out['fit_all_v120_WLD'] = fit(v120, 'S')
    out['fit_dn5_v120_WLD'] = fit(five, 'S')
    out['fit_dn5_v120_cont'] = fit(five, 'Scont')
    out['fit_all_periods_WLD'] = fit(ivs, 'S')
    # 3. 模擬
    f = out['fit_all_v120_WLD']
    sims = {}
    for true_r in (1600, 1640, 1670, 1700):
        sims[str(true_r)] = simulate(f['c'], f['a'], f['Rbar'], true_r, [8, 13, 18, 33, 58, 118, 178])
    out['simulation_new_post'] = sims
    # 2つの投稿の差を見分ける：真の差+30、同じ期間に同じ数の組
    rng = random.Random(11)
    detect = {}
    for npairs in (30, 60, 120, 240, 480):
        hits = 0; reps = 2000
        for _ in range(reps):
            sA = sB = 0.0
            for _ in range(npairs):
                for who in ('A', 'B'):
                    opp = rng.gauss(f['Rbar'], 150.0)
                    tr = 1670.0 if who == 'A' else 1640.0
                    p = 1.0 / (1.0 + 10 ** ((opp - tr) / 400.0))
                    w = 1.0 if rng.random() < p else 0.0
                    if who == 'A': sA += w
                    else: sB += w
            pa, pb = sA / npairs, sB / npairs
            se = math.sqrt(max(1e-9, pa * (1 - pa) / npairs + pb * (1 - pb) / npairs))
            if (pa - pb) / se >= 2.0:
                hits += 1
        detect[str(npairs)] = dict(power_2SE=hits / reps)
    out['detect_plus30_by_winrate'] = detect
    (HERE / 'rating_dynamics.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'simulation_new_post'}, indent=1, ensure_ascii=False))
    for k, v in sims.items():
        print('true', k, {n: (round(x['mean'], 1), round(x['sd'], 1), round(x['q10']), round(x['q90'])) for n, x in sorted(v.items())})


if __name__ == '__main__':
    main()
