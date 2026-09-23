"""固定160戦の追試だけを集計。途中の有意差を採用判断にしない。"""
import math
import statistics

MODEL = 'CpuCheckpoint'
OPPONENTS = {'BenchMark': 'Agents/BenchMark', 'H4': 'H4'}
REPEATS = 40
PLANNED_MATCHES = REPEATS * len(OPPONENTS) * 2


def schedule():
    for repeat in range(REPEATS):
        opponents = list(OPPONENTS)
        if repeat % 2:
            opponents.reverse()
        colors = ('Red', 'Blue') if (repeat // 2) % 2 == 0 else ('Blue', 'Red')
        for opponent in opponents:
            for color in colors:
                yield repeat, opponent, color


def stats(rows):
    scores = [r['score'] for r in rows]
    return dict(n=len(scores), mean=statistics.mean(scores) if scores else None,
                se=statistics.stdev(scores)/math.sqrt(len(scores)) if len(scores) > 1 else None,
                **{key: sum(r['outcome'] == key for r in rows) for key in ('win', 'loss', 'draw')})


def analyze(state):
    rows = state['matches']
    expected = set(schedule())
    ids = [(r['repeat'], r['opponent'], r['color']) for r in rows]
    valid = (len(ids) == len(set(ids)) and set(ids) <= expected and
             all(r['model'] == MODEL and math.isfinite(r['score']) and
                 r['outcome'] in ('win', 'loss', 'draw') for r in rows))
    complete = (valid and set(ids) == expected and state['status'] == 'passed' and
                state.get('error_matches') == 0 and state.get('active_match') is None and
                state.get('planned_matches') == PLANNED_MATCHES)
    groups, sides = {}, {}
    for opponent in OPPONENTS:
        for color in ('all', 'Red', 'Blue'):
            groups[f'{opponent}/{color}'] = stats([
                r for r in rows if r['opponent'] == opponent and (color == 'all' or r['color'] == color)])
        red, blue = (groups[f'{opponent}/{c}'] for c in ('Red', 'Blue'))
        delta = red['mean']-blue['mean'] if red['n'] and blue['n'] else None
        se = math.hypot(red['se'], blue['se']) if red['se'] is not None and blue['se'] is not None else None
        z = delta/se if se is not None and se > 0 else None
        sides[opponent] = dict(red_minus_blue=delta, combined_se=se, delta_in_se=z,
                               diagnostic_flag=abs(z) >= 3 if z is not None else (delta != 0 if se == 0 else False))
    h4 = groups['H4/all']
    delta = h4['mean']-0.5 if h4['n'] else None
    z = delta/h4['se'] if h4['se'] is not None and h4['se'] > 0 else None
    decision = 'pending'
    if complete and z is not None:
        if any(v['diagnostic_flag'] for v in sides.values()):
            decision = 'diagnostic_review_required'
        elif z >= 2:
            decision = 'h4_advantage_candidate'
        elif z <= -2:
            decision = 'h4_disadvantage'
        else:
            decision = 'inconclusive'
    return dict(groups=groups, side_diagnostics=sides, valid_rows=valid, complete=complete,
                error_matches=state.get('error_matches'),
                primary=dict(opponent='H4', null_mean=0.5, delta=delta, se=h4['se'],
                             delta_in_se=z, decision=decision),
                note='今回の固定160戦だけで判定。候補でも原本照合前の採用・H4置換はしない。')
