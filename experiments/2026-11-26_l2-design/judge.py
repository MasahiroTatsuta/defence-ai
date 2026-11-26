"""L2の事前固定判定（design.md 5章。探索の初回POSTの前に固定し、以後は閾値・戦数・式を変えない）。stdlibのみ。
L1の judge.py（experiments/2026-11-25_l1-design）と同じ単位・同じMの式で、比べる組だけが変わる：土台Q1と、
L1の守り（守り役を自軍護衛の前方40kmに留める、turnだけ）を試合の時刻 630秒以降だけ使う L2。
仕組みの確認は2つ（両方必要）。どちらもHost検査が合法記録から計算し直した値：
 (1) 差し替えの量：守りが働く試合（L2の試合で、630秒より後まで続き、630秒以降の最初のフレームに弾のある支援機がいる）の、
     L2の差し替え行（applied）の平均が1試合8行以上。守りが働く試合が10試合未満なら不成立。
 (2) 戻り：630秒以降の最初のフレームと、その90秒後以降の最初のフレームの両方に弾のある支援機がいるL2の試合で、
     守りの位置に最も近い弾のある支援機までの距離の縮み（前−後）の中央値が10km以上。該当が10試合未満なら不成立。土台Q1は中央値−29.6km。
切り替え前の一致（両方0が必要。0でなければ実装か計測の誤りなので、判定せず例外を出す）：
 (a) 630秒より前のL2の差し替え行の数。
 (b) Gブロックの同じseed・相手・色のQ1とL2の組で、630秒より前の合法記録の行（input・nn_action・applied_action）が食い違った組の数。
Kは記録するが判定に使わない。

入力は試合記録のlist。1試合が1件：
  dict(block='G'|'H', unit=int, slot='S'|'U', seed=int, opponent='B26'|'A25'|'Q1', color='Red'|'Blue',
       variant='Q1'|'L2', score=自軍の得点, hit_rate=自軍の命中率, opponent_hit_rate=相手の命中率)
- Gブロック（unitごとにseed s_u）：s_u × {B26, A25} × {赤, 青} × {Q1, L2}。同じ相手・同じ色の（L2−Q1）を4組。
- Hブロック（unitごとにseed s_u と u_u）：{s_u, u_u} × {赤, 青}、L2が相手Q1（Q1の提出用ZIPと同一bytes）と対戦。（L2の得点−0.5）を4戦。
1 unit = 12戦。単位の値は上の8つの値の平均。errorや欠損のある試合は入れない。揃っていなければ例外を出し、判定しない。"""
import math
import statistics as st

G_OPPONENTS = ('B26', 'A25')
COLORS = ('Red', 'Blue')
H_SLOTS = ('S', 'U')
UNITS = dict(exploration=45, confirmation=60)
# 両側95%のt臨界値（片側p≤0.025）。scipy.stats.t.ppf(0.975, df)：df44=2.01537, df59=2.00100。test_judge.pyで独立に再計算して照合する
T_975 = {44: 2.0154, 59: 2.0010}
MARGIN = 0.02    # 非劣性の許容幅（得点）。L1・Q1と同じ
GUARD_SE = 2.0   # 部分群の歯止め：平均 > −2SE
SUBGROUPS = ('B26', 'A25', 'H_vs_Q1', 'Red', 'Blue')
SWITCH_TIME_S = 630.0            # L2の切り替え時刻（記録のみ。規則の定数は l2_reference と同じ値）
MIN_ROWS_PER_ACTIVE_GAME = 8.0   # 仕組みの確認(1)。土台の軌跡に当てた見込みは平均27.2行・中央値14行（design.md 2章）
MIN_CLOSING_KM = 10.0            # 仕組みの確認(2)。L1の実測の戻る速さ350m/sで90秒なら約31km、土台Q1は−29.6km
CLOSING_WINDOW_S = 90.0
MIN_GAMES = 10                   # (1)(2)それぞれ、該当する試合がこれ未満なら不成立
VERDICTS = ('stop_L2', 'noninferior', 'superior')
MECHANISM_KEYS = ('rows_per_active_game', 'active_games', 'closing_median_km', 'closing_games',
                  'applied_before_switch', 'pair_mismatch_before_switch')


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


def _count(x, what):
    if isinstance(x, bool) or not isinstance(x, int) or x < 0:
        raise ValueError('invalid count %s: %r' % (what, x))


def _check(r):
    if r['block'] not in ('G', 'H') or r['color'] not in COLORS or r['slot'] not in H_SLOTS:
        raise ValueError('unknown block/color/slot: %r' % (r,))
    _finite(r['score'], 'score', r)
    _finite(r['hit_rate'], 'hit_rate', r)
    if r['block'] == 'G':
        if r['opponent'] not in G_OPPONENTS or r['variant'] not in ('Q1', 'L2') or r['slot'] != 'S':
            raise ValueError('G block is s_u x B26/A25 x Q1/L2: %r' % (r,))
    else:
        if r['opponent'] != 'Q1' or r['variant'] != 'L2':
            raise ValueError('H block is L2 against Q1: %r' % (r,))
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
                a, b = G.get((u, o, c, 'L2')), G.get((u, o, c, 'Q1'))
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
                                   H_vs_Q1=st.mean(hv.values()), Red=st.mean(by_color['Red']), Blue=st.mean(by_color['Blue']))))
    return table


def mechanism_check(mechanism):
    """仕組みの確認(1)(2)と切り替え前の一致。一致が0でなければ例外（判定しない）。"""
    if not isinstance(mechanism, dict) or set(mechanism) != set(MECHANISM_KEYS):
        raise ValueError('mechanism needs exactly %r' % (MECHANISM_KEYS,))
    for k in ('active_games', 'closing_games', 'applied_before_switch', 'pair_mismatch_before_switch'):
        _count(mechanism[k], k)
    if mechanism['applied_before_switch'] or mechanism['pair_mismatch_before_switch']:
        raise ValueError('L2 differs from Q1 before the switch time: %r' % (mechanism,))
    rows_ok = False
    if mechanism['active_games'] >= MIN_GAMES:
        _finite(mechanism['rows_per_active_game'], 'rows_per_active_game', mechanism)
        rows_ok = mechanism['rows_per_active_game'] >= MIN_ROWS_PER_ACTIVE_GAME
    elif mechanism['rows_per_active_game'] is not None:
        _finite(mechanism['rows_per_active_game'], 'rows_per_active_game', mechanism)
    closing_ok = False
    if mechanism['closing_games'] >= MIN_GAMES:
        _finite(mechanism['closing_median_km'], 'closing_median_km', mechanism)
        closing_ok = mechanism['closing_median_km'] >= MIN_CLOSING_KM
    elif mechanism['closing_median_km'] is not None:
        _finite(mechanism['closing_median_km'], 'closing_median_km', mechanism)
    return rows_ok, closing_ok


def judge_stage(records, stage, mechanism):
    """探索（45 unit）・独立追試（60 unit）で同じ式。superior / noninferior / stop_L2。
    mechanism：Host検査（l2_verify）が合法記録から数えた dict（MECHANISM_KEYS）。"""
    n = UNITS[stage]
    table = unit_table(records, n)
    rows_ok, closing_ok = mechanism_check(mechanism)
    tq = T_975[n - 1]
    M = summarize([x['M'] for x in table])
    K = summarize([x['K'] for x in table])
    guards = {g: summarize([x['sub'][g] for x in table]) for g in SUBGROUPS}
    guard_ok = {g: (s['mean'] > -GUARD_SE * s['se']) if s['se'] > 0 else s['mean'] >= 0 for g, s in guards.items()}
    mech = rows_ok and closing_ok
    lower = M['mean'] - tq * M['se']
    superior = M['t'] >= tq and mech and all(guard_ok.values())
    noninferior = lower >= -MARGIN and mech and all(guard_ok.values())
    verdict = 'superior' if superior else 'noninferior' if noninferior else 'stop_L2'
    return dict(stage=stage, units=n, t_critical=tq, margin=MARGIN, switch_time_s=SWITCH_TIME_S, M=M, lower_95=lower, K_diagnostic=K,
                mechanism=dict(mechanism), mechanism_rows_ok=rows_ok, mechanism_closing_ok=closing_ok, mechanism_ok=mech,
                guards=guards, guard_ok=guard_ok, superior=superior, noninferior=noninferior, verdict=verdict)


def final_label(exploration_verdict, confirmation_verdict):
    """両段階の弱いほう。探索がstopなら追試は行わない（ここでは呼ばれない）。"""
    for v in (exploration_verdict, confirmation_verdict):
        if v not in VERDICTS:
            raise ValueError(v)
    return VERDICTS[min(VERDICTS.index(exploration_verdict), VERDICTS.index(confirmation_verdict))]
