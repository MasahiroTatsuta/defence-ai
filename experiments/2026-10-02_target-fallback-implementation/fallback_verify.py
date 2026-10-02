"""Recalculate TF1 decisions and compare against physical logs, standard library."""
import copy
import gzip
import hashlib
import itertools
import json
import math
from pathlib import Path

from check_outputs import check_outputs, check_anchor, check_pair
from trace_io import encoded


def read(path):
    return json.loads(Path(path).read_text())


def rows(path):
    with gzip.open(path, 'rt') as stream:
        for line in stream:
            yield json.loads(line)


def checked_rows(path, manifest):
    count = size = 0
    digest = hashlib.sha256()
    with gzip.open(path, 'rb') as stream:
        for line in stream:
            row = json.loads(line)
            assert encoded(row)+b'\n' == line
            count += 1
            size += len(line)
            digest.update(line)
            yield row
    assert count == manifest['records'] and size == manifest['uncompressed_bytes'] <= 128*1024**2
    assert digest.hexdigest() == manifest['sha256']


def inspect(dest, row, checked):
    dest = Path(dest)
    manifest = read(dest/'fallback_manifest.json')
    assert manifest['completed'] and manifest['variant'] == row['variant']
    assert manifest['extra_range_calls'] == 0 and manifest['max_adapter_seconds'] <= .25
    streams = {s['file']:s for s in manifest['streams']}
    assert set(streams) == {'fallback.jsonl.gz', 'weapon_pipeline.jsonl.gz'}
    measurements = iter(checked_rows(dest/'fallback.jsonl.gz', streams['fallback.jsonl.gz']))
    physical = iter(rows(dest/'trace.jsonl.gz'))
    previous = next(physical)['state']
    counts = opportunities = calls = changes = 0
    first_change = None
    adapter_steps = []
    shot_history = {}
    for frame, normal in itertools.zip_longest(physical, rows(dest/'decisions.jsonl.gz')):
        assert frame is not None and normal is not None
        entries = [next(measurements) for _ in normal['agents']]
        by_name = {r['agent']:r for r in entries}
        assert len(by_name) == len(entries) and by_name.keys() == normal['agents'].keys()
        seconds = sum(r['adapter_seconds'] for r in entries)
        for name, n in normal['agents'].items():
            r = by_name[name]
            assert (r['time'], r['agent'], r['asset']) == (normal['time'], name, n['observation']['parent'])
            assert r['variant'] == row['variant']
            assert r['raw_nn_action'] == n['original_action'] == n['applied_action']
            effective = n.get('effective_deploy_action', n['applied_action'])
            assert r['effective_deploy_action'] == effective
            assert r['effective_gates'] == n['gates']
            assert r['history_unchanged'] and r['rng_unchanged'] and r['extra_range_calls'] == 0
            assert 0 <= r['adapter_seconds'] <= .25
            assert r['extra_launchable_calls'] == len(r['candidates']) <= 5
            assert r['requested_index'] == r['raw_nn_action'][0]['target']-1
            tracks = n['observation']['enemy_tracks']
            assert [c['target_truth'] for c in r['candidates']] == [t['truth'] for t in tracks]
            own = r['asset']
            history = shot_history.setdefault(own, {})
            expected_live = {name:m for name,m in previous['missiles'].items()
                if name.startswith(own+'/') and m['alive']}
            msls = r['own_observed_missiles']
            assert len({m['missile'] for m in msls}) == len(msls)
            assert {m['missile'] for m in msls} == expected_live.keys(), 'actor own missile set differs from truth diagnostic'
            for m in msls:
                assert m['alive'] and m['has_launched'] and isinstance(m['target'], dict)
                assert m['target']['truth'] == expected_live[m['missile']]['target']['truth'], 'actor missile target differs'
            engaged = {m['target']['truth'] for m in msls}
            for index, c in enumerate(r['candidates']):
                assert c['index'] == index and c['action_target'] == index+1
                assert c['selected'] == (index == r['requested_index'])
                assert c['range_source'] == 'existing_makeObs_calcRNorm_raw_double'
                assert math.isfinite(c['r_norm']) and math.isfinite(c['elapsed_since_shot'])
                assert c['shot_threshold'] == n['gate_limits']['shot_threshold']
                assert c['shot_interval'] == n['gate_limits']['shot_interval']
                assert c['max_simultaneous'] == n['gate_limits']['max_simultaneous']
                assert c['flying_missiles'] == n['gates']['flying_missiles'] == len(msls)
                truth = c['target_truth']
                assert c['history_registered'] == (truth in history)
                assert c['history_default'] == ('existing_entry' if truth in history else 'manager_epoch')
                assert math.isclose(c['elapsed_since_shot'], r['time']-history.get(truth,0.), abs_tol=1e-12, rel_tol=1e-12)
                g = c['gates']
                assert set(g) == {'track_available','mask_ok','launchable','simultaneous_ok','range_ok','interval_ok'}
                assert all(type(v) is bool for v in g.values())
                assert g['track_available']
                assert g['mask_ok'] == (n['observation']['action_mask'][0]['target'][index+1] > 0)
                assert g['range_ok'] == (c['r_norm'] <= c['shot_threshold'])
                assert g['interval_ok'] == (c['elapsed_since_shot'] >= c['shot_interval'])
                assert g['simultaneous_ok'] == (len(msls) < c['max_simultaneous'])
                assert c['all_pass'] == all(g.values())
            selected = next((c for c in r['candidates'] if c['selected']), None)
            trigger = (r['requested_index'] >= 0 and selected is not None
                and selected['gates']['launchable'] and selected['gates']['simultaneous_ok']
                and not selected['gates']['range_ok'])
            eligible = [c for c in r['candidates'] if trigger and not c['selected']
                and all(c['gates'].values()) and c['target_truth'] not in engaged]
            excluded = [c['action_target'] for c in r['candidates'] if trigger and not c['selected']
                and all(c['gates'].values()) and c['target_truth'] in engaged]
            winner = sorted(eligible, key=lambda c:(c['r_norm'], c['index']))
            chosen = winner[0]['action_target'] if winner else None
            assert r['decision'] == dict(trigger=bool(trigger), eligible_targets=[c['action_target'] for c in eligible],
                excluded_engaged_targets=excluded, chosen_target=chosen)
            expected = copy.deepcopy(r['raw_nn_action'])
            if row['variant'] == 'TF1' and chosen is not None:
                expected[0]['target'] = chosen
            assert effective == expected and r['changed'] == (effective != r['raw_nn_action']) == n['changed']
            if r['changed']:
                assert n['gates']['fire_accepted']
                changes += 1
                if first_change is None:
                    first_change = r['time']
            if selected is not None:
                applied_index = effective[0]['target']-1
                applied = r['candidates'][applied_index]
                for gate in ('launchable','simultaneous_ok','range_ok','interval_ok'):
                    if gate in n['gates']:
                        assert applied['gates'][gate] == n['gates'][gate]
                if 'r_norm' in n['gates']:
                    assert math.isclose(applied['r_norm'], n['gates']['r_norm'], abs_tol=1e-12, rel_tol=1e-12)
                if 'elapsed_since_shot' in n['gates']:
                    assert math.isclose(applied['elapsed_since_shot'], n['gates']['elapsed_since_shot'], abs_tol=1e-12, rel_tol=1e-12)
                if n['gates'].get('range_ok'):
                    history.setdefault(applied['target_truth'], 0.)
                    if n['gates']['fire_accepted']:
                        history[applied['target_truth']] = r['time']
            counts += 1
            opportunities += chosen is not None
            calls += r['extra_launchable_calls']
        adapter_steps.append(seconds)
        previous = frame['state']
    assert next(measurements, None) is None
    assert counts == checked['decision']['policy_calls']
    assert changes == checked['decision']['changed_actions'] == manifest['changed_actions']
    assert opportunities == manifest['opportunities'] and calls == manifest['extra_launchable_calls']
    assert first_change == manifest['first_change_time']
    assert adapter_steps == manifest['step_adapter_seconds']
    metrics = read(dest/'metrics.json')
    assert metrics['candidate_step_adapter_seconds'] == adapter_steps
    action_times = metrics['team_action_seconds'][row['color']]
    assert len(action_times) == len(adapter_steps)
    conservative = [a+b for a,b in zip(action_times, adapter_steps)]
    assert conservative and all(math.isfinite(v) and 0 <= v < 3 for v in conservative)
    assert metrics['cold_model_verified'] and metrics['includes_first_model_load']
    assert 0 < metrics['peak_rss_bytes'] < 7.5*1024**3
    pipeline = checked_rows(dest/'weapon_pipeline.jsonl.gz', streams['weapon_pipeline.jsonl.gz'])
    missing = 0
    for p, f in itertools.zip_longest(pipeline, rows(dest/'trace.jsonl.gz')):
        assert p is not None and f is not None
        assert p['time'] == f['state']['time'] and p['sample_interval_s'] == 3
        assert p['phase'] == ('reset' if f['kind'] == 'reset' else 'after_step')
        assert {v['asset'] for v in p['fighters']} == {f"{row['color']}/{row['color']}F{i}" for i in range(1,5)}
        for fighter in p['fighters']:
            actual = f['state']['fighters'][fighter['asset']]
            assert fighter['alive'] == actual['alive'] and fighter['remaining_missiles'] == actual['remaining_missiles']
            missing += not fighter['queue_available']
            assert fighter['queue_available'], 'required queue diagnostic missing'
            assert 0 <= len(fighter['queue']) <= fighter['capacity']
            for q in fighter['queue']:
                assert math.isclose(q['recognized_time_s']+q['age_s'], p['time'], abs_tol=1e-9)
    assert missing == manifest['pipeline_missing_samples'] == 0
    return dict(decisions=counts, opportunities=opportunities, changed_actions=changes,
        first_change_time=first_change, max_conservative_action_seconds=max(conservative),
        observed_missile_targets_verified=True, queue_missing_samples=missing)


def check_match(dest, row, anchor=None):
    checked = check_outputs(Path(dest), row)
    if row['variant'] == 'A' and anchor is not None:
        assert check_anchor(dest, anchor)
    checked['fallback'] = inspect(dest, row, checked)
    return checked


def pair_check(a, b):
    """Exact physical/NN/observation/RNG equality up to first TF1 interference."""
    a, b = Path(a), Path(b)
    assert check_pair(a, b)
    first = read(b/'fallback_manifest.json')['first_change_time']
    compared = 0
    for x, y in itertools.zip_longest(rows(a/'trace.jsonl.gz'), rows(b/'trace.jsonl.gz')):
        if x is None or y is None:
            assert first is not None
            break
        if x['kind'] == 'step' and first is not None and x['action_time'] >= first:
            assert x['action_time'] == y['action_time']
            break
        assert x == y, 'physical/NN stream differed before first interference'
        compared += 1
    for x, y in itertools.zip_longest(rows(a/'decisions.jsonl.gz'), rows(b/'decisions.jsonl.gz')):
        if x is None or y is None:
            assert first is not None
            break
        if first is not None and x['time'] > first:
            break
        assert x['time'] == y['time'] and x['agents'].keys() == y['agents'].keys()
        for name, n in x['agents'].items():
            other = y['agents'][name]
            for key in ('observation','original_action','applied_action'):
                assert n[key] == other[key], ('pre-interference mismatch', key)
    for x, y in itertools.zip_longest(rows(a/'fallback.jsonl.gz'), rows(b/'fallback.jsonl.gz')):
        if x is None or y is None:
            assert first is not None
            break
        if first is not None and x['time'] > first:
            break
        for key in ('time','agent','asset','candidates','own_observed_missiles','decision','raw_nn_action','rng_before_sha256'):
            assert x[key] == y[key], ('pre-interference measurement mismatch', key)
    if first is None:
        from compare_trace import compare
        assert compare(a, b)['matched'], 'no-change TF1 differs from baseline'
        x, y = [read(p/'0/validation_results.json') for p in (a,b)]
        assert {k:x[k] for k in ('own','status','win','loss','draw')} == {k:y[k] for k in ('own','status','win','loss','draw')}
        assert all(read(b/'fallback_manifest.json')[k] == read(a/'fallback_manifest.json')[k]
            for k in ('opportunities','changed_actions'))
    return dict(first_change_time=first, matched_before_interference=True,
        exact_physical_frames_compared=compared, full_match_equal_if_unchanged=first is None)


def verify_recovered(run, expected):
    run = Path(run)
    expected = expected if isinstance(expected, dict) else read(expected)
    spec = read(run/'comparison_spec.json')
    assert spec == expected
    assert hashlib.sha256(json.dumps({k:v for k,v in spec.items() if k!='plan_id'},
        sort_keys=True, ensure_ascii=False).encode()).hexdigest() == spec['plan_id']
    for name, h in spec['helper_sha256'].items():
        assert hashlib.sha256((run/'helpers'/name).read_bytes()).hexdigest() == h
    for name, h in spec['base_spec']['base_files'].items():
        assert hashlib.sha256((run/'payload'/name).read_bytes()).hexdigest() == h
    expected_agent = dict(spec['base_spec']['agent_files'], **{'model.pth':spec['fixed_weight_sha256'],
        'checkpoint.json':hashlib.sha256(spec['checkpoint_text']['L50'].encode()).hexdigest(),
        '__init__.py':spec['agent_sha256']['eager_dependency']})
    for name, h in expected_agent.items():
        assert hashlib.sha256((run/'payload/eval/SubmissionAgent'/name).read_bytes()).hexdigest() == h
    state = read(run/'summary.json')
    assert state['plan_id'] == spec['plan_id']
    matches = state['matches']
    for row, scheduled in zip(matches, spec['schedule']):
        assert all(row[k] == v for k,v in scheduled.items())
        assert row['candidate'] == 'L50' and row['weight_sha256'] == spec['fixed_weight_sha256']
        dest = run/row['directory']
        assert read(dest/'agent_manifest.json') == expected_agent
        checked = check_match(dest,row,spec['anchors'].get(row.get('case')))
        assert all(row[k] == v for k,v in checked.items())
        for name,h in row['files_sha256'].items():
            assert hashlib.sha256((dest/name).read_bytes()).hexdigest() == h
    assert len(matches) <= len(spec['schedule'])
    pairs = []
    for i in range(0,len(matches)-1,2):
        pairs.append(pair_check(run/matches[i]['directory'], run/matches[i+1]['directory']))
    complete = state['status'] == 'diagnostic_complete_pending_recovery' and state['error_matches'] == 0 and len(matches) == 16
    return dict(complete=complete, completed_matches=len(matches), pair_checks=pairs,
        performance_samples_added=0, auto_adopt=False,
        next_step='prepare_frozen_160_match_exploration' if complete else 'inspect_failure_no_performance_conclusion')


if __name__ == '__main__':
    import sys
    print(json.dumps(verify_recovered(sys.argv[1],sys.argv[2]),ensure_ascii=False,indent=2))
