"""Standard-library recovery checks. No simulator/learning imports."""
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path

from check_outputs import check_outputs, check_anchor
from compare_results import pair_check
from shadow_core import GATES, conjunction
from trace_io import encoded


def read(path):
    return json.loads(Path(path).read_text())


def rows(path, expected):
    digest = hashlib.sha256()
    size = count = 0
    with gzip.open(path, 'rb') as stream:
        for line in stream:
            value = json.loads(line)
            assert encoded(value)+b'\n' == line
            digest.update(line)
            size += len(line)
            count += 1
            yield value
    assert digest.hexdigest() == expected['sha256']
    assert size == expected['uncompressed_bytes'] <= 128*1024**2
    assert count == expected['records']


def inspect_shadow(dest, checked):
    dest = Path(dest)
    manifest = read(dest/'shadow_manifest.json')
    assert manifest['completed'] and manifest['normal_variant'] == 'A'
    assert manifest['action_changes'] == manifest['extra_range_calls'] == 0
    if not manifest['enabled']:
        assert not manifest['streams'] and manifest['mode'] == 'baseline'
        return dict(mode='baseline')
    assert manifest['mode'] == 'shadow' and manifest['max_measurement_seconds'] <= .25
    streams = {s['file']:s for s in manifest['streams']}
    assert set(streams) == {'shadow_gates.jsonl.gz','weapon_pipeline.jsonl.gz'}
    count = candidates = calls = hits = 0
    reasons = Counter()
    per_asset = {}
    seen = set()
    # Correlate sidecars with exact normal decisions, including short-circuited gates.
    normal = {}
    with gzip.open(dest/'decisions.jsonl.gz','rt') as stream:
        for line in stream:
            frame = json.loads(line)
            for name,r in frame['agents'].items():
                normal[(frame['time'],name)] = r
    for r in rows(dest/'shadow_gates.jsonl.gz', streams['shadow_gates.jsonl.gz']):
        key = (r['time'],r['agent'])
        assert key not in seen and key in normal
        seen.add(key)
        n = normal[key]
        assert r['asset'] == n['observation']['parent']
        assert r['normal_gates'] == n['gates']
        assert r['normal_not_evaluated_gates'] == n['not_evaluated_gates']
        assert r['normal_fire_accepted'] == n['gates']['fire_accepted']
        assert r['history_unchanged'] and r['rng_unchanged']
        assert r['extra_range_calls'] == 0 and r['measurement_seconds'] <= .25
        assert r['extra_launchable_calls'] == len(r['candidates']) <= 5
        tracks = n['observation']['enemy_tracks']
        assert [c['target_truth'] for c in r['candidates']] == [t['truth'] for t in tracks]
        assert r['requested_index'] == n['applied_action'][0]['target']-1
        selected = None
        for index,c in enumerate(r['candidates']):
            assert c['index'] == index and c['action_target'] == index+1
            assert c['selected'] == (index == r['requested_index'])
            assert math.isfinite(c['r_norm']) and math.isfinite(c['elapsed_since_shot'])
            assert c['shot_threshold'] == n['gate_limits']['shot_threshold']
            assert c['shot_interval'] == n['gate_limits']['shot_interval']
            assert c['max_simultaneous'] == n['gate_limits']['max_simultaneous']
            assert c['flying_missiles'] == n['gates']['flying_missiles']
            assert c['gates']['track_available'] is True
            assert c['range_source'] == 'existing_makeObs_calcRNorm_raw_double'
            assert set(c['gates']) == set(GATES)
            assert c['all_pass'] == conjunction(c['gates'].values())
            assert c['gates']['range_ok'] == (c['r_norm'] <= c['shot_threshold'])
            assert c['gates']['interval_ok'] == (c['elapsed_since_shot'] >= c['shot_interval'])
            assert c['gates']['simultaneous_ok'] == (c['flying_missiles'] < c['max_simultaneous'])
            assert c['gates']['mask_ok'] == (n['observation']['action_mask'][0]['target'][index+1] > 0)
            if c['selected']:
                assert selected is None
                selected = c
        g = n['gates']
        if selected is not None:
            for gate in ('launchable','simultaneous_ok','range_ok','interval_ok'):
                if gate in g:
                    assert selected['gates'][gate] == g[gate]
            for field in ('r_norm','elapsed_since_shot'):
                if field in g:
                    assert math.isclose(selected[field],g[field],rel_tol=1e-12,abs_tol=1e-12)
        trigger = (selected is not None and all(g.get(k) is True for k in (
            'target_requested','track_available','launchable','simultaneous_ok')) and g.get('range_ok') is False)
        assert r['h1_trigger_eligible'] == trigger
        for c in r['candidates']:
            assert c['h1_alternative'] == bool(trigger and not c['selected'] and c['all_pass'] is True)
        assert r['h1_has_alternative'] == any(c['h1_alternative'] for c in r['candidates'])
        count += 1
        candidates += len(r['candidates'])
        calls += r['extra_launchable_calls']
        hits += r['h1_has_alternative']
        label = ('h1_opportunity' if r['h1_has_alternative'] else
                 'eligible_no_alternative' if trigger else 'outside_h1_scope')
        reasons[label] += 1
        stats = per_asset.setdefault(r['asset'],dict(decisions=0, triggers=0, opportunities=0, windows=[]))
        stats['decisions'] += 1
        stats['triggers'] += trigger
        stats['opportunities'] += r['h1_has_alternative']
        if r['h1_has_alternative']:
            windows = stats['windows']
            if windows and r['time'] == windows[-1]['end_s'] + 3:
                windows[-1]['end_s'] = r['time']
                windows[-1]['decisions'] += 1
            else:
                windows.append(dict(start_s=r['time'],end_s=r['time'],decisions=1))
    assert seen == normal.keys()
    assert count == checked['decision']['policy_calls']
    assert candidates == manifest['candidate_rows'] and calls == manifest['extra_launchable_calls']
    assert hits == manifest['opportunity_rows']
    pipeline = list(rows(dest/'weapon_pipeline.jsonl.gz',streams['weapon_pipeline.jsonl.gz']))
    assert len(pipeline) == checked['trace']['frames']
    assert pipeline[0]['phase'] == 'reset' and pipeline[0]['time'] == 0
    assert all(p['sample_interval_s'] == 3 for p in pipeline)
    assert all(p['time'] == index*3 for index,p in enumerate(pipeline))
    own = read(dest/'0/validation_results.json')['own']
    expected_assets = {f'{own}/{own}F{i}' for i in range(1,5)}
    initial_ammo = {}
    with gzip.open(dest/'trace.jsonl.gz','rt') as physical:
        for p,line in zip(pipeline,physical):
            frame = json.loads(line)['state']
            assert p['time'] == frame['time']
            assert {f['asset'] for f in p['fighters']} == expected_assets
            assert len(p['fighters']) == 4
            for f in p['fighters']:
                original = frame['fighters'][f['asset']]
                assert f['alive'] == original['alive']
                assert f['remaining_missiles'] == original['remaining_missiles']
                if p['phase'] == 'reset': initial_ammo[f['asset']] = original['remaining_missiles']
                assert f['next_missile'] == initial_ammo[f['asset']]-f['remaining_missiles']
                if f['queue_available']:
                    assert isinstance(f['queue'],list) and 0<=len(f['queue'])<=f['capacity']
                    for q in f['queue']:
                        assert math.isclose(q['recognized_time_s']+q['age_s'],p['time'],abs_tol=1e-9)
                        assert q['age_s']>=0 and isinstance(q['target'],dict)
                else:
                    assert f['queue'] is None and f['capacity'] is None
    missing = sum(not f['queue_available'] for p in pipeline for f in p['fighters'])
    assert missing == manifest['pipeline_missing_samples']
    return dict(mode='shadow', decisions=count, candidate_rows=candidates,
        opportunities=hits, classifications=dict(reasons), per_asset=per_asset,
        pipeline_missing_samples=missing, causal_command_ids_available=False)


def check_match(dest,row,anchor):
    checked = check_outputs(dest,dict(row,variant='A'))
    assert check_anchor(dest,anchor)
    checked['shadow'] = inspect_shadow(dest,checked)
    metrics = read(Path(dest)/'metrics.json')
    assert metrics['cold_model_verified'] and metrics['includes_first_model_load']
    assert metrics['peak_rss_bytes'] <= 7.5*1024**3
    assert all(v <= 3 for values in metrics['team_action_seconds'].values() for v in values)
    return checked


def summarize(matches, planned=9, completed=True):
    shadows = [m for m in matches if m['mode'] == 'shadow']
    complete = completed and len(matches) == planned and len(shadows) == 4
    hits = sum(m['shadow']['opportunities'] for m in shadows)
    return dict(schema=1, complete=complete, planned_matches=planned, completed_matches=len(matches),
        shadow_cases=len(shadows), selected_case_opportunity_decisions=hits,
        next_step=('incomplete_no_conclusion' if not complete else
                   'review_opportunities_before_candidate' if hits else
                   'no_evidence_in_selected_cases_prioritize_observation_audit'),
        auto_adopt=False, general_h1_rejected=False, performance_samples_added=0,
        note='Diagnostic cases selected after outcomes, 3 seeds/4 conditions. Opportunity decisions are not extra launches or independent matches.')


def verify_recovered(run, expected_spec):
    run = Path(run)
    spec = read(run/'comparison_spec.json')
    expected_spec = expected_spec if isinstance(expected_spec,dict) else read(expected_spec)
    assert spec == expected_spec, 'recovered plan differs from prepared local manifest'
    unsigned = {k:v for k,v in spec.items() if k!='plan_id'}
    assert hashlib.sha256(json.dumps(unsigned,sort_keys=True,ensure_ascii=False).encode()).hexdigest() == spec['plan_id']
    for name,h in spec['helper_sha256'].items():
        assert hashlib.sha256((run/'helpers'/name).read_bytes()).hexdigest() == h
    for name,h in spec['base_spec']['base_files'].items():
        assert hashlib.sha256((run/'payload'/name).read_bytes()).hexdigest() == h
    agent_files = dict(spec['base_spec']['agent_files'])
    agent_files.update({'model.pth':spec['weight_manifest']['candidates']['L50']['sha256'],
        'checkpoint.json':hashlib.sha256(spec['checkpoint_text']['L50'].encode()).hexdigest(),
        '__init__.py':spec['agent_sha256']['eager_dependency']})
    for name,h in agent_files.items():
        assert hashlib.sha256((run/'payload/eval/SubmissionAgent'/name).read_bytes()).hexdigest() == h
    state = read(run/'summary.json')
    assert state['plan_id'] == spec['plan_id']
    results = []
    for item in state['matches']:
        condition = spec['cases'][item['case']]
        assert item['candidate']=='L50' and item['variant']=='A' and item['opponent']=='H4'
        assert item['color']==condition['color'] and item['seed']==condition['seed']
        assert item['weight_sha256']==agent_files['model.pth']
        assert read(run/item['directory']/'agent_manifest.json')==agent_files
        checked = check_match(run/item['directory'],item,spec['anchors'][item['case']])
        for k,v in checked.items():
            assert item[k] == v, ('recovery mismatch',item['directory'],k)
        for name,h in item['files_sha256'].items():
            assert hashlib.sha256((run/item['directory']/name).read_bytes()).hexdigest() == h
        results.append(item)
    expected = spec['schedule'][:len(results)]
    assert [[r['case'],r['mode'],r['replicate']] for r in results] == expected
    for case in spec['cases']:
        pair = {r['mode']:run/r['directory'] for r in results if r['case'] == case and r['replicate'] == 1}
        if set(pair) == {'baseline','shadow'}:
            assert pair_check(pair['baseline'],pair['shadow'])['matched']
    repeat = [run/r['directory'] for r in results if r['case']=='C01' and r['mode']=='baseline']
    if len(repeat) == 2:
        assert pair_check(*repeat)['matched']
    completed = state['status']=='measurement_complete_pending_recovery' and state['error_matches']==0
    return summarize(results,len(spec['schedule']),completed=completed)


if __name__ == '__main__':
    import sys
    print(json.dumps(verify_recovered(sys.argv[1],sys.argv[2]),ensure_ascii=False,indent=2))
