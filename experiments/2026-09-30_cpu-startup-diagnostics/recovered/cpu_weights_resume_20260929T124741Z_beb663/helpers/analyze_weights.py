"""完走条件を厳密検査し、赤青をまとめたseed単位の対応差を算出する。"""
from collections import Counter
import math
import statistics


def estimate(values):
    return dict(n=len(values), mean=statistics.mean(values) if values else None,
                se=statistics.stdev(values) / math.sqrt(len(values)) if len(values) > 1 else None)


def evidence(delta):
    if delta['se'] is None or delta['se'] == 0:
        return 'uncertain'
    if delta['mean'] >= 2 * delta['se']:
        return 'positive_2se'
    if delta['mean'] <= -2 * delta['se']:
        return 'negative_2se'
    return 'uncertain'


def analyze(state, spec):
    report = dict(status='incomplete_not_for_selection', auto_adopt=False,
                  completed_matches=len(state.get('matches', [])),
                  error_matches=state.get('error_matches', 0), groups={}, comparisons={},
                  primary='not_evaluable', selection_candidates=[],
                  note='探索的な固定重み比較。採用には回収照合と独立追試が必要。')
    try:
        expected = {tuple(s) for s in spec['schedule']}
        assert len(expected) == spec['planned_matches']
        rows = {}
        for row in state['matches']:
            key = tuple(row[k] for k in ('phase', 'seed', 'color', 'opponent', 'candidate'))
            assert key in expected and key not in rows, 'missing/extra/duplicate card'
            assert row['variant'] == 'A'
            assert math.isfinite(row['score']) and 0 <= row['score'] <= 1
            assert row['outcome'] in ('win', 'loss', 'draw')
            assert row['weight_sha256'] == spec['weight_manifest']['candidates'][row['candidate']]['sha256']
            assert 0 <= row['max_team_action_seconds'] < 3 and 0 < row['peak_rss_bytes'] < 7.5 * 1024**3
            rows[key] = row
        assert set(rows) == expected, 'incomplete matches'
        pair_keys = [tuple(p[k] for k in ('phase', 'seed', 'color', 'opponent')) for p in state['paired_checks']]
        assert set(pair_keys) == {k[:4] for k in expected} and len(pair_keys) == len(set(pair_keys))
        assert all(p['matched'] is True and p['candidates'] == spec['candidates'] for p in state['paired_checks'])
        assert state['status'] == 'weights_complete_pending_recovery' and state['error_matches'] == 0
        def row(candidate, opponent, seed, color):
            return rows[('evaluation', seed, color, opponent, candidate)]
        for candidate in spec['candidates']:
            report['groups'][candidate] = {}
            for opponent in spec['opponents']:
                selected = [row(candidate, opponent, s, c) for s in spec['seeds'] for c in spec['colors']]
                seed_values = [statistics.mean(row(candidate, opponent, s, c)['score'] for c in spec['colors']) for s in spec['seeds']]
                report['groups'][candidate][opponent] = dict(
                    score=estimate([r['score'] for r in selected]), seed_balanced_score=estimate(seed_values),
                    outcomes=dict(Counter(r['outcome'] for r in selected)),
                    max_team_action_seconds=max(r['max_team_action_seconds'] for r in selected),
                    peak_rss_bytes=max(r['peak_rss_bytes'] for r in selected),
                    by_color={c:estimate([row(candidate, opponent, s, c)['score'] for s in spec['seeds']]) for c in spec['colors']})
        for candidate, baseline in (('A26', 'L50'), ('B42', 'L50'), ('B42', 'A26')):
            comparisons = report['comparisons'][candidate + '_minus_' + baseline] = {}
            for opponent in spec['opponents']:
                by_color = {c:estimate([row(candidate, opponent, s, c)['score'] - row(baseline, opponent, s, c)['score']
                                       for s in spec['seeds']]) for c in spec['colors']}
                delta = estimate([statistics.mean(row(candidate, opponent, s, c)['score'] - row(baseline, opponent, s, c)['score']
                                                  for c in spec['colors']) for s in spec['seeds']])
                comparisons[opponent] = dict(delta=delta, evidence=evidence(delta), by_color=by_color)
        for candidate in ('A26', 'B42'):
            result = report['comparisons'][candidate + '_minus_L50']
            # 少数seed・複数候補の探索。色別/BenchMark悪化が見える候補は選ばない。
            adverse = any(evidence(d) == 'negative_2se' or (d['se'] == 0 and d['mean'] < 0)
                          for r in result.values() for d in [r['delta'], *r['by_color'].values()])
            if result['H4']['evidence'] == 'positive_2se' and not adverse:
                report['selection_candidates'].append(candidate)
        report.update(status='complete_pending_recovery',
                      primary='independent_retest_candidates' if report['selection_candidates'] else 'no_candidate_selected')
    except (AssertionError, KeyError, TypeError, ValueError) as exc:
        report.update(reason=str(exc), groups={}, comparisons={}, selection_candidates=[])
    return report
