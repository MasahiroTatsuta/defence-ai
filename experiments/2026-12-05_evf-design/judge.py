"""EVF の事前固定判定 J3（design.md 3章。探索の初回POSTの前に固定し、以後は閾値・戦数・式を変えない）。stdlibのみ。
EVL・E2Lの判定 J3（experiments/2026-12-05_ev1-design/judge.py・experiments/2026-12-05_e2-design/judge.py）と同じ式で、比べる組と仕組みの確認だけを替えたもの。
比べる組（design.md 2章、EVL探索の判定で決める）：PAIRS の2つのどちらか。
- 土台 EVL（L2＋EV1、experiments/2026-12-05_ev1-source の候補ZIP）と、候補 EVF（EVL＋EVF）。
- 土台 L2（提出ZIP、公開の①）と、候補 LF（L2＋EVF、EV1なし）。
EVF：自機MWSが作動している間、回避の向きを1秒ごとの control で決め直す（deploy の回避の式を、最新の自機MWSの航跡で毎秒計算する、
experiments/2026-12-05_evf-source）。

入力は試合記録のlist。1試合が1件：
  dict(block='G'|'H', unit=int, seed=int, opponent=str, color='Red'|'Blue', variant=str,
       score=自軍の得点, hit_rate=自軍の命中率, opponent_hit_rate=相手の命中率)
- Gブロック：unitごとに {土台, 候補} × {HS3, HK2, BMR, B26, A25} × {赤, 青}（seed s_u）。
  HS3・HK2＝V2の速攻型の相手（S3の提出ZIPとその突破役2機版）、BMR＝配布BenchMarkの args.json を Random にした1秒ごとの相手（V1・V3と同じbytes）、
  B26・A25＝3秒ごとの学習Agent。
- Hブロック：候補が土台と対戦（seed s_u）× {赤, 青}。（候補の得点−0.5）。歯止めだけに使う。
1 unit = 22戦。unitの値 M＝.32×（HS3・HK2での 候補−土台 の平均）＋.32×（BMRでの平均）＋.36×（B26・A25での平均）。
重みの根拠：公開の試合は1秒ごとの相手が約.64、3秒ごとが約.36。1秒ごとの分を、試合の型（勝率の水準・護衛が落ちる時刻）が公開と合う速攻型（V2）と、
公開に出した5腕の順位がいちばん近いBMR（調査D：experiments/2026-12-04_public-local-calibration/result.md）に半分ずつ配る（診断Aの提案と同じ）。
errorや欠損のある試合は入れない。揃っていなければ例外を出し、判定しない。"""
import math
import statistics as st

PAIRS = (('EVL', 'EVF'), ('L2', 'LF'))   # (土台, 候補)。どちらを使うかは design.md 2章の規則（EVL探索の判定）で決める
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
MIN_EARLY_PER_MATCH = 1.0   # 仕組みの確認：Gブロックの候補の全試合（5相手）で、早まった行（自機MWSがあり、その機体の直前の deploy は自機MWSなし、deploy と違う時刻の control で向きを変えた行）の1試合平均。見込みは約4〜8（design.md 3章）
VERDICTS = ('stop_EVF', 'noninferior', 'superior')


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


def _pair(pair):
    if tuple(pair) not in PAIRS:
        raise ValueError('unknown pair: %r' % (pair,))
    return tuple(pair)


def _check(r, base, cand):
    if r['block'] not in ('G', 'H') or r['color'] not in COLORS:
        raise ValueError('unknown block/color: %r' % (r,))
    _finite(r['score'], 'score', r)
    _finite(r['hit_rate'], 'hit_rate', r)
    if not 0 <= r['score'] <= 1:
        raise ValueError('score outside [0, 1]: %r' % (r,))
    if r['block'] == 'G':
        if r['variant'] not in (base, cand):
            raise ValueError('G block variant must be the base or the candidate: %r' % (r,))
        if r['opponent'] not in OPPONENTS:
            raise ValueError('unknown G opponent: %r' % (r,))
    else:
        if r['opponent'] != base or r['variant'] != cand:
            raise ValueError('H block is the candidate against the base: %r' % (r,))
        _finite(r['opponent_hit_rate'], 'opponent_hit_rate', r)


def _group(o):
    return 'h' if o in HUNTERS else 'b' if o in ONE_SECOND else 's'


def unit_table(records, n_units, pair):
    """unitごとの値：M、K（命中率の差、診断）、部分群の値。揃っていなければ例外。"""
    base, cand = _pair(pair)
    G, H, seeds = {}, {}, {}
    for r in records:
        _check(r, base, cand)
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
                a, b = G.get((u, o, c, cand)), G.get((u, o, c, base))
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


def judge_stage(records, stage, early_per_match, pair):
    """探索（30 unit）・独立追試（40 unit）で同じ式。superior / noninferior / stop_EVF。
    early_per_match：Host検査（s1_check の EVF の検査）が数えた「初動が早まった control の行」の、GブロックのEVFの全試合での平均。"""
    n = UNITS[stage]
    base, cand = _pair(pair)
    table = unit_table(records, n, pair)
    tq = T_975[n - 1]
    M = summarize([x['M'] for x in table])
    K = summarize([x['K'] for x in table])
    guards = {g: summarize([x['sub'][g] for x in table]) for g in SUBGROUPS}
    guard_ok = {g: (s['mean'] > -GUARD_SE * s['se']) if s['se'] > 0 else s['mean'] >= 0 for g, s in guards.items()}
    _finite(early_per_match, 'early_per_match', early_per_match)
    mechanism = early_per_match >= MIN_EARLY_PER_MATCH
    lower = M['mean'] - tq * M['se']
    superior = M['t'] >= tq and mechanism and all(guard_ok.values())
    noninferior = lower >= -MARGIN and mechanism and all(guard_ok.values())
    verdict = 'superior' if superior else 'noninferior' if noninferior else 'stop_EVF'
    return dict(stage=stage, units=n, base=base, cand=cand, opponents=OPPONENTS, weights=WEIGHTS, t_critical=tq, margin=MARGIN, M=M, lower_95=lower,
                K_diagnostic=K, early_per_match=early_per_match, mechanism_ok=mechanism,
                guards=guards, guard_ok=guard_ok, superior=superior, noninferior=noninferior, verdict=verdict)


def final_label(exploration_verdict, confirmation_verdict):
    """両段階の弱いほう。探索がstopなら追試は行わない（ここでは呼ばれない）。"""
    for v in (exploration_verdict, confirmation_verdict):
        if v not in VERDICTS:
            raise ValueError(v)
    return VERDICTS[min(VERDICTS.index(exploration_verdict), VERDICTS.index(confirmation_verdict))]
