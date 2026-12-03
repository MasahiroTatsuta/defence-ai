"""G2H の事前固定判定 J2（design.md 4章。探索の初回POSTの前に固定し、以後は閾値・戦数・式を変えない）。stdlibのみ。
比べる組：土台（S3G または L1）と、その守り役に高度12,000m保持を足した候補（G2H または L1H）。組と速攻型の相手（config）は design.md 3章の規則で
V2の結果から決めて実行dirの g2_config.json に固定し、analyze.py が judge_stage へ渡す。

入力は試合記録のlist。1試合が1件：
  dict(block='G'|'H', unit=int, slot='S'|'U', seed=int, opponent=str, color='Red'|'Blue', variant=str,
       score=自軍の得点, hit_rate=自軍の命中率, opponent_hit_rate=相手の命中率)
- Gブロック：unitごとに {土台, 候補} × 相手 × {赤, 青}。相手は速攻型（CONFIG['hunters']）と B26・A25。
  速攻型の相手が2つなら seed s_u（slot 'S'）だけ、1つなら s_u と u_u（slot 'S'・'U'）の2 seed（試合数をそろえる）。B26・A25は s_u だけ。
- Hブロック：候補が土台と対戦（seed s_u、slot 'S'）× {赤, 青}。（候補の得点−0.5）。歯止めだけに使う。
1 unit = 18戦。unitの値 M＝.64×（速攻型での 候補−土台 の平均）＋.36×（B26・A25での 候補−土台 の平均）。
errorや欠損のある試合は入れない。揃っていなければ例外を出し、判定しない。"""
import math
import statistics as st

SLOW = ('B26', 'A25')
COLORS = ('Red', 'Blue')
WEIGHTS = dict(hunters=0.64, slow=0.36)   # 公開の試合の1秒ごとの相手と3秒ごとの相手の割合
UNITS = dict(exploration=30, confirmation=40)
T_975 = {29: 2.0452, 39: 2.0227}   # scipy.stats.t.ppf(0.975, df)：df29=2.045230, df39=2.022691。test_judge.py で独立に照合する
MARGIN = 0.02    # 非劣性の許容幅（得点）。これまでの案と同じ
GUARD_SE = 2.0   # 歯止め：平均 > −2SE
SUBGROUPS = ('hunters', 'B26_A25', 'H_vs_base', 'Red', 'Blue')
MIN_G2_ROWS_PER_MATCH = 40.0      # 仕組みの確認(1)：G2Hの差し替え行（候補の全試合の平均）。土台の守り役で自機MWSが無い行は平均146行（V2の8試合）の約1/4
MIN_GUARD_ALTITUDE_M = 10000.0    # 仕組みの確認(2)：その行の経過180秒以降の守り役の高度の中央値。土台では2,497m
VERDICTS = ('stop_G2', 'noninferior', 'superior')
PAIRS = {'S3G': 'G2H', 'L1': 'L1H'}


def check_config(config):
    if not isinstance(config, dict) or set(config) != {'base', 'cand', 'hunters'}:
        raise ValueError('CONFIG must be dict(base, cand, hunters)')
    if PAIRS.get(config['base']) != config['cand']:
        raise ValueError('base/candidate pair must be S3G/G2H or L1/L1H')
    h = tuple(config['hunters'])
    if h not in (('HS3', 'HK2'), ('HS3',), ('HK2',)):
        raise ValueError('hunters must be HS3 and/or HK2 in that order')
    return dict(base=config['base'], cand=config['cand'], hunters=h, hunter_slots=('S',) if len(h) == 2 else ('S', 'U'))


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


def _check(r, cfg):
    if r['block'] not in ('G', 'H') or r['color'] not in COLORS or r['slot'] not in ('S', 'U'):
        raise ValueError('unknown block/color/slot: %r' % (r,))
    _finite(r['score'], 'score', r)
    _finite(r['hit_rate'], 'hit_rate', r)
    if not 0 <= r['score'] <= 1:
        raise ValueError('score outside [0, 1]: %r' % (r,))
    if r['block'] == 'G':
        if r['variant'] not in (cfg['base'], cfg['cand']):
            raise ValueError('G block variant must be the base or the candidate: %r' % (r,))
        if r['opponent'] in cfg['hunters']:
            if r['slot'] not in cfg['hunter_slots']:
                raise ValueError('hunter slot: %r' % (r,))
        elif r['opponent'] in SLOW:
            if r['slot'] != 'S':
                raise ValueError('B26/A25 use the seed s_u only: %r' % (r,))
        else:
            raise ValueError('unknown G opponent: %r' % (r,))
    else:
        if r['opponent'] != cfg['base'] or r['variant'] != cfg['cand'] or r['slot'] != 'S':
            raise ValueError('H block is the candidate against the base on s_u: %r' % (r,))
        _finite(r['opponent_hit_rate'], 'opponent_hit_rate', r)


def unit_table(records, n_units, config):
    """unitごとの値：M、K（命中率の差、診断）、部分群の値。揃っていなければ例外。"""
    cfg = check_config(config)
    G, H, seeds = {}, {}, {}
    for r in records:
        _check(r, cfg)
        u = r['unit']
        if r['block'] == 'G':
            key = (u, r['opponent'], r['color'], r['slot'], r['variant'])
            if key in G:
                raise ValueError('duplicate G record %r' % (key,))
            G[key] = r
        else:
            key = (u, r['color'])
            if key in H:
                raise ValueError('duplicate H record %r' % (key,))
            H[key] = r
        if seeds.setdefault((u, r['slot']), r['seed']) != r['seed']:
            raise ValueError('one seed per unit and slot: %r' % (r,))
    units = sorted({u for u, _ in seeds})
    if units != list(range(n_units)):
        raise ValueError('need units 0..%d, got %r' % (n_units - 1, units))
    slots = set(cfg['hunter_slots'])
    if {s for _, s in seeds} != slots | {'S'}:
        raise ValueError('seed slots must be %r' % (sorted(slots | {'S'}),))
    all_seeds = list(seeds.values())
    if len(set(all_seeds)) != len(all_seeds):
        raise ValueError('seeds must differ between units and slots')
    expected = n_units * (2 * len(COLORS) * (len(cfg['hunters']) * len(cfg['hunter_slots']) + len(SLOW)) + len(COLORS))
    if len(records) != expected:
        raise ValueError('need %d matches, got %d' % (expected, len(records)))
    table = []
    for u in units:
        hd, sd, kd, by_color = [], [], [], {c: dict(h=[], s=[]) for c in COLORS}
        for o in cfg['hunters'] + SLOW:
            for c in COLORS:
                for s in (cfg['hunter_slots'] if o in cfg['hunters'] else ('S',)):
                    a, b = G.get((u, o, c, s, cfg['cand'])), G.get((u, o, c, s, cfg['base']))
                    if a is None or b is None:
                        raise ValueError('missing G pair: unit %r %s %s %s' % (u, o, c, s))
                    d = a['score'] - b['score']
                    (hd if o in cfg['hunters'] else sd).append(d)
                    by_color[c]['h' if o in cfg['hunters'] else 's'].append(d)
                    kd.append(a['hit_rate'] - b['hit_rate'])
        hv = []
        for c in COLORS:
            r = H.get((u, c))
            if r is None:
                raise ValueError('missing H match: unit %r %s' % (u, c))
            hv.append(r['score'] - 0.5)
        mh, ms = st.mean(hd), st.mean(sd)
        table.append(dict(unit=u, M=WEIGHTS['hunters'] * mh + WEIGHTS['slow'] * ms, K=st.mean(kd),
                          sub=dict(hunters=mh, B26_A25=ms, H_vs_base=st.mean(hv),
                                   **{c: WEIGHTS['hunters'] * st.mean(by_color[c]['h']) + WEIGHTS['slow'] * st.mean(by_color[c]['s']) for c in COLORS})))
    return table


def judge_stage(records, stage, config, g2_rows_per_cand_match, guard_altitude_median_m):
    """探索（30 unit）・独立追試（40 unit）で同じ式。superior / noninferior / stop_G2。
    g2_rows_per_cand_match：Host検査（g2_verify.check_match）が数えたG2Hの差し替え行（applied）の、候補の全試合（G・H）での平均。
    guard_altitude_median_m：その行のうち経過180秒以降の守り役の高度の、候補の全試合をまとめた中央値（m）。"""
    n = UNITS[stage]
    table = unit_table(records, n, config)
    tq = T_975[n - 1]
    M = summarize([x['M'] for x in table])
    K = summarize([x['K'] for x in table])
    guards = {g: summarize([x['sub'][g] for x in table]) for g in SUBGROUPS}
    guard_ok = {g: (s['mean'] > -GUARD_SE * s['se']) if s['se'] > 0 else s['mean'] >= 0 for g, s in guards.items()}
    _finite(g2_rows_per_cand_match, 'g2_rows_per_cand_match', g2_rows_per_cand_match)
    _finite(guard_altitude_median_m, 'guard_altitude_median_m', guard_altitude_median_m)
    mechanism = g2_rows_per_cand_match >= MIN_G2_ROWS_PER_MATCH and guard_altitude_median_m >= MIN_GUARD_ALTITUDE_M
    lower = M['mean'] - tq * M['se']
    superior = M['t'] >= tq and mechanism and all(guard_ok.values())
    noninferior = lower >= -MARGIN and mechanism and all(guard_ok.values())
    verdict = 'superior' if superior else 'noninferior' if noninferior else 'stop_G2'
    return dict(stage=stage, units=n, config=check_config(config), weights=WEIGHTS, t_critical=tq, margin=MARGIN, M=M, lower_95=lower, K_diagnostic=K,
                g2_rows_per_cand_match=g2_rows_per_cand_match, guard_altitude_median_m=guard_altitude_median_m, mechanism_ok=mechanism,
                guards=guards, guard_ok=guard_ok, superior=superior, noninferior=noninferior, verdict=verdict)


def final_label(exploration_verdict, confirmation_verdict):
    """両段階の弱いほう。探索がstopなら追試は行わない（ここでは呼ばれない）。"""
    for v in (exploration_verdict, confirmation_verdict):
        if v not in VERDICTS:
            raise ValueError(v)
    return VERDICTS[min(VERDICTS.index(exploration_verdict), VERDICTS.index(confirmation_verdict))]
