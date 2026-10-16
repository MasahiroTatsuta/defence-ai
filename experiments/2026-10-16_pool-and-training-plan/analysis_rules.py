"""事前固定した対応統計・候補選択の参照実装。対戦/学習/通信を行わない。"""
from decimal import Decimal, localcontext

ZERO = Decimal(0)
TWO = Decimal(2)


def summary(values):
    xs = [Decimal(str(x)) for x in values]
    if len(xs) < 2 or not all(x.is_finite() for x in xs):
        raise ValueError('finite seed-level samples required')
    with localcontext() as ctx:
        ctx.prec = 60
        mean = sum(xs)/len(xs)
        se = (sum((x-mean)**2 for x in xs)/(len(xs)*(len(xs)-1))).sqrt()
        return dict(n=len(xs),mean=mean,se=se)


def harm(stat):
    return stat['mean'] < ZERO and (stat['se'] == ZERO or stat['mean'] <= -TWO*stat['se'])


def aggregate_difference(score_rows, seeds, benchmark_seeds, candidate, reference):
    """score_rows: seed/opponent/color/variant/score。完全なカードのみ受け付ける。"""
    if len(seeds) != len(set(seeds)) or not set(benchmark_seeds) <= set(seeds):
        raise ValueError('seed list invalid')
    required = {(s,o,c,v) for s in seeds for o in ('H4','FrozenL50')
                for c in ('Red','Blue') for v in (candidate,reference)}
    required |= {(s,'BenchMark',c,v) for s in benchmark_seeds for c in ('Red','Blue') for v in (candidate,reference)}
    scores = {}
    for row in score_rows:
        if row['variant'] not in (candidate,reference):
            continue
        key = (row['seed'],row['opponent'],row['color'],row['variant'])
        value = Decimal(str(row['score']))
        if key not in required or key in scores or not value.is_finite() or not ZERO <= value <= 1:
            raise ValueError('unexpected, duplicate or invalid score')
        if row.get('error') or row.get('nocontest') or row.get('limit_violation'):
            raise ValueError('invalid match cannot be imputed')
        scores[key] = value
    if set(scores) != required:
        raise ValueError('incomplete matrix')
    def difference(s,o,c):
        return scores[s,o,c,candidate] - scores[s,o,c,reference]
    with localcontext() as ctx:
        ctx.prec = 60
        cells = {(o,c): [difference(s,o,c) for s in seeds]
                 for o in ('H4','FrozenL50') for c in ('Red','Blue')}
        primary = summary([sum(difference(s,o,c) for o,c in cells)/4 for s in seeds])
        opponents = {o:summary([(difference(s,o,'Red')+difference(s,o,'Blue'))/2 for s in seeds])
                     for o in ('H4','FrozenL50')}
        by_cell = {f'{o}/{c}':summary(xs) for (o,c),xs in cells.items()}
        benchmark = summary([(difference(s,'BenchMark','Red')+difference(s,'BenchMark','Blue'))/2 for s in benchmark_seeds])
        reasons = []
        if not(primary['mean'] > 0 and primary['se'] > 0 and primary['mean'] >= TWO*primary['se']):
            reasons.append('primary_below_positive_2se_or_zero_se')
        if any(x['mean'] < 0 for x in opponents.values()):
            reasons.append('negative_primary_opponent_mean')
        if any(harm(x) for x in by_cell.values()):
            reasons.append('primary_opponent_color_harm')
        if harm(benchmark):
            reasons.append('benchmark_harm')
        return dict(candidate=candidate,reference=reference,primary=primary,opponents=opponents,
                    cells=by_cell,benchmark=benchmark,eligible=not reasons,reasons=reasons)


def select_training_candidate(reports):
    """探索のみ。完全同値はA。追試にはこの結果を外部receiptへ先に保存する。"""
    if set(reports) != {'A','B'}:
        raise ValueError('both fixed arms required')
    if any(r['candidate'] != name or r['reference'] != 'C0' for name,r in reports.items()):
        raise ValueError('unexpected contrast')
    eligible = [name for name in ('A','B') if reports[name]['eligible']]
    if not eligible:
        return None
    return max(eligible,key=lambda name:(reports[name]['primary']['mean'],name=='A'))


def confirm_training_candidate(selected, reports):
    """固定した1候補だけを判定。もう一方への差替えはしない。"""
    if selected not in ('A','B') or set(reports) != {'A-C0','B-C0','B-A'}:
        raise ValueError('selection receipt and all prespecified contrasts required')
    expected = {'A-C0':('A','C0'),'B-C0':('B','C0'),'B-A':('B','A')}
    if any((reports[k]['candidate'],reports[k]['reference']) != pair for k,pair in expected.items()):
        raise ValueError('unexpected confirmation contrast')
    passed = reports[f'{selected}-C0']['eligible']
    return dict(selected=selected,improved_candidate=selected if passed else None,
                distribution_hypothesis_supported=bool(passed and selected=='B' and reports['B-A']['eligible']),
                other_arm_substitution=False,automatic_submission=False)
