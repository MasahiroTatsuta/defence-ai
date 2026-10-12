"""seedごとの赤青平均から平均・SE・対応差を集計。未完了は採用根拠にしない。"""
from decimal import Decimal, localcontext
from common import *


def statistics(values):
    with localcontext() as context:
        context.prec = 50
        values = [Decimal(str(v)) for v in values]
        count = len(values)
        if not count:
            return dict(n_seeds=0, mean=None, se=None)
        mean = sum(values) / count
        se = ((sum((v - mean)**2 for v in values) / (count - 1)) / count).sqrt() if count > 1 else None
        return dict(n_seeds=count, mean=str(mean), se=None if se is None else str(se))


def evidence(stats, center='0'):
    if stats['mean'] is None or stats['se'] is None:
        return dict(delta=None, signed_se=None, positive_2se=False, negative_2se=False)
    with localcontext() as context:
        context.prec = 50
        delta = Decimal(stats['mean']) - Decimal(center)
        se = Decimal(stats['se'])
        return dict(delta=str(delta), signed_se=str(delta / se) if se else None,
            positive_2se=delta > 0 and delta >= 2 * se, negative_2se=delta < 0 and delta <= -2 * se)


def aggregate(reports, campaign):
    assert len({r['job'] for r in reports}) == len(reports)
    matches = {}
    for report in reports:
        assert report['status'] == 'job_complete_raw_verified' and report['campaign_id'] == campaign['campaign_id']
        job = campaign['jobs'][report['job'] - 1]
        assert len(report['matches']) == len(job['schedule']) == 30
        for item, card in zip(report['matches'], job['schedule']):
            assert item['card'] == card and item['status'] == 'passed'
            key = (card['condition'], card['seed'], card['color'])
            assert key not in matches
            assert sum(item['outcome'].values()) == 1 and item['error'] is False
            score = Decimal(str(item['own_score']))
            assert score.is_finite() and Decimal(0) <= score <= Decimal(1)
            assert all(type(v) is int and v in (0, 1) for v in item['outcome'].values())
            matches[key] = item
    conditions = ('H4_BenchMark', 'L50_BenchMark', 'L50_H4')
    paired = {condition: {} for condition in conditions}
    results = {}
    with localcontext() as context:
        context.prec = 50
        for condition in conditions:
            by_color = {c: [] for c in ('Red', 'Blue')}
            differences = []
            for seed in campaign['seeds']:
                keys = [(condition, seed, c) for c in ('Red', 'Blue')]
                if all(k in matches for k in keys):
                    red, blue = [Decimal(str(matches[k]['own_score'])) for k in keys]
                    paired[condition][seed] = (red + blue) / 2
                    by_color['Red'].append(red); by_color['Blue'].append(blue)
                    differences.append(red - blue)
            outcomes = {k: sum(m['outcome'][k] for key, m in matches.items() if key[0] == condition) for k in ('win', 'loss', 'draw')}
            results[condition] = dict(statistics(paired[condition].values()), matches=sum(outcomes.values()), outcomes=outcomes,
                color_statistics={c: statistics(v) for c, v in by_color.items()},
                red_minus_blue=dict(statistics(differences), **evidence(statistics(differences))))
        common = set(paired['L50_BenchMark']) & set(paired['H4_BenchMark'])
        differences = [paired['L50_BenchMark'][seed] - paired['H4_BenchMark'][seed] for seed in sorted(common)]
        primary = dict(results['L50_H4'], **evidence(results['L50_H4'], '.5'))
        secondary = dict(statistics(differences), **evidence(statistics(differences)))
    complete = len(reports) == len(campaign['jobs']) and len(matches) == campaign['planned_matches']
    for values in paired.values():
        assert set(values) <= set(campaign['seeds'])
        if complete:
            assert set(values) == set(campaign['seeds'])
    candidate = complete and primary['positive_2se'] and not secondary['negative_2se']
    return dict(status='complete' if complete else 'provisional_not_evaluable', campaign_id=campaign['campaign_id'],
        distribution_version='1.1.0', verified_matches=len(matches), planned_matches=campaign['planned_matches'],
        verified_jobs=sorted(r['job'] for r in reports), verified_match_errors=0,
        error_matches=0 if complete else None, diagnostic_matches_added=0,
        conditions=results, primary_direct_l50_h4=primary, secondary_paired_benchmark_difference=secondary,
        decision=('independent_confirmation_candidate' if candidate else 'no_confirmed_superiority' if complete else 'not_evaluable'),
        auto_adopt=False, candidate_selected=False, old_environment_matches_added=0,
        max_action_seconds=max((max(m['max_action_seconds'].values()) for m in matches.values()), default=None),
        peak_rss_bytes=max((m['peak_rss_bytes'] for m in matches.values()), default=None),
        reused_verified_matches=sum(len(r['matches']) for r in reports if r.get('reused_original_formal_matches')),
        new_verified_matches=sum(len(r['matches']) for r in reports if not r.get('reused_original_formal_matches')),
        new_planned_matches=120,historical_known_match_failures=1,excluded_partial_completed_matches=15)


if __name__ == '__main__':
    campaign = plan()
    reports = [read(directory(j) / 'recovery_report.json') for j in campaign['jobs']
               if (directory(j) / 'recovery_report.json').exists()]
    result = aggregate(reports, campaign)
    save(HERE / 'aggregate.json', result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
