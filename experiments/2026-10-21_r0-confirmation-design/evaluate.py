"""正規化済み・原票監査済み行の固定R0統計。native監査の代替ではない。"""
import math
import statistics


def estimate(values):
    return dict(n=len(values), mean=statistics.mean(values), se=statistics.stdev(values)/math.sqrt(len(values)))


def positive(x):
    return x['se'] > 0 and x['mean'] > 0 and x['mean'] >= 2*x['se']


def negative(x):
    return x['mean'] < 0 and x['mean'] <= -2*x['se']


def evaluate(rows, expected_cards, phase):
    if phase not in ('primary','extra'):
        raise ValueError('unknown phase')
    expected = {c['card_id']:c for c in expected_cards if c['phase']==phase}
    if not expected:
        raise ValueError('empty plan')
    by_id = {}
    for row in rows:
        identity = row.get('card_id')
        if identity not in expected or identity in by_id:
            raise ValueError('unexpected/duplicate card')
        card = expected[identity]
        for field in ('phase','seed','opponent','color','variant'):
            if row.get(field) != card[field]:
                raise ValueError('card identity mismatch')
        score = row.get('score')
        if isinstance(score, bool) or not isinstance(score, (float,int)) or not math.isfinite(score) or not 0 <= score <= 1:
            raise ValueError('nonfinite/invalid score')
        if row.get('verified') is not True or row.get('error') is not None:
            raise ValueError('unverified/failed row')
        by_id[identity] = row
    if set(by_id) != set(expected):
        raise ValueError('missing cards')
    scores = {(r['seed'],r['opponent'],r['color'],r['variant']):r['score'] for r in by_id.values()}

    def differences(opponents, colors=('Red','Blue')):
        seeds = sorted({s for s,o,c,a in scores if o in opponents})
        return estimate([statistics.mean(scores[s,o,c,'R0']-scores[s,o,c,'C0'] for o in opponents for c in colors) for s in seeds])

    opponents = ('H4','C0') if phase=='primary' else ('A25','B26','BenchMark')
    mixture = opponents if phase=='primary' else opponents[:2]
    estimates = dict(mixture=differences(mixture))
    checks = dict(mixture_positive_two_se=positive(estimates['mixture']))
    for opponent in opponents:
        x = estimates[opponent] = differences((opponent,))
        checks[f'{opponent}_nonnegative'] = x['mean'] >= 0
        for color in ('Red','Blue'):
            x = estimates[f'{opponent}/{color}'] = differences((opponent,),(color,))
            checks[f'{opponent}/{color}_no_negative_two_se'] = not negative(x)
    passed = all(checks.values())
    return dict(phase=phase, status='passed' if passed else 'not_passed', rows=len(rows), estimates=estimates,
        checks=checks, failed_checks=[k for k,v in checks.items() if not v])


def decision(primary, extra=None):
    if primary['phase'] != 'primary':
        raise ValueError('primary gate required')
    if primary['status'] != 'passed':
        return 'stop_primary_not_passed'
    if extra is None:
        return 'await_extra_no_adoption'
    if extra['phase'] != 'extra':
        raise ValueError('extra gate required')
    return 'performance_confirmed_final_zip_pending' if extra['status']=='passed' else 'stop_extra_not_passed'
