"""Independent raw gates/geometry/NN/physical checks; stdlib only on Mac."""
import sys
if sys.version_info[:2] != (3,10):
    raise RuntimeError("EP2 raw checker requires fixed Python 3.10")

import ast
import copy
import gzip
import hashlib
import inspect as python_inspect
import itertools
import math
from pathlib import Path

import fallback_verify as original
from fallback_verify import read, rows, checked_rows
from check_outputs import check_outputs, check_pair
from compare_trace import compare
from selection_probe import choose
from nn_tree import arrays, floats, squeeze_tensors
from logits_check import inspect as inspect_logits
from trace_io import encoded
from reference_checks import reference_structure, track_structure


def internal_variant(mode):
    assert mode in ('A_reference','EP2_readonly','A','EP2')
    return 'TF1' if mode == 'EP2' else 'A'


def independent_decision(measurement, observation):
    selected = [c for c in measurement['candidates'] if c['selected']]
    trigger = measurement['requested_index'] >= 0 and bool(selected) and selected[0]['all_pass'] is True
    result = dict(trigger=trigger,eligible_targets=[],chosen_target=None,changed=False,geometry=[],reason='original_not_fireable')
    if trigger:
        escort, = [f for f in observation['friends'].values() if f['initial_missiles'] == 0]
        if not escort['alive']:
            result['reason'] = 'escort_dead'
        else:
            assert len(observation['enemy_tracks']) == len(measurement['candidates'])
            for c in measurement['candidates']:
                if c['all_pass'] is not True:continue
                t = observation['enemy_tracks'][c['index']]
                assert t['truth'] == c['target_truth']
                vectors = [t['pos'],t['vel'],escort['pos'],escort['vel']]
                assert all(len(v)==3 and all(type(x) in (int,float) and math.isfinite(x) for x in v) for v in vectors)
                assert math.isfinite(c['r_norm'])
                dx = [p-q for p,q in zip(t['pos'],escort['pos'])]
                dv = [p-q for p,q in zip(t['vel'],escort['vel'])]
                radial = 0
                for d,v in zip(dx,dv):radial += d*v
                distance = math.hypot(*dx)
                # The frozen rule specifies math.dist. Check its independent
                # norm then retain its exact float for deterministic tie ranks.
                exact = math.dist(t['pos'],escort['pos'])
                assert exact > 0 and math.isfinite(exact) and math.isclose(distance,exact,rel_tol=1e-14)
                assert math.isfinite(radial/exact)
                result['geometry'].append(dict(index=c['index'],action_target=c['action_target'],distance_m=exact,
                    range_rate_mps=radial/exact,closing=radial<0,r_norm=c['r_norm'],selected=c['selected']))
            closing = sorted((g for g in result['geometry'] if g['closing']),key=lambda g:(g['distance_m'],g['r_norm'],g['index']))
            if not closing:result['reason'] = 'no_closing_eligible_preserve_original'
            else:
                target = closing[0]['action_target']
                changed = target != selected[0]['action_target']
                result.update(eligible_targets=[g['action_target'] for g in result['geometry'] if g['closing']],chosen_target=target,
                    changed=changed,reason='closing_escort_priority' if changed else 'original_already_nearest_closing')
    assert result == choose(measurement,observation), 'independent strict-closing geometry/rank differs'
    return result


def ep2_inspector():
    source = python_inspect.getsource(original.inspect)
    start = source.index('            trigger = (')
    end = source.index('            expected = copy.deepcopy', start)
    source = source[:start]+'''            decision = independent_decision(r, n['observation'])
            chosen = decision['chosen_target']
            assert r['decision'] == decision
'''+source[end:]
    namespace = dict(original.__dict__, independent_decision=independent_decision)
    exec(compile(ast.parse(source), 'fallback_verify#EP2-independent-rule', 'exec'), namespace)
    return namespace['inspect']


def nn_rows(dest):
    dest = Path(dest)
    manifest = read(dest/'nn_evidence_manifest.json')
    assert manifest['completed'] and manifest['failed_calls'] == 0 and not manifest['additional_inference']
    assert manifest['includes_cold_start'] and manifest['evidence_saved_before_assertions']
    assert len(manifest['streams']) == 1
    pin = manifest['streams'][0]
    assert pin['file'] == 'nn_evidence.jsonl.gz'
    count = size = 0
    h = hashlib.sha256()
    with gzip.open(dest/pin['file'],'rb') as stream:
        for line in stream:
            row = __import__('json').loads(line)
            assert encoded(row)+b'\n' == line
            count += 1; size += len(line); h.update(line)
            yield row
    assert count == pin['records'] == manifest['checked_forward_calls']
    assert size == pin['uncompressed_bytes'] <= 512*1024**2 and h.hexdigest() == pin['sha256']
    assert hashlib.sha256((dest/'standalone_policy_source.py').read_bytes()).hexdigest() == manifest['standalone_policy_sha256']


def check_nn(dest, checked):
    calls = iter(nn_rows(dest))
    count = cold = post_sampling_changes = within_step_links = deployment_links = 0
    previous_hidden = {}
    model = read(Path(dest)/'nn_model_config.json')
    deployment = iter(rows(Path(dest)/'fallback.jsonl.gz'))
    for frame in rows(Path(dest)/'decisions.jsonl.gz'):
        # Encoded JSON dictionaries are sorted; match a frame by identity.
        batch = [next(calls) for _ in frame['agents']]
        by_name = {r['agent']:r for r in batch}
        assert by_name.keys() == frame['agents'].keys() and len(by_name) == len(batch)
        # Own policies are called contiguously within a team; H4/BenchMark
        # opponents consume no Python/NumPy/torch RNG. Check the actual policy
        # order, not the sorted JSON dictionary order.
        for before,after in zip(batch,batch[1:]):
            assert before['rng_after_sha256'] == after['rng_before_sha256'], 'RNG changed between own Policy calls'
            within_step_links += 1
        measured = [next(deployment) for _ in batch]
        assert {r['agent'] for r in measured} == by_name.keys()
        if batch:
            assert all(r['time'] == frame['time'] and r['rng_before_sha256'] == batch[-1]['rng_after_sha256'] for r in measured), 'post-Policy to deploy RNG differs'
            deployment_links += len(measured)
        for name, normal in frame['agents'].items():
            r = by_name[name]; f = r['forward']
            assert (r['time'],r['asset']) == (frame['time'],normal['observation']['parent'])
            assert r['action'] == normal['original_action']
            assert r['policy_observation'] == r['policy_observation_after']
            assert f['arguments_before'] == f['arguments_after']
            args = dict(f['arguments_before'][1]); output = dict(f['output'][1])
            assert squeeze_tensors(args['obs']) == r['policy_observation']
            assert squeeze_tensors(output['hidden']) == r['hidden_after']
            if name in previous_hidden:
                assert r['hidden_before'] == previous_hidden[name]
                assert squeeze_tensors(args['state']) == r['hidden_before']
            else:
                assert r['hidden_before'] == ['NoneType',None]
                assert all(v == 0. for v in floats(args['state'])), 'initial hidden not zero'
            previous_hidden[name] = r['hidden_after']
            for key in ('policy_observation','hidden_before','hidden_after'):
                list(arrays(r[key]))
            list(arrays(f['arguments_before']));list(arrays(f['output']))
            logits, hidden = floats(output['policy']), floats(output['hidden'])
            assert len(logits) == 37 and len(hidden) == 512
            diagnostic = inspect_logits(logits, f['diagnostics']['layout'], hidden)
            mapping = diagnostic['layout'];offset=0;forbidden=[]
            for head in mapping['heads']:
                assert head['start'] == offset and head['parent'] == 0
                key,size = head['head'],head['size'];offset += size
                apply_mask = model['config']['actor'][key].get('apply_mask',True)
                observation = normal['observation']
                if key == 'target' and 'enemy' in model['entity_keys'] and apply_mask:
                    mask = observation['observation_mask']['enemy']
                    assert size == 1+len(mask)
                    expected = [False]+[v!=1 for v in mask]
                elif key in observation['action_mask'][0] and apply_mask:
                    mask = observation['action_mask'][0][key];assert len(mask) == size
                    expected = [False]*size if sum(mask)==0 else [v!=1 for v in mask]
                else:expected = [False]*size
                forbidden.extend(expected)
            assert offset == 37 and forbidden == mapping['forbidden'], 'mask/logits correspondence differs'
            diagnostic['fixed_shapes_valid'] = True
            assert diagnostic == f['diagnostics'] and diagnostic['valid']
            assert f['rng_before_sha256'] == f['rng_after_sha256'], 'NN forward consumed RNG'
            if not r['cold_model']:
                assert r['rng_before_sha256'] == f['rng_before_sha256'], 'warm pre-forward RNG changed'
            # Fixed L50 calls dist.sample(False). Sampling is allowed to consume
            # RNG after forward; preserve and compare each distinct time point.
            post_sampling_changes += r['rng_after_sha256'] != f['rng_after_sha256']
            for value in (r['rng_before_sha256'],r['rng_after_sha256'],f['rng_before_sha256'],f['rng_after_sha256']):
                assert len(value) == 64 and all(c in '0123456789abcdef' for c in value)
            cold += r['cold_model'];count += 1
    assert next(calls,None) is None and next(deployment,None) is None and count == checked['decision']['policy_calls'] and cold == 1
    cpu = read(Path(dest)/'cpu_model_environment.json')
    assert cpu['torch_threads'] == 1 and cpu['deterministic_algorithms'] and cpu['cpuinfo'] and cpu['torch_config']
    return dict(checked_forward_calls=count,invalid_calls=0,cold_start_calls=cold,
                full_arguments_hidden_logits_saved=True,forward_RNG_equal_calls=count,
                post_sampling_RNG_changed_calls=post_sampling_changes,
                within_step_RNG_links_verified=within_step_links,deploy_RNG_links_verified=deployment_links)


def check_match(dest, row):
    dest = Path(dest); mode = row['variant']; legacy = dict(row,variant=internal_variant(mode))
    checked = check_outputs(dest, legacy)
    checked['fallback'] = (ep2_inspector() if mode == 'EP2' else original.inspect)(dest, legacy, checked)
    manifest = read(dest/'ep2_manifest.json')
    assert manifest['completed'] and manifest['mode'] == mode
    assert manifest['original_instrumentation_variant'] == legacy['variant']
    assert manifest['active'] == (mode == 'EP2') and manifest['original_helpers_unchanged']
    assert not manifest['enemy_roles_used'] and not manifest['additional_fallback_enabled']
    proposals = records = 0
    if mode == 'A_reference':
        assert not manifest['streams'] and manifest['records'] == manifest['proposed_changes'] == 0
    else:
        assert len(manifest['streams']) == 1 and manifest['streams'][0]['file'] == 'ep2.jsonl.gz'
        stream = iter(checked_rows(dest/'ep2.jsonl.gz',manifest['streams'][0]))
        measurements = iter(rows(dest/'fallback.jsonl.gz'))
        for frame in rows(dest/'decisions.jsonl.gz'):
            batch = [next(stream) for _ in frame['agents']]
            own = [next(measurements) for _ in frame['agents']]
            assert len({r['agent'] for r in batch}) == len(batch)
            by_name = {r['agent']:r for r in batch}; by_measurement = {r['agent']:r for r in own}
            assert by_name.keys() == by_measurement.keys() == frame['agents'].keys()
            for name, n in frame['agents'].items():
                r = by_name[name]; m = by_measurement[name]
                observation = {k:n['observation'][k] for k in ('time','parent','friends','enemy_tracks')}
                assert r['observation'] == observation and r['mode'] == mode and r['inputs_unchanged']
                assert (r['time'],r['asset']) == (frame['time'], observation['parent'])
                assert r['decision'] == independent_decision(m, observation)
                for key in ('raw_nn_action','effective_deploy_action','changed','effective_gates'):
                    assert r[key] == m[key]
                if mode != 'EP2':assert not r['changed']
                if r['decision']['reason'] in ('escort_dead','no_closing_eligible_preserve_original'):
                    assert r['effective_deploy_action'] == r['raw_nn_action'] and not r['changed']
                if r['changed']:
                    assert r['decision']['trigger'] and r['decision']['changed'] and r['effective_gates']['fire_accepted']
                records += 1;proposals += r['decision']['changed']
        assert next(stream,None) is None and next(measurements,None) is None
        assert records == checked['decision']['policy_calls'] == manifest['records']
        assert proposals == manifest['proposed_changes']
    checked['ep2'] = dict(records=records, proposed_changes=proposals, mode=mode, target_only_verified=True)
    checked['nn'] = check_nn(dest, checked)
    return checked


def same_cpu(a,b):
    ca,cb = [read(Path(p)/'cpu_model_environment.json') for p in (a,b)]
    for key in ('cpu_identity','cpu_capability','torch_threads','interop_threads','deterministic_algorithms','torch_config'):
        assert ca[key] == cb[key], ('paired CPU differs',key)


def equal_full(a,b):
    a,b = Path(a),Path(b);assert check_pair(a,b) and compare(a,b)['matched']
    for filename in ('trace.jsonl.gz','decisions.jsonl.gz','weapon_pipeline.jsonl.gz','fallback.jsonl.gz'):
        for x,y in itertools.zip_longest(rows(a/filename),rows(b/filename)):
            assert x is not None and y is not None
            if filename == 'fallback.jsonl.gz':
                for key in ('adapter_seconds','measurement_seconds'):x.pop(key);y.pop(key)
            assert x == y, ('original full-match mismatch',filename)
    for filename in ('coordinate_ids.json','decision_coordinate_ids.json','fallback_coordinate_ids.json'):
        assert reference_structure(read(a/filename)) == reference_structure(read(b/filename)), ('reference share structure differs',filename)
    assert track_structure(read(a/'track_ids.json')) == track_structure(read(b/'track_ids.json')), 'track labels differ'
    x,y = [read(p/'0/validation_results.json') for p in (a,b)]
    assert {k:x[k] for k in ('own','status','win','loss','draw')} == {k:y[k] for k in ('own','status','win','loss','draw')}
    return True


def nn_equal(a,b,first=None):
    same_cpu(a,b);count=0
    for x,y in itertools.zip_longest(nn_rows(a),nn_rows(b)):
        if x is None or y is None:
            assert first is not None;break
        if first is not None and x['time'] > first:break
        assert x == y, ('byte-exact NN mismatch',x['time'],x['asset'])
        count += 1
    return count


def performance_pair(a,b):
    a,b = Path(a),Path(b);assert check_pair(a,b)
    first = read(b/'fallback_manifest.json')['first_change_time'];compared=0
    for x,y in itertools.zip_longest(rows(a/'trace.jsonl.gz'),rows(b/'trace.jsonl.gz')):
        if x is None or y is None:
            assert first is not None;break
        if x['kind'] == 'step' and first is not None and x['action_time'] >= first:
            assert x['action_time'] == y['action_time'];break
        assert x == y, 'physical prefix differs before EP2'
        compared += 1
    for x,y in itertools.zip_longest(rows(a/'decisions.jsonl.gz'),rows(b/'decisions.jsonl.gz')):
        if x is None or y is None:
            assert first is not None;break
        if first is not None and x['time'] > first:break
        assert x['time'] == y['time'] and x['agents'].keys() == y['agents'].keys()
        for name,n in x['agents'].items():
            for key in ('observation','original_action','applied_action'):
                assert n[key] == y['agents'][name][key], ('pre-change mismatch',key)
    for x,y in itertools.zip_longest(rows(a/'fallback.jsonl.gz'),rows(b/'fallback.jsonl.gz')):
        if x is None or y is None:
            assert first is not None;break
        if first is not None and x['time'] > first:break
        for key in ('time','agent','asset','candidates','own_observed_missiles','raw_nn_action','rng_before_sha256'):
            assert x[key] == y[key], ('pre-change gates/RNG mismatch',key)
    calls = nn_equal(a,b,first)
    if first is None:
        assert compare(a,b)['matched']
        x,y=[read(p/'0/validation_results.json') for p in (a,b)]
        assert {k:x[k] for k in ('own','status','win','loss','draw')} == {k:y[k] for k in ('own','status','win','loss','draw')}
    return dict(first_change_time=first,matched_before_interference=True,
        exact_physical_frames_compared=compared,exact_nn_calls_compared=calls,full_match_equal_if_unchanged=first is None)


def diagnostic_pair(a,b,condition,anchor,phase):
    assert equal_full(a,anchor), 'source A replay mismatch'
    if phase == 1:
        assert equal_full(a,b)
        result = dict(full_original_streams_equal=True,exact_nn_calls_compared=nn_equal(a,b),
                      full_match_equal_if_unchanged=True,first_change_time=None)
    else:result = performance_pair(a,b)
    found = []
    for point in condition['checks']:
        for r in rows(Path(a)/'fallback.jsonl.gz'):
            if r['time'] != point['time_s'] or r['asset'] != point['asset']:continue
            frame = next(f for f in rows(Path(a)/'decisions.jsonl.gz') if f['time'] == point['time_s'])
            view = frame['agents'][r['agent']]['observation']
            m = {k:r[k] for k in ('requested_index','candidates')}
            o = {k:view[k] for k in ('time','parent','friends','enemy_tracks')}
            sha = hashlib.sha256(__import__('json').dumps([m,o],sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
            assert sha == point['input_sha256'], 'fixed diagnostic input differs'
            decision = independent_decision(m,o)
            category = point['category']
            if category.startswith('changed_'):assert decision['changed']
            elif category == 'single_closing_original_control':
                assert decision['reason']=='original_already_nearest_closing' and len(decision['eligible_targets'])==1
            elif category == 'no_closing_eligible_control':assert decision['reason']=='no_closing_eligible_preserve_original'
            elif category == 'target_zero_control':assert m['requested_index']<0 and not decision['trigger']
            elif category == 'original_gate_failed_control':assert m['requested_index']>=0 and not decision['trigger']
            else:raise AssertionError('unobserved category cannot be fabricated as a live diagnostic')
            found.append(point['category']);break
        else:raise AssertionError('missing fixed diagnostic anchor point')
    return dict(result,source_A_anchor_equal=True,fixed_A_points_verified=found)
