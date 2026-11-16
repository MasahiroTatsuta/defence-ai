"""S2の事前固定判定（design.md 3-3・3-4、2026-11-16に初回POST前へ固定）。stdlibのみ。

入力は試合記録のlist。1試合が1件：
  dict(block='G'|'H', job=int, seed=int, opponent='B26'|'A25'|'S1a', color='Red'|'Blue',
       variant='S1a'|'S2a'|'S2b'|'S2c'|'S2d', score=自軍の得点)
- Gブロック：同seed・同相手・同色で S1a と各腕を対にする（相手はB26/A25）。単位はjob。
- Hブロック：各腕が相手S1a（提出用ZIPの同一bytes）と赤青で対戦。単位はseed。
errorや欠損のある試合は入れない。揃っていなければ例外を出し、判定しない。
閾値・戦数・式は変えない。"""
import math
import statistics as st

ARMS = ('S2a', 'S2b', 'S2c', 'S2d')
G_OPPONENTS = ('B26', 'A25')
COLORS = ('Red', 'Blue')
# 片側t分布の臨界値（scipy.stats.t.ppfで確認：df39 p.025/4=2.6189 / p.025/3=2.5017 / p.0125=2.3313 / p.025=2.0227、df19 p.005=2.8609、df89 p.025=1.9870、df44 p.025=2.0154）
# 探索のH：Holm補正（tの大きい順に p<=.025/4、.025/3、.025/2、.025）。腕がk個なら後ろのk個を使う
T_EXPLORE_H_HOLM = (2.619, 2.502, 2.331, 2.023)
T_EXPLORE_G_PATH_B = 2.861
T_CONFIRM_H = 1.987
T_CONFIRM_G = 2.015
EXPLORE_JOBS, EXPLORE_H_SEEDS = 20, 40
CONFIRM_JOBS, CONFIRM_H_SEEDS = 45, 90


def summarize(values):
    n = len(values)
    mean = st.mean(values)
    se = st.stdev(values) / math.sqrt(n) if n > 1 else 0.0
    if se > 0:
        t = mean / se
    else:
        t = math.inf if mean > 0 else -math.inf if mean < 0 else 0.0
    return dict(n=n, mean=mean, se=se, t=t)


def _check(record):
    if record['block'] not in ('G', 'H') or record['color'] not in COLORS:
        raise ValueError('unknown block or color: %r' % (record,))
    score = record['score']
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
        raise ValueError('non-finite score: %r' % (record,))


def g_units(records, arm, n_jobs, opponents=G_OPPONENTS, colors=COLORS):
    """job単位：同seed・同相手・同色の（腕−S1a）を、指定した相手×色で平均する。"""
    score, seed_of_job = {}, {}
    for r in records:
        _check(r)
        if r['block'] != 'G' or r['variant'] not in (arm, 'S1a'):
            continue
        if r['opponent'] not in G_OPPONENTS:
            raise ValueError('G block opponent must be B26/A25: %r' % (r,))
        if seed_of_job.setdefault(r['job'], r['seed']) != r['seed']:
            raise ValueError('G block uses one seed per job: %r' % (r,))
        key = (r['job'], r['opponent'], r['color'], r['variant'])
        if key in score:
            raise ValueError('duplicate G record: %r' % (key,))
        score[key] = r['score']
    jobs = sorted(seed_of_job)
    if len(jobs) != n_jobs or len(set(seed_of_job.values())) != n_jobs:
        raise ValueError('G block needs %d jobs with distinct seeds, got %d' % (n_jobs, len(jobs)))
    units = []
    for job in jobs:
        diffs = []
        for o in opponents:
            for c in colors:
                if (job, o, c, arm) not in score or (job, o, c, 'S1a') not in score:
                    raise ValueError('missing G pair: job %r %s %s %s' % (job, o, c, arm))
                diffs.append(score[(job, o, c, arm)] - score[(job, o, c, 'S1a')])
        units.append(st.mean(diffs))
    return units


def h_units(records, arm, n_seeds, colors=COLORS):
    """seed単位：相手S1aへの得点を指定した色で平均し、0.5を引く。"""
    score = {}
    for r in records:
        _check(r)
        if r['block'] != 'H' or r['variant'] != arm:
            continue
        if r['opponent'] != 'S1a':
            raise ValueError('H block opponent must be S1a: %r' % (r,))
        key = (r['seed'], r['color'])
        if key in score:
            raise ValueError('duplicate H record: %r' % (key,))
        score[key] = r['score']
    seeds = sorted({k[0] for k in score})
    if len(seeds) != n_seeds:
        raise ValueError('H block needs %d seeds for %s, got %d' % (n_seeds, arm, len(seeds)))
    units = []
    for seed in seeds:
        for c in COLORS:
            if (seed, c) not in score:
                raise ValueError('missing H match: seed %r %s %s' % (seed, c, arm))
        units.append(st.mean(score[(seed, c)] for c in colors) - 0.5)
    return units


def _arm_summary(records, arm, n_jobs, n_seeds):
    return dict(
        H=summarize(h_units(records, arm, n_seeds)),
        H_Red=summarize(h_units(records, arm, n_seeds, ('Red',))),
        H_Blue=summarize(h_units(records, arm, n_seeds, ('Blue',))),
        G=summarize(g_units(records, arm, n_jobs)),
        G_B26=summarize(g_units(records, arm, n_jobs, opponents=('B26',))),
        G_A25=summarize(g_units(records, arm, n_jobs, opponents=('A25',))),
        G_Red=summarize(g_units(records, arm, n_jobs, colors=('Red',))),
        G_Blue=summarize(g_units(records, arm, n_jobs, colors=('Blue',))))


def _above(s, k):
    """平均が −k×SE より上か（k=1は「以上」、k=2は「より上」。design.md 3-3）。"""
    return s['mean'] >= -s['se'] if k == 1 else s['mean'] > -2 * s['se']


def judge_exploration(records, arms=ARMS):
    """design.md 3-3。戻り値のverdictは 'A:<腕>' / 'B:<腕>' / 'stop_S2'。
    armsは探索に入れた腕（既定は4腕。前提の確認が崩れた場合の探索は ('S2d',) だけ。design.md 3-2）。"""
    arms = tuple(arms)
    if not arms or len(set(arms)) != len(arms) or any(a not in ARMS for a in arms):
        raise ValueError('arms must be a non-empty subset of %r' % (ARMS,))
    if any(r['variant'] not in (*arms, 'S1a') for r in records):
        raise ValueError('records hold a variant outside the explored arms')
    thresholds = T_EXPLORE_H_HOLM[-len(arms):]
    s = {arm: _arm_summary(records, arm, EXPLORE_JOBS, EXPLORE_H_SEEDS) for arm in arms}
    # 経路A：HにHolm補正（tの大きい腕から順に。前の腕が通らなければ以降は評価しない。同値は名前順）
    order = sorted(arms, key=lambda a: (-s[a]['H']['t'], a))
    h_significant, still = {}, True
    for a, threshold in zip(order, thresholds):
        still = bool(still and s[a]['H']['t'] >= threshold)
        h_significant[a] = still
    guards = {a: dict(G_ge_minus_1SE=_above(s[a]['G'], 1),
                      B26_gt_minus_2SE=_above(s[a]['G_B26'], 2), A25_gt_minus_2SE=_above(s[a]['G_A25'], 2),
                      Red_gt_minus_2SE=_above(s[a]['G_Red'], 2), Blue_gt_minus_2SE=_above(s[a]['G_Blue'], 2))
              for a in arms}
    path_a = {a: bool(h_significant[a] and all(guards[a].values())) for a in arms}
    # 経路B：Aを通らなかった腕だけ
    path_b = {a: bool(not path_a[a] and s[a]['G']['t'] >= T_EXPLORE_G_PATH_B
                      and s[a]['G_B26']['mean'] >= 0 and s[a]['G_A25']['mean'] >= 0 and s[a]['H']['mean'] >= 0)
              for a in arms}
    passed_a = [a for a in arms if path_a[a]]
    passed_b = [a for a in arms if path_b[a]]
    if passed_a:
        chosen = min(passed_a, key=lambda a: (-s[a]['H']['mean'], a))
        verdict = 'A:' + chosen
    elif passed_b:
        chosen = min(passed_b, key=lambda a: (-s[a]['G']['mean'], a))
        verdict = 'B:' + chosen
    else:
        chosen, verdict = None, 'stop_S2'
    return dict(stage='exploration', arms=list(arms), holm_thresholds=list(thresholds), summary=s, holm_order=order, H_significant=h_significant, guards=guards,
                path_A=path_a, path_B=path_b, selected_arm=chosen, verdict=verdict,
                criterion='design.md 3-3 (fixed 2026-11-16 before first POST)')


def judge_confirmation(records, arm, path):
    """design.md 3-4。armは探索で選ばれた腕、pathは探索で通った経路 'A' か 'B'。"""
    if arm not in ARMS or path not in ('A', 'B'):
        raise ValueError('arm must be one of the S2 arms and path must be A/B')
    if any(r['variant'] not in (arm, 'S1a') for r in records):
        raise ValueError('confirmation holds only the selected arm and S1a')
    s = _arm_summary(records, arm, CONFIRM_JOBS, CONFIRM_H_SEEDS)
    if path == 'A':
        checks = dict(H_t=s['H']['t'] >= T_CONFIRM_H, G_ge_minus_1SE=_above(s['G'], 1),
                      B26_gt_minus_2SE=_above(s['G_B26'], 2), A25_gt_minus_2SE=_above(s['G_A25'], 2))
    else:
        checks = dict(G_t=s['G']['t'] >= T_CONFIRM_G, B26_ge_0=s['G_B26']['mean'] >= 0,
                      A25_ge_0=s['G_A25']['mean'] >= 0, H_ge_minus_1SE=_above(s['H'], 1))
    passed = all(checks.values())
    return dict(stage='confirmation', arm=arm, path=path, summary=s, checks={k: bool(v) for k, v in checks.items()},
                passed=bool(passed), verdict=('to_actual_ZIP7:' + arm) if passed else 'stop_S2',
                criterion='design.md 3-4 (fixed 2026-11-16 before first POST)')
