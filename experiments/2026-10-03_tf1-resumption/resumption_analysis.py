"""Same 20-seed statistics as the original design, with explicit source provenance."""
from collections import Counter
import math
import statistics
from common import *


def analyze(legacy,batches,spec,*,recovered=False):
    report=dict(status='incomplete_not_for_selection',primary='not_evaluable',auto_adopt=False,
        selection_candidates=[],groups={},comparisons={},verified_batches=[],
        completed_matches=len(legacy.get('matches',[]))+sum(len(b.get('matches',[])) for b in batches),
        note='元12完走＋新148件。診断18件・旧未完走1試行を除外。探索候補には独立追試が必要。')
    try:
        validate_execution(spec)
        assert recovered is True,'full raw output verification required'
        assert legacy['status']=='legacy_prefix_revalidated' and legacy['plan_id']==spec['plan_id']
        assert legacy['historical_run_status']=='failed' and legacy['historical_error_matches']==1
        assert legacy['error_matches_included']==0 and len(legacy['matches'])==12
        assert len({b['batch'] for b in batches})==len(batches),'duplicate batch'
        assert [b['batch'] for b in batches]==list(range(1,len(batches)+1)),'recovery order/gap'
        assert len({b['run_id'] for b in batches})==len(batches),'duplicate run'
        rows=list(legacy['matches'])
        for i,r in enumerate(rows):
            assert r['original_index']==i and r['provenance']['source_kind']=='legacy_completed_prefix'
            assert r['provenance']['historical_run_status']=='failed'
        for b in batches:
            assert b['status']=='batch_complete_recovered' and b['plan_id']==spec['plan_id'] and b['error_matches']==0
            assert len(b['matches'])==b['completed_matches_verified']==spec['batches'][b['batch']-1]['planned_matches']
            for r in b['matches']:
                assert r['provenance']['source_kind']=='resumption_batch' and r['provenance']['batch']==b['batch']
                assert r['provenance']['run_id']==b['run_id']
            rows.extend(b['matches'])
        assert [r['original_index'] for r in rows]==list(range(len(rows))),'duplicate/missing original index'
        assert [tuple(r[k] for k in KEY) for r in rows]==[tuple(c[k] for k in KEY) for c in spec['schedule'][:len(rows)]]
        assert len({tuple(r[k] for k in KEY) for r in rows})==len(rows)
        for r in rows:
            assert r['weight_sha256']==spec['fixed_weight_sha256']
            assert math.isfinite(r['score']) and 0<=r['score']<=1
            assert r['outcome'] in ('win','loss','draw')
            assert math.isfinite(r['fallback']['max_conservative_action_seconds']) and 0<=r['fallback']['max_conservative_action_seconds']<3
            assert 0<r['peak_rss_bytes']<7.5*1024**3
        report['verified_batches']=[b['batch'] for b in batches]
        assert len(batches)==19 and len(rows)==160,'all 160 unique raw-verified cards required'
        lookup={tuple(r[k] for k in KEY):r for r in rows}
        assert len(lookup)==160
        def row(v,o,s,c):return lookup[('fresh_evaluation',s,c,o,v)]
        for v in spec['variants']:
            report['groups'][v]={}
            for o in spec['opponents']:
                selected=[row(v,o,s,c) for s in spec['seeds'] for c in spec['colors']]
                score=estimate([statistics.mean(row(v,o,s,c)['score'] for c in spec['colors']) for s in spec['seeds']])
                report['groups'][v][o]=dict(seed_balanced_score=score,matches=len(selected),
                    outcomes=dict(Counter(r['outcome'] for r in selected)),
                    by_color={c:estimate([row(v,o,s,c)['score'] for s in spec['seeds']]) for c in spec['colors']})
        for o in spec['opponents']:
            by_color={c:estimate([row('TF1',o,s,c)['score']-row('A',o,s,c)['score'] for s in spec['seeds']]) for c in spec['colors']}
            delta=estimate([statistics.mean(row('TF1',o,s,c)['score']-row('A',o,s,c)['score'] for c in spec['colors']) for s in spec['seeds']])
            report['comparisons'][o]=dict(delta=delta,evidence=evidence(delta),by_color=by_color)
        adverse=any(evidence(d) in ('negative_2se','negative_zero_se')
            for c in report['comparisons'].values() for d in [c['delta'],*c['by_color'].values()])
        if report['comparisons']['H4']['evidence']=='positive_2se' and not adverse:
            report['selection_candidates']=['TF1']
        report.update(status='complete_recovered',primary='independent_retest_candidate' if report['selection_candidates'] else 'no_candidate_selected',
            evaluation_matches=160,excluded_diagnostic_matches=18,excluded_historical_incomplete_attempts=1,error_matches=0,adverse_signal=adverse)
    except (AssertionError,KeyError,TypeError,ValueError,IndexError) as exc:
        report.update(reason=str(exc),groups={},comparisons={},selection_candidates=[])
    return report
