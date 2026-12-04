"""公開成績と手元判定の対応づけ（新しい対戦0、通信0、手元の記録だけ、判定に使わない）。

入力：public_load.py（公開原票）、各実験dirの analysis.json、V1・V2 の records.json。
出力：calibration.json（表A〜E）。標準出力に要約。

表A 公開の成績（提出ごと、v1.2.0期＝11/12以降）：record（相手1組＝2試合が単位）、掲載明細（試合単位、1秒／3秒の相手別）。
表B 同じ期間の比較：2枠が同時に動いていた区間ごとの増分と、その区間のラウンドの掲載明細。
表C 手元の判定：各案の探索・追試の M と歯止めの部分群（B26・A25・H・赤・青・速攻型）。
表D V1・V2：腕ごと・相手ごとの得点と勝率、腕の差（同じseedの組での対応のある差）。
表E 予測の当たり外れ：公開の同じ期間の差と、手元の各指標の差の向き・大きさ。5腕（R0・S1a・Q1・E1・S3）の順位相関とその幅。"""
import json, math, random, statistics as st, sys, time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0, str(HERE))
from public_load import load  # noqa: E402

V120_START = time.mktime(time.strptime('2026-11-12 00:00', '%Y-%m-%d %H:%M'))
NAMES = {'r0': 'R0', 's1a': 'S1a', 'p1': 'P1', 'w1': 'W1', 'd2': 'D2', 'w2': 'W2', 'q1': 'Q1', 'l2': 'L2', 'e1': 'E1', 's3': 'S3', 'g2h': 'G2H'}
PUBLIC = ['r0', 's1a', 'p1', 'w1', 'd2', 'w2', 'q1', 'l2', 'e1', 's3']


def jst(t):
    return time.strftime('%m/%d %H:%M', time.localtime(t))


def mean_se(xs):
    if len(xs) < 2:
        return (xs[0] if xs else None), None
    return st.mean(xs), st.stdev(xs) / math.sqrt(len(xs))


def wld_rate(c):
    n = c['Win'] + c['Lose'] + c['Draw']
    return (c['Win'] + 0.5 * c['Draw']) / n if n else None, n


def cluster_rate(games, key):
    """ラウンド（原票）ごとのまとまりを1単位にした率とSE（同じラウンドの試合は独立でないので保守側）。"""
    by = defaultdict(list)
    for g in games:
        by[g['first_path']].append(key(g))
    tot = sum(len(v) for v in by.values())
    if tot == 0:
        return None, None, 0
    p = sum(sum(v) for v in by.values()) / tot
    k = len(by)
    if k < 2:
        return p, None, tot
    # 比の推定量のクラスタ頑健SE
    var = sum((sum(v) - p * len(v)) ** 2 for v in by.values()) * k / (k - 1) / tot ** 2
    return p, math.sqrt(var), tot


def game_summary(games):
    out = {}
    for lab, sel in (('all', lambda g: g['unit'] is not None), ('1s', lambda g: g['unit'] == 1), ('3s', lambda g: g['unit'] == 3)):
        gs = [g for g in games if sel(g) and g['result'] in ('Win', 'Lose', 'Draw')]
        c = Counter(g['result'] for g in gs)
        wr, se, n = cluster_rate(gs, lambda g: {'Win': 1.0, 'Draw': 0.5, 'Lose': 0.0}[g['result']])
        sc, sse, _ = cluster_rate(gs, lambda g: g['score'])
        out[lab] = dict(n=n, win=c['Win'], lose=c['Lose'], draw=c['Draw'], win_rate=wr, win_rate_se=se, score=sc, score_se=sse)
    return out


def snapshots(files):
    """同じ時刻（15分以内）に保存された原票をひとまとめにする。"""
    fs = sorted([f for f in files if f['cand'] in PUBLIC and f['mtime'] >= V120_START], key=lambda f: f['mtime'])
    snaps = []
    for f in fs:
        if snaps and f['mtime'] - snaps[-1]['t'] <= 900 and f['cand'] not in snaps[-1]['by']:
            snaps[-1]['by'][f['cand']] = f
        else:
            snaps.append(dict(t=f['mtime'], by={f['cand']: f}))
    return snaps


def same_period(files, details):
    snaps = snapshots(files)
    pairs = defaultdict(list)
    for a, b in zip(snaps, snaps[1:]):
        common = set(a['by']) & set(b['by'])
        for x in common:
            for y in common:
                if x < y:
                    fa_x, fb_x, fa_y, fb_y = a['by'][x], b['by'][x], a['by'][y], b['by'][y]
                    nx = (fb_x['win'] + fb_x['loss'] + fb_x['draw']) - (fa_x['win'] + fa_x['loss'] + fa_x['draw'])
                    ny = (fb_y['win'] + fb_y['loss'] + fb_y['draw']) - (fa_y['win'] + fa_y['loss'] + fa_y['draw'])
                    if nx < 0 or ny < 0:
                        continue
                    pairs[(x, y)].append(dict(t0=a['t'], t1=b['t'], fx=fb_x, fy=fb_y, ax=fa_x, ay=fa_y))
    out = []
    for (x, y), steps in sorted(pairs.items()):
        # 連続した区間ごとにまとめる
        runs, cur = [], [steps[0]]
        for s in steps[1:]:
            if abs(s['t0'] - cur[-1]['t1']) < 1:
                cur.append(s)
            else:
                runs.append(cur); cur = [s]
        runs.append(cur)
        for run in runs:
            rec = {}
            for who, fa, fb in ((x, run[0]['ax'], run[-1]['fx']), (y, run[0]['ay'], run[-1]['fy'])):
                dW, dL, dD = fb['win'] - fa['win'], fb['loss'] - fa['loss'], fb['draw'] - fa['draw']
                n = dW + dL + dD
                paths = {s['fx' if who == x else 'fy']['path'] for s in run}
                games = [d for d in details if d['first_path'] in paths]
                rec[who] = dict(pairs=n, W=dW, L=dL, D=dD, pair_rate=((dW + 0.5 * dD) / n if n else None),
                                rating_from=fa['rating'], rating_to=fb['rating'], games=game_summary(games))
            out.append(dict(x=x, y=y, t0=jst(run[0]['t0']), t1=jst(run[-1]['t1']), snapshots=len(run) + 1, **{'rec': rec}))
    return out


def two_rate_z(p1, n1, p2, n2):
    if not n1 or not n2:
        return None
    se = math.sqrt(max(1e-12, p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2))
    return (p1 - p2) / se


# ---------------- 手元 ----------------
LOCAL_DIRS = {
    'S1a': ('R0', ['2026-11-15_s1-exploration', '2026-11-15_s1-confirmation']),
    'F1': ('S1a', ['2026-11-18_f1-exploration']),
    'P1': ('S1a', ['2026-11-19_p1-exploration', '2026-11-19_p1-confirmation']),
    'W1': ('P1', ['2026-11-20_w1-exploration', '2026-11-20_w1-confirmation']),
    'D2': ('W1', ['2026-11-21_d2-exploration', '2026-11-21_d2-confirmation']),
    'N1': ('D2', ['2026-11-23_n1-exploration']),
    'W2': ('D2', ['2026-11-23_w2-exploration', '2026-11-23_w2-confirmation']),
    'Q1': ('W2', ['2026-11-24_q1-exploration', '2026-11-24_q1-confirmation']),
    'L1': ('Q1', ['2026-11-26_l1-exploration']),
    'L2': ('Q1', ['2026-11-27_l2-exploration', '2026-11-27_l2-confirmation']),
    'E1': ('L2', ['2026-11-28_e1-exploration', '2026-11-29_e1-confirmation']),
    'Q2': ('E1', ['2026-11-30_q2-exploration', '2026-11-30_q2-confirmation']),
    'S3': ('Q2', ['2026-12-01_s3-exploration', '2026-12-02_s3-confirmation']),
    'G2H': ('S3G', ['2026-12-04_g2-exploration', '2026-12-04_g2-confirmation']),
}


def local_judgements():
    out = {}
    for cand, (base, dirs) in LOCAL_DIRS.items():
        rows = []
        for d in dirs:
            p = EXP / d / 'analysis.json'
            if not p.exists():
                rows.append(dict(dir=d, missing=True)); continue
            a = json.load(open(p))
            if 'judge' in a and isinstance(a['judge'], dict) and 'M' in a['judge']:
                j = a['judge']
                g = {k: dict(mean=v['mean'], se=v['se'], t=v['t']) for k, v in j.get('guards', {}).items()}
                rows.append(dict(dir=d, stage=j.get('stage'), verdict=a.get('verdict'), final=a.get('final_label'),
                                 M=dict(mean=j['M']['mean'], se=j['M']['se'], t=j['M']['t']), lower95=j.get('lower_95'), guards=g,
                                 K=j.get('K_diagnostic', {}).get('mean')))
            elif 'summary' in a:          # S1 confirmation
                s = a['summary']
                rows.append(dict(dir=d, stage='confirmation', verdict=a.get('verdict'),
                                 M=dict(mean=s['combined']['mean_diff'], se=s['combined']['se'], t=s['combined']['t']),
                                 guards={k: dict(mean=s[k]['mean_diff'], se=s[k]['se'], t=s[k]['t']) for k in ('B26', 'A25', 'Red', 'Blue')}))
            elif 'arms' in a:             # S1 exploration
                rws = a['rows']
                diffs = defaultdict(list)
                for r in rws:
                    # 行の形を吸収：R0とS1aの同じseed・相手・色の差
                    pass
                rows.append(dict(dir=d, stage='exploration', verdict='pass' if a.get('pass_to_confirmation') else 'stop',
                                 M=dict(mean=a['arms']['S1a']['mean'] - a['mean_R0'], se=None, t=None), guards={},
                                 note='S1a−R0（B26・A25合わせて、240戦）。SEは result.md の ±.0344'))
        out[cand] = dict(base=base, stages=rows)
    return out


def vscreen(dirname, arms, opps):
    recs = json.load(open(EXP / dirname / 'records.json'))
    lv = {}
    for a in arms:
        for o in opps + ['ALL']:
            rs = [r for r in recs if r['arm'] == a and (o == 'ALL' or r['opponent'] == o)]
            if not rs:
                continue
            sc = [r['score'] for r in rs]
            wn = [1.0 if r['result'] == 'Win' else 0.5 if r['result'] == 'Draw' else 0.0 for r in rs]
            m, se = mean_se(sc); w, wse = mean_se(wn)
            lv[f'{a}|{o}'] = dict(n=len(rs), score=m, score_se=se, win=w, win_se=wse)
    # 対応のある差（unit＝seed、相手、色が同じ組の得点差を unit ごとに平均）
    def diff(a, b, o):
        by = defaultdict(dict)
        for r in recs:
            if o != 'ALL' and r['opponent'] != o:
                continue
            by[(r['unit'], r['opponent'], r['color'])][r['arm']] = r['score']
        per_unit = defaultdict(list)
        for (u, op, c), v in by.items():
            if a in v and b in v:
                per_unit[u].append(v[a] - v[b])
        xs = [st.mean(v) for v in per_unit.values()]
        m, se = mean_se(xs)
        return dict(mean=m, se=se, t=(m / se if se else None), units=len(xs))
    diffs = {}
    for a, b in [('S1a', 'R0'), ('Q1', 'S1a'), ('E1', 'Q1'), ('S3', 'Q1'), ('L1', 'Q1'), ('Q1', 'R0'), ('S3', 'S1a'), ('E1', 'S1a'), ('S3G', 'S3'), ('S3G', 'Q1')]:
        if a in arms and b in arms:
            for o in opps + ['ALL']:
                diffs[f'{a}-{b}|{o}'] = diff(a, b, o)
    return dict(levels=lv, diffs=diffs)


def spearman(x, y):
    def ranks(v):
        idx = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[idx[j + 1]] == v[idx[i]]:
                j += 1
            for k in range(i, j + 1):
                r[idx[k]] = (i + j) / 2.0
            i = j + 1
        return r
    rx, ry = ranks(x), ranks(y)
    mx, my = st.mean(rx), st.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else 0.0


def main():
    files, series, details = load()
    v120_details = [d for d in details if d['first_time'] >= V120_START and d['cand'] in PUBLIC]
    # 表A
    A = {}
    for c in PUBLIC:
        ss = [s for s in series if s['cand'] == c and s['points'][-1]['time'] >= V120_START]
        if c == 'r0':
            ss = [s for s in ss if s['post'].startswith('r0_v120')]
        recs = []
        for s in ss:
            p = s['points'][-1]
            n = p['win'] + p['loss'] + p['draw']
            at30 = min(s['points'], key=lambda q: abs(q['n'] - 33))
            recs.append(dict(series=s['id'], first=jst(s['points'][0]['time']), last=jst(p['time']), W=p['win'], L=p['loss'], D=p['draw'], pairs=n,
                             pair_rate=(p['win'] + 0.5 * p['draw']) / n if n else None,
                             pair_rate_se=math.sqrt(max(1e-9, ((p['win'] + 0.5 * p['draw']) / n) * (1 - (p['win'] + 0.5 * p['draw']) / n) / n)) if n else None,
                             rating_last=p['rating'], rating_near33=dict(n=at30['n'], r=at30['rating'])))
        g = [d for d in v120_details if d['cand'] == c]
        if c == 'r0':
            g = [d for d in g if d['post'].startswith('r0_v120')]
        A[NAMES[c]] = dict(records=recs, games=game_summary(g), rounds=len({d['first_path'] for d in g}))
    # 表B
    B = same_period(files, v120_details)
    # 表C
    C = local_judgements()
    # 表D
    D = dict(V1=vscreen('2026-12-03_v1-screen', ['R0', 'S1a', 'Q1', 'E1', 'S3', 'L1'], ['BMF', 'BMR', 'BMA']),
             V2=vscreen('2026-12-03_v2-screen', ['R0', 'S1a', 'Q1', 'E1', 'S3', 'L1', 'S3G'], ['HS3', 'HK2']))
    # 表E：5腕の順位相関（公開の1秒相手の勝率／3秒／全体 と 手元の各指標）
    arms = ['R0', 'S1a', 'Q1', 'E1', 'S3']
    pub = {k: [A[a]['games'][k]['win_rate'] for a in arms] for k in ('1s', '3s', 'all')}
    pub_n = {k: [A[a]['games'][k]['n'] for a in arms] for k in ('1s', '3s', 'all')}
    loc = {}
    for o in ['BMF', 'BMR', 'BMA', 'ALL']:
        loc[f'V1_{o}'] = [D['V1']['levels'][f'{a}|{o}']['score'] for a in arms]
    for o in ['HS3', 'HK2', 'ALL']:
        loc[f'V2_{o}'] = [D['V2']['levels'][f'{a}|{o}']['score'] for a in arms]
    rng = random.Random(20261205)
    E = {}
    for pk in ('1s', 'all'):
        for lk, lv in loc.items():
            rho = spearman(pub[pk], lv)
            # 公開の率を二項で、手元の得点を正規（SE）で揺らした順位相関の分布
            sims = []
            src = 'V1' if lk.startswith('V1') else 'V2'
            o = lk.split('_', 1)[1]
            for _ in range(4000):
                pp = []
                for a, p, n in zip(arms, pub[pk], pub_n[pk]):
                    k = sum(1 for _ in range(n) if rng.random() < p)
                    pp.append(k / n)
                ll = []
                for a in arms:
                    L = D[src]['levels'][f'{a}|{o}']
                    ll.append(rng.gauss(L['score'], L['score_se'] or 0.0))
                sims.append(spearman(pp, ll))
            sims.sort()
            E[f'{pk}~{lk}'] = dict(rho=rho, q05=sims[len(sims) // 20], q50=sims[len(sims) // 2], q95=sims[19 * len(sims) // 20],
                                   p_rho_gt0=sum(s > 0 for s in sims) / len(sims))
    out = dict(note='新しい対戦0、通信0。公開は掲載明細（最新ラウンドの10試合）と record（相手1組＝2試合が単位）。判定に使わない。',
               public=A, same_period=B, local=C, screens=D, rank_agreement=dict(arms=arms, public=pub, public_n=pub_n, local=loc, spearman=E))
    (HERE / 'calibration.json').write_text(json.dumps(out, indent=1, ensure_ascii=False, default=lambda o: None) + '\n')

    # ---- 要約の表示 ----
    print('## 表A 公開（v1.2.0期）')
    for k, v in A.items():
        for r in v['records']:
            print(f"{k:4s} {r['series']:22s} {r['first']}→{r['last']} pairs {r['W']}-{r['L']}-{r['D']} ({r['pairs']}) rate {r['pair_rate']:.3f}±{r['pair_rate_se']:.3f} rating {r['rating_last']:.1f} (n{r['rating_near33']['n']}: {r['rating_near33']['r']:.1f})")
        for lab in ('1s', '3s', 'all'):
            gsum = v['games'][lab]
            if gsum['n']:
                print(f"     games {lab}: {gsum['win']}-{gsum['lose']}-{gsum['draw']} n{gsum['n']} win {gsum['win_rate']:.3f}±{(gsum['win_rate_se'] or 0):.3f} score {gsum['score']:.3f}±{(gsum['score_se'] or 0):.3f}  rounds {v['rounds']}")
    print('## 表B 同じ期間')
    for b in B:
        x, y = b['x'], b['y']
        rx, ry = b['rec'][x], b['rec'][y]
        z = two_rate_z(rx['pair_rate'] or 0, rx['pairs'], ry['pair_rate'] or 0, ry['pairs'])
        print(f"{NAMES[x]}/{NAMES[y]} {b['t0']}→{b['t1']} ({b['snapshots']} snaps): {NAMES[x]} {rx['W']}-{rx['L']}-{rx['D']} r {rx['rating_from']:.0f}→{rx['rating_to']:.0f} | {NAMES[y]} {ry['W']}-{ry['L']}-{ry['D']} r {ry['rating_from']:.0f}→{ry['rating_to']:.0f} | z(pair x−y) {z if z is None else round(z, 2)}")
        for who in (x, y):
            gg = b['rec'][who]['games']
            print(f"      {NAMES[who]:4s} games 1s {gg['1s']['win']}-{gg['1s']['lose']}-{gg['1s']['draw']}  3s {gg['3s']['win']}-{gg['3s']['lose']}-{gg['3s']['draw']}  score {gg['all']['score'] if gg['all']['score'] is None else round(gg['all']['score'], 3)}")
    print('## 表D V1/V2 の腕の差')
    for scr in ('V1', 'V2'):
        for k, v in D[scr]['diffs'].items():
            if v['mean'] is not None:
                tt = f"{v['t']:+.2f}" if v['t'] is not None else 'n/a（全組で同じ）'
                print(f"{scr} {k:16s} {v['mean']:+.3f} ± {(v['se'] or 0):.3f} t {tt} (units {v['units']})")
    print('## 表E 順位相関（5腕）')
    for k, v in E.items():
        print(f"{k:14s} rho {v['rho']:+.2f}  模擬 5%/50%/95% {v['q05']:+.2f}/{v['q50']:+.2f}/{v['q95']:+.2f}  P(rho>0) {v['p_rho_gt0']:.2f}")


if __name__ == '__main__':
    main()
