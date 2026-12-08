"""LC の事前固定判定 J3（lc-design design.md 4章・run.md。探索の初回POSTの前に固定し、以後は閾値・戦数・式を変えない）。stdlibのみ。
RCL の判定 J3（experiments/2026-12-06_rc-design/judge.py）と同じ式で、比べる組と仕組みの確認だけを替えたもの。
比べる組：土台 L2（提出ZIP、実ZIP7合格、公開の①）と、候補 LC（L2＋E2・EVF・PD・RC、experiments/2026-12-06_lc-source の候補ZIP）。
仕組みの確認：GブロックのLCの全試合で、選んだ4因子のそれぞれが、各因子の探索の先頭jobの関門と同じ基準以上（design.md 2章の表）：
  E2が当たった行（e2_verify の e2_applied）20行/試合、EVFの早まった行（evf_verify の early_applied）1.0行/試合、
  PDが当たった行（pd_verify の pd_applied）5行/試合、RCが当たった行（rc_verify の rc_applied）10行/試合。

入力は試合記録のlist。1試合が1件：
  dict(block='G'|'H', unit=int, seed=int, opponent=str, color='Red'|'Blue', variant=str,
       score=自軍の得点, hit_rate=自軍の命中率, opponent_hit_rate=相手の命中率)
- Gブロック：unitごとに {L2, LC} × {HS3, HK2, BMR, B26, A25} × {赤, 青}（seed s_u）。
- Hブロック：LCがL2と対戦（seed s_u）× {赤, 青}。（LCの得点−0.5）。歯止めだけに使う。
1 unit = 22戦。unitの値 M＝.32×（HS3・HK2での LC−L2 の平均）＋.32×（BMRでの平均）＋.36×（B26・A25での平均）（重みの根拠は RCL の判定と同じ）。
errorや欠損のある試合は入れない。揃っていなければ例外を出し、判定しない。"""
import math
import statistics as st

BASE = 'L2'
CAND = 'LC'
HUNTERS = ('HS3', 'HK2')
ONE_SECOND = ('BMR',)
SLOW = ('B26', 'A25')
OPPONENTS = HUNTERS + ONE_SECOND + SLOW
COLORS = ('Red', 'Blue')
WEIGHTS = dict(hunters=0.32, bmr=0.32, slow=0.36)
UNITS = dict(exploration=30, confirmation=40)   # G2（J2）・T1（J3）と同じ
T_975 = {29: 2.0452, 39: 2.0227}   # scipy.stats.t.ppf(0.975, df)：df29=2.045230、df39=2.022691（J2・J3と同じ）。test_judge.py で独立に照合する
MARGIN = 0.02    # 非劣性の許容幅（得点）。これまでの案と同じ
GUARD_SE = 2.0   # 歯止め：平均 > −2SE
SUBGROUPS = ('hunters', 'BMR', 'B26_A25', 'H_vs_base', 'Red', 'Blue')
MIN_ROWS_PER_MATCH = dict(E2=20.0, EVF=1.0, PD=5.0, RC=10.0)   # 仕組みの確認（上の説明）。見込みは E2 85・EVF 5.9・PD 13.8・RC 22.8 行/試合（lc-source verify_checks.json、NN の行動が続くと仮定した写し）
VERDICTS = ('stop_LC', 'noninferior', 'superior')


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
    if r['block'] not in ('G', 'H') or r['color'] not in COLORS:
        raise ValueError('unknown block/color: %r' % (r,))
    _finite(r['score'], 'score', r)
    _finite(r['hit_rate'], 'hit_rate', r)
    if not 0 <= r['score'] <= 1:
        raise ValueError('score outside [0, 1]: %r' % (r,))
    if r['block'] == 'G':
        if r['variant'] not in (BASE, CAND):
            raise ValueError('G block variant must be L2 or LC: %r' % (r,))
        if r['opponent'] not in OPPONENTS:
            raise ValueError('unknown G opponent: %r' % (r,))
    else:
        if r['opponent'] != BASE or r['variant'] != CAND:
            raise ValueError('H block is LC against L2: %r' % (r,))
        _finite(r['opponent_hit_rate'], 'opponent_hit_rate', r)


def _group(o):
    return 'h' if o in HUNTERS else 'b' if o in ONE_SECOND else 's'


def unit_table(records, n_units):
    """unitごとの値：M、K（命中率の差、診断）、部分群の値。揃っていなければ例外。"""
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
            key = (u, r['color'])
            if key in H:
                raise ValueError('duplicate H record %r' % (key,))
            H[key] = r
        if seeds.setdefault(u, r['seed']) != r['seed']:
            raise ValueError('one seed per unit: %r' % (r,))
    units = sorted(seeds)
    if units != list(range(n_units)):
        raise ValueError('need units 0..%d, got %r' % (n_units - 1, units))
    if len(set(seeds.values())) != len(seeds):
        raise ValueError('seeds must differ between units')
    expected = n_units * (2 * len(COLORS) * len(OPPONENTS) + len(COLORS))
    if len(records) != expected:
        raise ValueError('need %d matches, got %d' % (expected, len(records)))
    table = []
    for u in units:
        d = dict(h=[], b=[], s=[]);kd = [];by_color = {c: dict(h=[], b=[], s=[]) for c in COLORS}
        for o in OPPONENTS:
            for c in COLORS:
                a, b = G.get((u, o, c, CAND)), G.get((u, o, c, BASE))
                if a is None or b is None:
                    raise ValueError('missing G pair: unit %r %s %s' % (u, o, c))
                x = a['score'] - b['score']
                d[_group(o)].append(x)
                by_color[c][_group(o)].append(x)
                kd.append(a['hit_rate'] - b['hit_rate'])
        hv = []
        for c in COLORS:
            r = H.get((u, c))
            if r is None:
                raise ValueError('missing H match: unit %r %s' % (u, c))
            hv.append(r['score'] - 0.5)
        mh, mb, ms = st.mean(d['h']), st.mean(d['b']), st.mean(d['s'])

        def m_of(h, b, s):
            return WEIGHTS['hunters'] * h + WEIGHTS['bmr'] * b + WEIGHTS['slow'] * s
        table.append(dict(unit=u, M=m_of(mh, mb, ms), K=st.mean(kd),
                          sub=dict(hunters=mh, BMR=mb, B26_A25=ms, H_vs_base=st.mean(hv),
                                   **{c: m_of(st.mean(by_color[c]['h']), st.mean(by_color[c]['b']), st.mean(by_color[c]['s'])) for c in COLORS})))
    return table


def judge_stage(records, stage, rows_per_match):
    """探索（30 unit）・独立追試（40 unit）で同じ式。superior / noninferior / stop_LC。
    rows_per_match：dict(E2=, EVF=, PD=, RC=)。Host検査（lc_verify・evf_verify）が数えた各因子の行の、GブロックのLCの全試合での1試合平均。"""
    n = UNITS[stage]
    table = unit_table(records, n)
    tq = T_975[n - 1]
    M = summarize([x['M'] for x in table])
    K = summarize([x['K'] for x in table])
    guards = {g: summarize([x['sub'][g] for x in table]) for g in SUBGROUPS}
    guard_ok = {g: (s['mean'] > -GUARD_SE * s['se']) if s['se'] > 0 else s['mean'] >= 0 for g, s in guards.items()}
    if not isinstance(rows_per_match, dict) or set(rows_per_match) != set(MIN_ROWS_PER_MATCH):
        raise ValueError('rows_per_match needs exactly %r: %r' % (sorted(MIN_ROWS_PER_MATCH), rows_per_match))
    for f, v in rows_per_match.items():
        _finite(v, f + '_rows_per_match', rows_per_match)
    mechanism_by_factor = {f: rows_per_match[f] >= MIN_ROWS_PER_MATCH[f] for f in MIN_ROWS_PER_MATCH}
    mechanism = all(mechanism_by_factor.values())
    lower = M['mean'] - tq * M['se']
    superior = M['t'] >= tq and mechanism and all(guard_ok.values())
    noninferior = lower >= -MARGIN and mechanism and all(guard_ok.values())
    verdict = 'superior' if superior else 'noninferior' if noninferior else 'stop_LC'
    return dict(stage=stage, units=n, base=BASE, cand=CAND, opponents=OPPONENTS, weights=WEIGHTS, t_critical=tq, margin=MARGIN, M=M, lower_95=lower,
                K_diagnostic=K, rows_per_match=dict(rows_per_match), mechanism_by_factor=mechanism_by_factor, mechanism_ok=mechanism,
                guards=guards, guard_ok=guard_ok, superior=superior, noninferior=noninferior, verdict=verdict)


def final_label(exploration_verdict, confirmation_verdict):
    """両段階の弱いほう。探索がstopなら追試は行わない（ここでは呼ばれない）。"""
    for v in (exploration_verdict, confirmation_verdict):
        if v not in VERDICTS:
            raise ValueError(v)
    return VERDICTS[min(VERDICTS.index(exploration_verdict), VERDICTS.index(confirmation_verdict))]
