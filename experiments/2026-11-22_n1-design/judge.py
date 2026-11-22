"""N1の事前固定判定（design.md 3章。2026-11-22、探索の初回POSTの前に固定し、以後は閾値・戦数・式を変えない）。stdlibのみ。
D2の judge.py（experiments/2026-11-21_d2-design）と同じ単位・同じMの式で、比べる組だけが変わる：土台D2と、D2の支援機に高度保持（pitchだけ）を足したN1。
仕組みの確認は2つ：(1) N1の高度保持の差し替え行（Host検査 n1_verify が数えた n1 の applied 行）が1試合あたり100行以上、
(2) N1のGブロックの各試合の「290〜310秒の支援機の高度の中央値」の中央値が5,000m以上。Kは記録するが判定に使わない。

入力は試合記録のlist。1試合が1件：
  dict(block='G'|'H', unit=int, slot='S'|'U', seed=int, opponent='B26'|'A25'|'D2', color='Red'|'Blue',
       variant='D2'|'N1', score=自軍の得点, hit_rate=自軍の命中率, opponent_hit_rate=相手の命中率)
- Gブロック（unitごとにseed s_u）：s_u × {B26, A25} × {赤, 青} × {D2, N1}。同じ相手・同じ色の（N1−D2）を4組。
- Hブロック（unitごとにseed s_u と u_u）：{s_u, u_u} × {赤, 青}、N1が相手D2（D2の提出用ZIPと同一bytes）と対戦。（N1の得点−0.5）を4戦。
1 unit = 12戦。単位の値は上の8つの値の平均。errorや欠損のある試合は入れない。揃っていなければ例外を出し、判定しない。"""
import math
import statistics as st

G_OPPONENTS = ('B26', 'A25')
COLORS = ('Red', 'Blue')
H_SLOTS = ('S', 'U')
UNITS = dict(exploration=45, confirmation=60)
# 両側95%のt臨界値（片側p≤0.025）。scipy.stats.t.ppf(0.975, df)：df44=2.01537, df59=2.00100。test_judge.pyで独立に再計算して照合する
T_975 = {44: 2.0154, 59: 2.0010}
MARGIN = 0.02    # 非劣性の許容幅（得点）。W1のR0に対する改善（+0.1225）の約1/6
GUARD_SE = 2.0   # 部分群の歯止め：平均 > −2SE
SUBGROUPS = ('B26', 'A25', 'H_vs_D2', 'Red', 'Blue')
MIN_HOLD_ROWS_PER_MATCH = 100.0    # 仕組みの確認(1)：N1の高度保持の差し替え行（N1の全試合の平均）。D2探索の実記録にN1の規則を当てた見込み449行/試合（最小252）の約1/4
MIN_SUPPORT_ALTITUDE_300S_M = 5000.0  # 仕組みの確認(2)：N1のG試合の300秒前後の支援機の高度（試合ごとの中央値の中央値）。W1の実記録では2,237m
VERDICTS = ('stop_N1', 'noninferior', 'superior')


def summarize(values):
    n = len(values)
    mean = st.mean(values)
    se = st.stdev(values) / math.sqrt(n) if n > 1 else 0.0
    if se > 0:
        t = mean / se
    else:
        t = math.inf if mean > 0 else -math.inf if mean < 0 else 0.0
    return dict(n=n, mean=mean, se=se, t=t)


def _finite(x, what, record):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError('non-finite %s: %r' % (what, record))


def _check(r):
    if r['block'] not in ('G', 'H') or r['color'] not in COLORS or r['slot'] not in H_SLOTS:
        raise ValueError('unknown block/color/slot: %r' % (r,))
    _finite(r['score'], 'score', r)
    _finite(r['hit_rate'], 'hit_rate', r)
    if r['block'] == 'G':
        if r['opponent'] not in G_OPPONENTS or r['variant'] not in ('D2', 'N1') or r['slot'] != 'S':
            raise ValueError('G block is s_u x B26/A25 x D2/N1: %r' % (r,))
    else:
        if r['opponent'] != 'D2' or r['variant'] != 'N1':
            raise ValueError('H block is N1 against D2: %r' % (r,))
        _finite(r['opponent_hit_rate'], 'opponent_hit_rate', r)


def unit_table(records, n_units):
    """unitごとの値：M（8値の平均）、K（命中率の差の8値の平均）、部分群の値。揃っていなければ例外。"""
    G, H, seeds = {}, {}, {}
    for r in records:
        _check(r)
        u = r['unit']
        if r['block'] == 'G':
            key = (u, r['opponent'], r['color'], r['variant'])
            if key in G:
                raise ValueError('duplicate G record %r' % (key,))
            G[key] = r
        else:
            key = (u, r['slot'], r['color'])
            if key in H:
                raise ValueError('duplicate H record %r' % (key,))
            H[key] = r
        if seeds.setdefault((u, r['slot']), r['seed']) != r['seed']:
            raise ValueError('one seed per unit and slot: %r' % (r,))
    units = sorted({u for u, _ in seeds})
    if units != list(range(n_units)):
        raise ValueError('need units 0..%d, got %r' % (n_units - 1, units))
    all_seeds = list(seeds.values())
    if len(all_seeds) != 2 * n_units or len(set(all_seeds)) != len(all_seeds):
        raise ValueError('need 2 distinct seeds per unit (s_u for G and H, u_u for H)')
    table = []
    for u in units:
        gd, gk, hv, hk, by_color = {}, {}, {}, {}, {c: [] for c in COLORS}
        for o in G_OPPONENTS:
            for c in COLORS:
                a, b = G.get((u, o, c, 'N1')), G.get((u, o, c, 'D2'))
                if a is None or b is None:
                    raise ValueError('missing G pair: unit %r %s %s' % (u, o, c))
                gd[(o, c)] = a['score'] - b['score']
                gk[(o, c)] = a['hit_rate'] - b['hit_rate']
                by_color[c].append(gd[(o, c)])
        for s in H_SLOTS:
            for c in COLORS:
                r = H.get((u, s, c))
                if r is None:
                    raise ValueError('missing H match: unit %r slot %s %s' % (u, s, c))
                hv[(s, c)] = r['score'] - 0.5
                hk[(s, c)] = r['hit_rate'] - r['opponent_hit_rate']
                by_color[c].append(hv[(s, c)])
        values = list(gd.values()) + list(hv.values())
        table.append(dict(unit=u, M=st.mean(values), K=st.mean(list(gk.values()) + list(hk.values())),
                          sub=dict(B26=st.mean(gd[('B26', c)] for c in COLORS), A25=st.mean(gd[('A25', c)] for c in COLORS),
                                   H_vs_D2=st.mean(hv.values()), Red=st.mean(by_color['Red']), Blue=st.mean(by_color['Blue']))))
    return table


def judge_stage(records, stage, hold_rows_per_N1_match, support_altitude_300s_m):
    """探索（45 unit）・独立追試（60 unit）で同じ式。superior / noninferior / stop_N1。
    hold_rows_per_N1_match：Host検査（n1_verify.check_match）が数えたN1の高度保持の差し替え行（applied）の、N1の全試合（G・H）での平均。
    support_altitude_300s_m：N1のG試合ごとの「290〜310秒の支援機の高度の中央値」の中央値（Host検査の記録から）。"""
    n = UNITS[stage]
    table = unit_table(records, n)
    tq = T_975[n - 1]
    M = summarize([x['M'] for x in table])
    K = summarize([x['K'] for x in table])
    guards = {g: summarize([x['sub'][g] for x in table]) for g in SUBGROUPS}
    guard_ok = {g: (s['mean'] > -GUARD_SE * s['se']) if s['se'] > 0 else s['mean'] >= 0 for g, s in guards.items()}
    _finite(hold_rows_per_N1_match, 'hold_rows_per_N1_match', hold_rows_per_N1_match)
    _finite(support_altitude_300s_m, 'support_altitude_300s_m', support_altitude_300s_m)
    mechanism = hold_rows_per_N1_match >= MIN_HOLD_ROWS_PER_MATCH and support_altitude_300s_m >= MIN_SUPPORT_ALTITUDE_300S_M
    lower = M['mean'] - tq * M['se']
    superior = M['t'] >= tq and mechanism and all(guard_ok.values())
    noninferior = lower >= -MARGIN and mechanism and all(guard_ok.values())
    verdict = 'superior' if superior else 'noninferior' if noninferior else 'stop_N1'
    return dict(stage=stage, units=n, t_critical=tq, margin=MARGIN, M=M, lower_95=lower, K_diagnostic=K,
                hold_rows_per_N1_match=hold_rows_per_N1_match, support_altitude_300s_m=support_altitude_300s_m, mechanism_ok=mechanism,
                guards=guards, guard_ok=guard_ok, superior=superior, noninferior=noninferior, verdict=verdict)


def final_label(exploration_verdict, confirmation_verdict):
    """両段階の弱いほう。探索がstopなら追試は行わない（ここでは呼ばれない）。"""
    for v in (exploration_verdict, confirmation_verdict):
        if v not in VERDICTS:
            raise ValueError(v)
    return VERDICTS[min(VERDICTS.index(exploration_verdict), VERDICTS.index(confirmation_verdict))]
