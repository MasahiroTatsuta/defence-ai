"""LCD の事前固定判定 J3（design.md 3章。探索の初回POSTの前に固定し、以後は閾値・戦数・式を変えない）。stdlibのみ。
LCR の判定 J3（experiments/2026-12-11_lcr-design/judge.py）と同じ式・同じ土台で、候補と仕組みの確認（遅れの確認を1つ足した4つ）だけを替えたもの。
比べる組：土台 LC（提出ZIP learnerr0_lc_v120_20261210_experimental.zip、実ZIP7合格）と、候補 LCD（LCR＋上昇の遅れ：LCR の HR(a)〈突破役の高度12,000m保持〉を、
その機体の引き金の時刻＋60秒以降の行だけに当てる。HR(b)・HG は LCR と同じ。experiments/2026-12-13_lcd-source）。

入力は試合記録のlist。1試合が1件：
  dict(block='G'|'H', unit=int, seed=int, opponent=str, color='Red'|'Blue', variant=str,
       score=自軍の得点, hit_rate=自軍の命中率, opponent_hit_rate=相手の命中率)
- Gブロック：unitごとに {LC, LCD} × {HS3, HK2, BMR, B26, A25} × {赤, 青}（seed s_u）。
  HS3・HK2＝V2の速攻型の相手（S3の提出ZIPとその突破役2機版）、BMR＝配布BenchMarkの args.json を Random にした1秒ごとの相手（V1・V3と同じbytes）、
  B26・A25＝3秒ごとの学習Agent。
- Hブロック：LCDがLCと対戦（seed s_u）× {赤, 青}。（LCDの得点−0.5）。歯止めだけに使う。
1 unit = 22戦。unitの値 M＝.32×（HS3・HK2での LCD−LC の平均）＋.32×（BMRでの平均）＋.36×（B26・A25での平均）。
重みの根拠：公開の試合は1秒ごとの相手が約.64、3秒ごとが約.36。1秒ごとの分を、試合の型（勝率の水準・護衛が落ちる時刻）が公開と合う速攻型（V2）と、
公開に出した5腕の順位がいちばん近いBMR（調査D：experiments/2026-12-04_public-local-calibration/result.md）に半分ずつ配る（診断Aの提案と同じ）。
errorや欠損のある試合は入れない。揃っていなければ例外を出し、判定しない。"""
import math
import statistics as st

BASE = 'LC'
CAND = 'LCD'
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
# 仕組みの確認（design.md 3章。4つとも満たすこと）。値は Host の全行再計算（lcd_verify の HR の段）の集計から analyze.py が作る
MIN_HUNTER_GATE_RATE = 0.60   # (a) GブロックのLCDの速攻型（HS3・HK2）の試合のうち、HR(a)（突破役の高度保持、hr_hold の applied）が1行以上当たった試合の割合。
                               # LCR の実測：探索 .908・追試 .844。LCR の実記録280試合では、HR(a) が当たった試合はどれも引き金＋60秒以降にも当たっていた（遅れの後も .871）
MIN_HOLD_ROWS_PER_GATED = 30.0   # (b) HR(a) が1行以上当たったGブロックのLCDの試合（5相手）で、HR(a) の行の1試合平均。LCR の実測 探索 97.7・追試 99.8行、遅れの後の行だけでは 86.0行（LCR の実記録280試合）
MIN_STRIKER_ALTITUDE_M = 9000.0   # (c) その行のうち、その機体の引き金の時刻＋240秒（遅れ60秒＋LCR と同じ180秒）以降の行の自機（突破役）の高度の中央値（m）。
                                  # LCR の実測（＋180秒）11,792m、LCD の写し（＋240秒、軌跡は LCR のまま）11,792m
MIN_DELAY_ROWS_PER_GATED = 5.0   # (d) 遅れの行（hr_hold の reason 'climb delay'）が1行以上あるか HR(a) が1行以上当たったGブロックのLCDの試合で、遅れの行の1試合平均。
                                 # LCR の実記録（探索・追試の G の LCR 700試合）に遅れを当てると 12.9行（遅れの行は1機あたり最大60行）
VERDICTS = ('stop_LCD', 'noninferior', 'superior')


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
            raise ValueError('G block variant must be LC or LCD: %r' % (r,))
        if r['opponent'] not in OPPONENTS:
            raise ValueError('unknown G opponent: %r' % (r,))
    else:
        if r['opponent'] != BASE or r['variant'] != CAND:
            raise ValueError('H block is LCD against LC: %r' % (r,))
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


def mechanism_check(mechanism):
    """仕組みの確認：dict(hunter_gate_rate, hold_rows_per_gated, striker_altitude_median_m, delay_rows_per_gated) の4つがそれぞれ下限以上か。
    値が欠ける・非有限なら例外（判定しない）。striker_altitude_median_m は、該当する行が無ければ None（満たさない扱い）。"""
    if set(mechanism) != {'hunter_gate_rate', 'hold_rows_per_gated', 'striker_altitude_median_m', 'delay_rows_per_gated'}:
        raise ValueError('mechanism keys: %r' % (sorted(mechanism),))
    _finite(mechanism['hunter_gate_rate'], 'hunter_gate_rate', mechanism)
    _finite(mechanism['hold_rows_per_gated'], 'hold_rows_per_gated', mechanism)
    _finite(mechanism['delay_rows_per_gated'], 'delay_rows_per_gated', mechanism)
    if not 0 <= mechanism['hunter_gate_rate'] <= 1:
        raise ValueError('gate rate outside [0, 1]: %r' % (mechanism,))
    altitude = mechanism['striker_altitude_median_m']
    if altitude is not None:
        _finite(altitude, 'striker_altitude_median_m', mechanism)
    return dict(gate=mechanism['hunter_gate_rate'] >= MIN_HUNTER_GATE_RATE,
                rows=mechanism['hold_rows_per_gated'] >= MIN_HOLD_ROWS_PER_GATED,
                altitude=altitude is not None and altitude >= MIN_STRIKER_ALTITUDE_M,
                delay=mechanism['delay_rows_per_gated'] >= MIN_DELAY_ROWS_PER_GATED)


def judge_stage(records, stage, mechanism):
    """探索（30 unit）・独立追試（40 unit）で同じ式。superior / noninferior / stop_LCD。
    mechanism：Host検査（lcd_verify.check_match の HR の段）の集計から作った仕組みの確認の4つの値（mechanism_check の説明）。"""
    n = UNITS[stage]
    table = unit_table(records, n)
    tq = T_975[n - 1]
    M = summarize([x['M'] for x in table])
    K = summarize([x['K'] for x in table])
    guards = {g: summarize([x['sub'][g] for x in table]) for g in SUBGROUPS}
    guard_ok = {g: (s['mean'] > -GUARD_SE * s['se']) if s['se'] > 0 else s['mean'] >= 0 for g, s in guards.items()}
    parts = mechanism_check(mechanism)
    mechanism_ok = all(parts.values())
    lower = M['mean'] - tq * M['se']
    superior = M['t'] >= tq and mechanism_ok and all(guard_ok.values())
    noninferior = lower >= -MARGIN and mechanism_ok and all(guard_ok.values())
    verdict = 'superior' if superior else 'noninferior' if noninferior else 'stop_LCD'
    return dict(stage=stage, units=n, base=BASE, cand=CAND, opponents=OPPONENTS, weights=WEIGHTS, t_critical=tq, margin=MARGIN, M=M, lower_95=lower,
                K_diagnostic=K, mechanism=dict(mechanism), mechanism_parts=parts, mechanism_ok=mechanism_ok,
                guards=guards, guard_ok=guard_ok, superior=superior, noninferior=noninferior, verdict=verdict)


def final_label(exploration_verdict, confirmation_verdict):
    """両段階の弱いほう。探索がstopなら追試は行わない（ここでは呼ばれない）。"""
    for v in (exploration_verdict, confirmation_verdict):
        if v not in VERDICTS:
            raise ValueError(v)
    return VERDICTS[min(VERDICTS.index(exploration_verdict), VERDICTS.index(confirmation_verdict))]
