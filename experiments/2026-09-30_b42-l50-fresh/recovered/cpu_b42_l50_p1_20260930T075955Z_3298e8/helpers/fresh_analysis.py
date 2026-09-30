"""新しい20 seedだけを集計。4回完走と回収照合前は候補を選ばない。標準ライブラリのみ。"""
from collections import Counter
import hashlib
import json
import math
import statistics

KEY = ('phase', 'seed', 'color', 'opponent', 'candidate')


def sha_text(text): return hashlib.sha256(text.encode()).hexdigest()


def validate_plan(spec):
    content = {k: v for k, v in spec.items() if k != 'plan_id'}
    assert sha_text(json.dumps(content, sort_keys=True, ensure_ascii=False)) == spec['plan_id'], 'plan SHA'
    assert spec['candidates'] == ['L50', 'B42'] and spec['planned_parts'] == 4
    assert spec['previous_results_included'] is False and spec['auto_adopt'] is False
    assert spec['schedule'] == [s for p in spec['parts'] for s in p['schedule']]
    assert len({tuple(s) for s in spec['schedule']}) == spec['planned_matches'] == 168
    assert len(spec['seeds']) == len(set(spec['seeds'])) == 20


def expected_agent(spec, candidate):
    result = dict(spec['base_spec']['agent_files'])
    result.update({'__init__.py': spec['agent_sha256']['eager_dependency'],
                   'model.pth': spec['weight_manifest']['candidates'][candidate]['sha256'],
                   'checkpoint.json': sha_text(spec['checkpoint_text'][candidate])})
    return result


def validate_part(state, spec):
    validate_plan(spec)
    part = state['part']
    assert type(part) is int and 1 <= part <= 4
    plan = spec['parts'][part-1]
    assert state['plan_id'] == spec['plan_id'] and state['comparison'] == spec
    assert state['run_id'].startswith(f'cpu_b42_l50_p{part}_')
    assert state['status'] == 'part_complete_pending_recovery' and state['error_matches'] == 0
    assert state['active_match'] is None and state['planned_matches'] == plan['planned_matches']
    rows = state['matches']
    assert [list(r[k] for k in KEY) for r in rows] == plan['schedule'], 'incomplete/duplicate/extra/order'
    for row in rows:
        assert row['variant'] == 'A' and row['candidate'] in spec['candidates']
        assert math.isfinite(row['score']) and 0 <= row['score'] <= 1
        assert row['outcome'] in ('win', 'loss', 'draw')
        assert row['weight_sha256'] == spec['weight_manifest']['candidates'][row['candidate']]['sha256']
        assert 0 <= row['max_team_action_seconds'] < 3 and 0 < row['peak_rss_bytes'] < 7.5*1024**3
        assert row['action_calls'] > 0 and math.isfinite(row['elapsed_seconds']) and row['elapsed_seconds'] >= 0
        phase, seed, color, opponent, candidate = (row[k] for k in KEY)
        assert row['directory'] == f'matches/{phase}_{opponent}_{seed}_{color}_{candidate}'
        p = row['provenance']
        assert p['run_id'] == state['run_id'] and p['part'] == part and p['plan_id'] == spec['plan_id']
        assert p['initializer'] == 'eager_dependency' and p['inherited'] is False
        assert p['agent_files'] == expected_agent(spec, candidate)
        assert p['cold_model_verified'] is True and p['includes_first_model_load'] is True
        assert {'metrics.json', 'agent_manifest.json', 'active_checkpoint.json', 'trace.jsonl.gz',
                'trace_manifest.json', 'decision_manifest.json', 'initial_config.json', 'rng_initial.json',
                'match.log', '0/validation_results.json'} <= set(p['files_sha256'])
        for name, value in p['files_sha256'].items():
            assert not name.startswith('/') and '..' not in name.split('/')
            assert isinstance(value, str) and len(value) == 64 and all(c in '0123456789abcdef' for c in value)
    pairs = state['paired_checks']
    keys = [tuple(p[k] for k in KEY[:4]) for p in pairs]
    assert len(keys) == len(set(keys)) == len(rows)//2
    assert set(keys) == {tuple(r[k] for k in KEY[:4]) for r in rows}
    assert all(p['matched'] is True and p['candidates'] == spec['candidates'] for p in pairs)
    return rows


def estimate(values):
    return dict(n=len(values), mean=statistics.mean(values), se=statistics.stdev(values)/math.sqrt(len(values)))


def evidence(delta):
    if delta['se'] == 0: return 'uncertain'
    if delta['mean'] >= 2*delta['se']: return 'positive_2se'
    if delta['mean'] <= -2*delta['se']: return 'negative_2se'
    return 'uncertain'


def analyze(states, spec, *, recovered=False):
    report = dict(status='incomplete_not_for_selection', primary='not_evaluable', auto_adopt=False,
                  selection_candidates=[], groups={}, comparisons={}, parts=len(states),
                  completed_matches=sum(len(s.get('matches', [])) for s in states),
                  note='旧結果・疎通は本評価に含めない。候補が出ても独立追試が必要。')
    try:
        assert len(states) == 4 and {s['part'] for s in states} == {1, 2, 3, 4}, '4 distinct parts required'
        assert len({s['run_id'] for s in states}) == 4, 'duplicate run'
        rows = [r for s in sorted(states, key=lambda s: s['part']) for r in validate_part(s, spec)]
        assert [list(r[k] for k in KEY) for r in rows] == spec['schedule']
        assert recovered is True, '原本回収照合が未完了'
        lookup = {tuple(r[k] for k in KEY): r for r in rows if r['phase'] == 'evaluation'}
        assert len(lookup) == spec['planned_evaluation_matches'] == 160
        def row(w, o, s, c): return lookup[('evaluation', s, c, o, w)]
        for w in spec['candidates']:
            report['groups'][w] = {}
            for o in spec['opponents']:
                selected = [row(w, o, s, c) for s in spec['seeds'] for c in spec['colors']]
                # 正式なSEはseedごとの赤青平均から計算する。
                score = estimate([statistics.mean(row(w, o, s, c)['score'] for c in spec['colors']) for s in spec['seeds']])
                report['groups'][w][o] = dict(seed_balanced_score=score, matches=len(selected),
                    outcomes=dict(Counter(r['outcome'] for r in selected)),
                    by_color={c: estimate([row(w, o, s, c)['score'] for s in spec['seeds']]) for c in spec['colors']},
                    max_team_action_seconds=max(r['max_team_action_seconds'] for r in selected),
                    peak_rss_bytes=max(r['peak_rss_bytes'] for r in selected))
        for o in spec['opponents']:
            by_color = {c: estimate([row('B42', o, s, c)['score']-row('L50', o, s, c)['score']
                                    for s in spec['seeds']]) for c in spec['colors']}
            delta = estimate([statistics.mean(row('B42', o, s, c)['score']-row('L50', o, s, c)['score']
                                              for c in spec['colors']) for s in spec['seeds']])
            report['comparisons'][o] = dict(delta=delta, evidence=evidence(delta), by_color=by_color)
        adverse = any(evidence(d) == 'negative_2se' or (d['se'] == 0 and d['mean'] < 0)
                      for r in report['comparisons'].values() for d in [r['delta'], *r['by_color'].values()])
        if report['comparisons']['H4']['evidence'] == 'positive_2se' and not adverse:
            report['selection_candidates'] = ['B42']
        report.update(status='complete_recovered', primary='independent_retest_candidate' if report['selection_candidates'] else 'no_candidate_selected',
                      evaluation_matches=160, excluded_smoke_matches=8, error_matches=0)
    except (AssertionError, KeyError, TypeError, ValueError, IndexError) as exc:
        report.update(reason=str(exc), groups={}, comparisons={}, selection_candidates=[])
    return report
