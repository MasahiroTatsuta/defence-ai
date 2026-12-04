"""公開の同じ期間の差と、手元の各指標の差を並べる（calibration.json を読むだけ、判定に使わない）。

公開の差：同じ期間（2枠が同時に動いた区間）の (1) 相手1組あたりの勝率（record、分け.5）の差、(2) 掲載明細の試合の平均得点の差、
(3) 1秒ごとの相手との試合の勝率の差。SEは record は二項、明細はラウンドごとのまとまり（クラスタ）。
手元の差：各段（探索＋追試を逆分散で合わせた値）を鎖で足す。G＝(B26＋A25)/2、H＝直接対決の得点−0.5、M＝判定の主指標。
V1・V2 は同じseedの組での腕の差（腕が入っている組だけ）。出力 agreement.json。"""
import json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent
C = json.load(open(HERE / 'calibration.json'))

# 公開の名前 → 鎖の段
CHAIN = ['R0', 'S1a', 'P1', 'W1', 'D2', 'W2', 'Q1', 'L2', 'E1', 'Q2', 'S3']
STEP_OF = {c: c for c in CHAIN[1:]}   # 段 c は c − 前の段


def pooled(stages, key):
    xs = []
    for s in stages:
        if s.get('missing'):
            continue
        if key == 'M':
            v = s['M']
            if v.get('se'):
                xs.append((v['mean'], v['se']))
            elif v.get('mean') is not None and s['stage'] == 'exploration' and key == 'M':
                xs.append((v['mean'], 0.0344))           # S1探索は result.md の ±.0344
            continue
        g = s.get('guards', {})
        if key == 'G':
            if 'B26' in g and 'A25' in g:
                xs.append(((g['B26']['mean'] + g['A25']['mean']) / 2, math.sqrt(g['B26']['se'] ** 2 + g['A25']['se'] ** 2) / 2))
            elif 'B26_A25' in g:
                xs.append((g['B26_A25']['mean'], g['B26_A25']['se']))
        elif key == 'H':
            hk = [k for k in g if k.startswith('H_vs')]
            if hk:
                xs.append((g[hk[0]]['mean'], g[hk[0]]['se']))
    if not xs:
        return None
    w = [1 / se ** 2 for _, se in xs]
    m = sum(wi * x for wi, (x, _) in zip(w, xs)) / sum(w)
    return m, math.sqrt(1 / sum(w))


def chain(a, b, key):
    """a − b を鎖で足す（a が後の段）。"""
    ia, ib = CHAIN.index(a), CHAIN.index(b)
    sign = 1
    if ia < ib:
        ia, ib, sign = ib, ia, -1
    m = v = 0.0
    for c in CHAIN[ib + 1: ia + 1]:
        st = C['local'][c]['stages']
        p = pooled(st, key)
        if p is None:
            return None
        m += p[0]; v += p[1] ** 2
    return sign * m, math.sqrt(v)


def screen(scr, a, b, opp):
    d = C['screens'][scr]['diffs'].get(f'{a}-{b}|{opp}')
    if d:
        return d['mean'], d['se']
    d = C['screens'][scr]['diffs'].get(f'{b}-{a}|{opp}')
    if d:
        return -d['mean'], d['se']
    return None


NAME = {'r0': 'R0', 's1a': 'S1a', 'p1': 'P1', 'w1': 'W1', 'd2': 'D2', 'w2': 'W2', 'q1': 'Q1', 'l2': 'L2', 'e1': 'E1', 's3': 'S3'}
# 比べる向き（後の案 − 基準）
ORDER = {('r0', 's1a'): ('S1a', 'R0'), ('p1', 's1a'): ('P1', 'S1a'), ('s1a', 'w1'): ('W1', 'S1a'), ('d2', 's1a'): ('D2', 'S1a'),
         ('s1a', 'w2'): ('W2', 'S1a'), ('q1', 's1a'): ('Q1', 'S1a'), ('l2', 'q1'): ('L2', 'Q1'), ('e1', 'q1'): ('E1', 'Q1'), ('q1', 's3'): ('S3', 'Q1')}


def main():
    rows = {}
    for w in C['same_period']:
        a, b = ORDER[(w['x'], w['y'])]
        ka = [k for k, v in NAME.items() if v == a][0]; kb = [k for k, v in NAME.items() if v == b][0]
        ra, rb = w['rec'][ka], w['rec'][kb]
        key = f'{a}−{b}'
        acc = rows.setdefault(key, dict(windows=[], A=dict(W=0, L=0, D=0, sc=[], g1=[0, 0, 0], ga=[]), B=dict(W=0, L=0, D=0, sc=[], g1=[0, 0, 0], ga=[])))
        acc['windows'].append(f"{w['t0']}→{w['t1']}")
        for side, r in (('A', ra), ('B', rb)):
            acc[side]['W'] += r['W']; acc[side]['L'] += r['L']; acc[side]['D'] += r['D']
            g = r['games']
            acc[side]['g1'][0] += g['1s']['win']; acc[side]['g1'][1] += g['1s']['lose']; acc[side]['g1'][2] += g['1s']['draw']
            if g['all']['n']:
                acc[side]['ga'].append((g['all']['score'], g['all']['score_se'] or 0.0, g['all']['n']))
    out = {}
    for key, acc in rows.items():
        a, b = key.split('−')
        def rate(s):
            n = s['W'] + s['L'] + s['D']
            return ((s['W'] + 0.5 * s['D']) / n, n) if n else (None, 0)
        pa, na = rate(acc['A']); pb, nb = rate(acc['B'])
        se_pair = math.sqrt(pa * (1 - pa) / na + pb * (1 - pb) / nb) if na and nb else None
        def gscore(s):
            if not s['ga']:
                return None, None
            n = sum(x[2] for x in s['ga'])
            m = sum(x[0] * x[2] for x in s['ga']) / n
            se = math.sqrt(sum((x[1] * x[2] / n) ** 2 for x in s['ga']))
            return m, se
        sa, sea = gscore(acc['A']); sb, seb = gscore(acc['B'])
        g1a = acc['A']['g1']; g1b = acc['B']['g1']
        def r1(g):
            n = sum(g)
            return ((g[0] + 0.5 * g[2]) / n, n) if n else (None, 0)
        p1a, n1a = r1(g1a); p1b, n1b = r1(g1b)
        pub = dict(windows=acc['windows'], pairs=dict(A=f"{acc['A']['W']}-{acc['A']['L']}-{acc['A']['D']}", B=f"{acc['B']['W']}-{acc['B']['L']}-{acc['B']['D']}",
                                                      diff=(pa - pb) if pa is not None and pb is not None else None, se=se_pair),
                   game_score=dict(A=sa, B=sb, diff=(sa - sb) if sa is not None and sb is not None else None,
                                   se=math.sqrt(sea ** 2 + seb ** 2) if sea is not None and seb is not None else None),
                   one_second=dict(A=f"{g1a[0]}-{g1a[1]}-{g1a[2]}", B=f"{g1b[0]}-{g1b[1]}-{g1b[2]}",
                                   diff=(p1a - p1b) if p1a is not None and p1b is not None else None,
                                   se=math.sqrt(p1a * (1 - p1a) / n1a + p1b * (1 - p1b) / n1b) if n1a and n1b else None))
        loc = {k: chain(a, b, k) for k in ('G', 'H', 'M')}
        for scr, opps in (('V1', ['BMF', 'BMR', 'BMA', 'ALL']), ('V2', ['HS3', 'HK2', 'ALL'])):
            for o in opps:
                loc[f'{scr}_{o}'] = screen(scr, a, b, o)
        out[key] = dict(public=pub, local=loc)
    (HERE / 'agreement.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    fmt = lambda v: '   —   ' if v is None else (f"{v[0]:+.3f}({v[0] / v[1]:+.1f})" if v[1] else f"{v[0]:+.3f}(—)")
    print('比較        公開:組の勝率差(z)  明細の得点差(z)  1秒相手の勝率差(z) | 手元: G鎖  H鎖  M鎖  V1_ALL  V1_BMR  V2_ALL')
    for key, v in out.items():
        p = v['public']
        z = lambda d: '   —   ' if d['diff'] is None or not d['se'] else f"{d['diff']:+.3f}({d['diff'] / d['se']:+.1f})"
        L = v['local']
        print(f"{key:8s} {z(p['pairs']):>16s} {z(p['game_score']):>16s} {z(p['one_second']):>16s} | {fmt(L['G'])} {fmt(L['H'])} {fmt(L['M'])} {fmt(L['V1_ALL'])} {fmt(L['V1_BMR'])} {fmt(L['V2_ALL'])}")
        print(f"         組 {p['pairs']['A']} 対 {p['pairs']['B']}、1秒相手 {p['one_second']['A']} 対 {p['one_second']['B']}、区間 {', '.join(p['windows'])}")


if __name__ == '__main__':
    main()
