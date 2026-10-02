"""Frozen 160-match paired analysis. Standard library; no early selection."""
from collections import Counter
import hashlib
import json
import math
import statistics

KEY = ('phase','seed','color','opponent','variant')


def validate_plan(spec):
    data={k:v for k,v in spec.items() if k!='plan_id'}
    assert hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()==spec['plan_id']
    assert spec['experiment']=='tf1_fresh_exploration' and spec['planned_parts']==4
    assert spec['variants']==['A','TF1'] and spec['seeds']==list(range(26100210,26100230))
    assert spec['colors']==['Red','Blue'] and spec['opponents']==['H4','BenchMark']
    assert spec['previous_results_included'] is False and spec['auto_adopt'] is False
    assert spec['parts']==spec['exploration_design']['parts']
    cards=[c for p in spec['parts'] for c in p['schedule']]
    assert cards==spec['schedule'] and len(cards)==spec['planned_matches']==160
    keys=[tuple(c[k] for k in KEY) for c in cards]
    assert len(set(keys))==160
    assert {k[0] for k in keys}=={'fresh_evaluation'}
    assert set(keys)=={('fresh_evaluation',s,c,o,v) for s in spec['seeds']
        for c in spec['colors'] for o in spec['opponents'] for v in spec['variants']}
    for i,p in enumerate(spec['parts'],1):
        assert p['part']==i and p['planned_matches']==40 and p['deadline_seconds']==21600
        assert p['seeds']==spec['seeds'][(i-1)*5:i*5]
        assert {c['seed'] for c in p['schedule']}==set(p['seeds'])
        for a,b in zip(p['schedule'][::2],p['schedule'][1::2]):
            assert all(a[k]==b[k] for k in KEY[:-1]) and {a['variant'],b['variant']}=={'A','TF1'}


def expected_agent(spec):
    return dict(spec['base_spec']['agent_files'], **{
        '__init__.py':spec['agent_sha256']['eager_dependency'],
        'model.pth':spec['fixed_weight_sha256'],
        'checkpoint.json':hashlib.sha256(spec['checkpoint_text']['L50'].encode()).hexdigest()})


def validate_part(state,spec):
    validate_plan(spec)
    part=state['part']
    assert type(part) is int and 1<=part<=4
    plan=spec['parts'][part-1]
    assert state['plan_id']==spec['plan_id'] and state['comparison']==spec
    assert state['run_id'].startswith(f'cpu_tf1_fresh_p{part}_')
    assert state['status']=='part_complete_pending_recovery' and state['error_matches']==0
    assert state['active_match'] is None and state['planned_matches']==40
    assert state['auto_adopt'] is False and state['performance_samples_added']==0
    rows=state['matches']
    assert len(rows)==40
    assert [tuple(r[k] for k in KEY) for r in rows]==[tuple(c[k] for k in KEY) for c in plan['schedule']]
    for i,r in enumerate(rows):
        assert r['candidate']=='L50' and r['weight_sha256']==spec['fixed_weight_sha256']
        assert math.isfinite(r['score']) and 0<=r['score']<=1
        assert r['outcome'] in ('win','loss','draw') and r['action_calls']>0
        assert math.isfinite(r['max_team_action_seconds']) and 0<=r['max_team_action_seconds']<3
        assert 0<r['peak_rss_bytes']<7.5*1024**3
        assert math.isfinite(r['elapsed_seconds']) and 0<=r['elapsed_seconds']<=600
        assert r['directory']==f"matches/{i:02d}_{r['seed']}_{r['color']}_{r['opponent']}_{r['variant']}"
        f=r['fallback']
        assert f['observed_missile_targets_verified'] is True and f['queue_missing_samples']==0
        assert math.isfinite(f['max_conservative_action_seconds']) and 0<=f['max_conservative_action_seconds']<3
        assert type(f['changed_actions']) is int and f['changed_actions']>=0
        if r['variant']=='A':assert f['changed_actions']==0
        assert {'0/validation_results.json','match.log','metrics.json','agent_manifest.json',
            'active_checkpoint.json','trace.jsonl.gz','decisions.jsonl.gz',
            'fallback.jsonl.gz','fallback_manifest.json','weapon_pipeline.jsonl.gz'}<=set(r['files_sha256'])
        for name,h in r['files_sha256'].items():
            assert not name.startswith('/') and '..' not in name.split('/')
            assert len(h)==64 and all(c in '0123456789abcdef' for c in h)
    checks=state['pair_checks']
    assert len(checks)==20
    for a,b,p in zip(rows[::2],rows[1::2],checks):
        assert all(p[k]==a[k]==b[k] for k in ('seed','color','opponent'))
        assert p['matched_before_interference'] is True
        tf=a if a['variant']=='TF1' else b
        assert p['first_change_time']==tf['fallback']['first_change_time']
        assert p['full_match_equal_if_unchanged']==(tf['fallback']['changed_actions']==0)
    return rows


def estimate(values):
    assert len(values)>=2 and all(math.isfinite(v) for v in values)
    return dict(n=len(values),mean=statistics.mean(values),se=statistics.stdev(values)/math.sqrt(len(values)))


def evidence(delta):
    if delta['se']==0:return 'negative_zero_se' if delta['mean']<0 else 'uncertain_zero_se'
    if delta['mean']>0 and delta['mean']>=2*delta['se']:return 'positive_2se'
    if delta['mean']<0 and delta['mean']<=-2*delta['se']:return 'negative_2se'
    return 'uncertain'


def analyze(states,spec,*,recovered=False):
    report=dict(status='incomplete_not_for_selection',primary='not_evaluable',auto_adopt=False,
        selection_candidates=[],groups={},comparisons={},parts=len(states),
        completed_matches=sum(len(s.get('matches',[])) for s in states),
        note='診断/旧結果を合算しない。探索候補には独立追試が必要。')
    try:
        assert len(states)==4 and {s['part'] for s in states}=={1,2,3,4},'4 distinct parts required'
        assert len({s['run_id'] for s in states})==4,'duplicate run'
        rows=[r for s in sorted(states,key=lambda s:s['part']) for r in validate_part(s,spec)]
        assert [tuple(r[k] for k in KEY) for r in rows]==[tuple(c[k] for k in KEY) for c in spec['schedule']]
        assert recovered is True,'full raw output verification required'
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
            evaluation_matches=160,excluded_diagnostic_matches=16,error_matches=0,adverse_signal=adverse)
    except (AssertionError,KeyError,TypeError,ValueError,IndexError) as exc:
        report.update(reason=str(exc),groups={},comparisons={},selection_candidates=[])
    return report
