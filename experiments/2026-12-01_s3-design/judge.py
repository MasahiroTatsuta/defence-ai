"""S3の事前固定判定（design.md 5章。探索の初回POSTの前に固定し、以後は閾値・戦数・式を変えない）。stdlibのみ。
Q2の judge.py（experiments/2026-11-30_q2-design）と同じ単位・同じMの式で、比べる組だけが変わる：土台Q2と、Q2に「高く速い突破役」
（突破役の介入中のpitchを高度12,000m保持に、相手護衛へ撃てる距離を自機の高度10,000m以上なら60km）を足したS3。
仕組みの確認は2つ：(1) S3の高度保持の差し替え行（Host検査 s3_verify が数えた applied 行）が1試合あたり40行以上、
(2) その行のうち試合の経過180秒以降の突破役の高度の中央値（S3の全試合をまとめた中央値）が10,000m以上。Kは記録するが判定に使わない。

入力は試合記録のlist。1試合が1件：
  dict(block='G'|'H', unit=int, slot='S'|'U', seed=int, opponent='B26'|'A25'|'Q2', color='Red'|'Blue',
       variant='Q2'|'S3', score=自軍の得点, hit_rate=自軍の命中率, opponent_hit_rate=相手の命中率)
- Gブロック（unitごとにseed s_u）：s_u × {B26, A25} × {赤, 青} × {Q2, S3}。同じ相手・同じ色の（S3−Q2）を4組。
- Hブロック（unitごとにseed s_u と u_u）：{s_u, u_u} × {赤, 青}、S3が相手Q2（Q2の提出用ZIPと同一bytes）と対戦。（S3の得点−0.5）を4戦。
1 unit = 12戦。単位の値は上の8つの値の平均。errorや欠損のある試合は入れない。揃っていなければ例外を出し、判定しない。"""
import math
import statistics as st

G_OPPONENTS = ('B26', 'A25')
COLORS = ('Red', 'Blue')
H_SLOTS = ('S', 'U')
UNITS = dict(exploration=45, confirmation=60)
# 両側95%のt臨界値（片側p≤0.025）。scipy.stats.t.ppf(0.975, df)：df44=2.01537, df59=2.00100。test_judge.pyで独立に再計算して照合する
T_975 = {44: 2.0154, 59: 2.0010}
MARGIN = 0.02    # 非劣性の許容幅（得点）。Q1・L2・E1・Q2と同じ
GUARD_SE = 2.0   # 部分群の歯止め：平均 > −2SE
SUBGROUPS = ('B26', 'A25', 'H_vs_Q2', 'Red', 'Blue')
MIN_S3_ROWS_PER_MATCH = 40.0   # 仕組みの確認(1)：S3の高度保持の差し替え行（S3の全試合の平均）。Q2の実記録360試合で突破役がS1の介入中の行は平均170〜184行/試合（最小75）の約1/4
MIN_STRIKER_ALTITUDE_M = 10000.0   # 仕組みの確認(2)：その行の経過180秒以降の突破役の高度の中央値。Q2では2,235m、S2の12km腕は11,793m
VERDICTS = ('stop_S3', 'noninferior', 'superior')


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
        if r['opponent'] not in G_OPPONENTS or r['variant'] not in ('Q2', 'S3') or r['slot'] != 'S':
            raise ValueError('G block is s_u x B26/A25 x Q2/S3: %r' % (r,))
    else:
        if r['opponent'] != 'Q2' or r['variant'] != 'S3':
            raise ValueError('H block is S3 against Q2: %r' % (r,))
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
                a, b = G.get((u, o, c, 'S3')), G.get((u, o, c, 'Q2'))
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
                                   H_vs_Q2=st.mean(hv.values()), Red=st.mean(by_color['Red']), Blue=st.mean(by_color['Blue']))))
    return table


def judge_stage(records, stage, s3_rows_per_S3_match, striker_altitude_median_m):
    """探索（45 unit）・独立追試（60 unit）で同じ式。superior / noninferior / stop_S3。
    s3_rows_per_S3_match：Host検査（s3_verify.check_match）が数えたS3の高度保持の差し替え行（applied）の、S3の全試合（G・H）での平均。
    striker_altitude_median_m：その行のうち経過180秒以降の自機（突破役）の高度の、S3の全試合をまとめた中央値（m）。"""
    n = UNITS[stage]
    table = unit_table(records, n)
    tq = T_975[n - 1]
    M = summarize([x['M'] for x in table])
    K = summarize([x['K'] for x in table])
    guards = {g: summarize([x['sub'][g] for x in table]) for g in SUBGROUPS}
    guard_ok = {g: (s['mean'] > -GUARD_SE * s['se']) if s['se'] > 0 else s['mean'] >= 0 for g, s in guards.items()}
    _finite(s3_rows_per_S3_match, 's3_rows_per_S3_match', s3_rows_per_S3_match)
    _finite(striker_altitude_median_m, 'striker_altitude_median_m', striker_altitude_median_m)
    mechanism = s3_rows_per_S3_match >= MIN_S3_ROWS_PER_MATCH and striker_altitude_median_m >= MIN_STRIKER_ALTITUDE_M
    lower = M['mean'] - tq * M['se']
    superior = M['t'] >= tq and mechanism and all(guard_ok.values())
    noninferior = lower >= -MARGIN and mechanism and all(guard_ok.values())
    verdict = 'superior' if superior else 'noninferior' if noninferior else 'stop_S3'
    return dict(stage=stage, units=n, t_critical=tq, margin=MARGIN, M=M, lower_95=lower, K_diagnostic=K,
                s3_rows_per_S3_match=s3_rows_per_S3_match, striker_altitude_median_m=striker_altitude_median_m, mechanism_ok=mechanism,
                guards=guards, guard_ok=guard_ok, superior=superior, noninferior=noninferior, verdict=verdict)


def final_label(exploration_verdict, confirmation_verdict):
    """両段階の弱いほう。探索がstopなら追試は行わない（ここでは呼ばれない）。"""
    for v in (exploration_verdict, confirmation_verdict):
        if v not in VERDICTS:
            raise ValueError(v)
    return VERDICTS[min(VERDICTS.index(exploration_verdict), VERDICTS.index(confirmation_verdict))]
