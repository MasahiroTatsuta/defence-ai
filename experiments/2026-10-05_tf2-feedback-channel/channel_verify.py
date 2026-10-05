"""Independent channel provenance, first intervention reproduction, physical-prefix checks."""
import base64
import itertools
import math
from pathlib import Path
from channel_core import selected_history, feedback
from logits_check import decode_array
from fallback_verify import read
from shared_verify import check_match as original_check, candidate_pair, equal_full
from capture_verify import check_capture, equal_shared
from fallback_verify import rows, checked_rows


def check_match(dest,row):
    dest = Path(dest)
    mode = row['variant']
    legacy = dict(row,variant='A' if mode == 'A' else 'TF2')
    checked = check_capture(dest,legacy)
    manifest = read(dest/'channel_manifest.json')
    assert manifest['completed'] and manifest['mode'] == mode == read(dest/'channel_mode.json')
    assert manifest['only_returned_parent_shot_features'] and manifest['agent_buffer_shot_times_and_physical_fire_unchanged']
    fb = {(r['time'],r['agent']):r for r in rows(dest/'fallback.jsonl.gz')}
    decisions = {(frame['time'],name):record for frame in rows(dest/'decisions.jsonl.gz') for name,record in frame['agents'].items()}
    seen,changed_times = set(),[]
    for record in checked_rows(dest/'channel.jsonl.gz',manifest['stream']):
        key = record['time'],record['agent']
        assert key not in seen and key in decisions
        seen.add(key)
        normal = decisions[key]
        assert record['asset'] == normal['observation']['parent'] and record['nn_action'] == normal['original_action']
        assert record['mode'] == mode
        assert record['physical_state_before_sha256'] == record['physical_state_after_sha256']
        assert record['rng_before_sha256'] == record['rng_after_sha256']
        a,b = record['actual_parent'],record['nn_parent']
        assert a['shape'] == b['shape'] == [30] and a['dtype'] == b['dtype'] == '<f4'
        av,_ = decode_array(a);bv,_ = decode_array(b)
        assert all(math.isfinite(v) for v in av+bv)
        history = record['history']
        if history:
            previous = fb[(history['time'],record['agent'])]
            assert history == selected_history(previous)
            assert record['time']-history['time'] == 3.
            accepted_target = previous['effective_deploy_action'][0]['target'] if previous['effective_gates']['fire_accepted'] else 0
            assert av[3:9] == [int(i==accepted_target) for i in range(6)]
        else:
            assert record['time'] == 0 and av[3:9] == [0.]*6
        expected,changed = feedback(av,history,mode == 'TF2F')
        assert expected == bv and record['changed'] == changed
        assert normal['observation']['parent_features'] == [bv]
        ab,bb = base64.b64decode(a['bytes_base64']),base64.b64decode(b['bytes_base64'])
        assert ab[:12] == bb[:12] and ab[36:] == bb[36:]
        if changed:
            assert previous['effective_gates']['fire_accepted'] and bv[3:9] == [1,0,0,0,0,0]
            changed_times.append(record['time'])
        else: assert ab == bb
    assert seen == decisions.keys() and manifest['changed_observations'] == len(changed_times)
    assert manifest['first_change_s'] == (min(changed_times) if changed_times else None)
    nn = read(dest/'nn_validation_manifest.json')
    assert nn['completed'] and nn['invalid_calls'] == 0 and nn['legal_logits_finite'] and nn['hidden_finite']
    assert nn['only_frozen_mask_negative_inf_allowed'] and nn['checked_forward_calls'] == len(decisions)
    metrics = read(dest/'metrics.json')
    extra = metrics['channel_step_compute_seconds']
    assert extra == manifest['step_compute_seconds'] and len(extra) == len(metrics['team_action_seconds'][row['color']])
    combined = [a+b+c+d for a,b,c,d in zip(metrics['team_action_seconds'][row['color']],metrics['candidate_step_adapter_seconds'],metrics['shared_step_collection_seconds'],extra)]
    assert combined and all(math.isfinite(v) and 0 <= v < 3 for v in combined)
    checked['channel'] = dict(records=len(seen),changed_observations=len(changed_times),first_change_s=manifest['first_change_s'],
        non_shot_parent_bytes_unchanged=True,physical_buffer_and_RNG_invariants_verified=True,
        all_nn_calls_mask_and_hidden_verified=nn['checked_forward_calls'],max_conservative_action_seconds=max(combined))
    return checked


def diagnostic_pair(a,b,case,anchor,expected):
    a,b,anchor = Path(a),Path(b),Path(anchor)
    baseline = equal_shared(anchor,a)
    first = read(b/'channel_manifest.json')['first_change_s']
    assert first == case['capture_time_s'] if case['first_change_s'] is not None else first is None
    for file,time_key in (('trace.jsonl.gz','action_time'),('weapon_pipeline.jsonl.gz','time'),('decisions.jsonl.gz','time'),('fallback.jsonl.gz','time')):
        for x,y in itertools.zip_longest(rows(a/file),rows(b/file)):
            if x is None or y is None:
                assert first is not None;break
            time = x.get(time_key,-1.)
            if first is not None and time >= first: break
            if file == 'fallback.jsonl.gz':
                for r in (x,y):r.pop('adapter_seconds');r.pop('measurement_seconds')
            assert x == y, ('channel changed before next NN decision',file,time)
    if first is None: equal_shared(a,b)
    ma,mb = read(a/'feedback_capture_manifest.json'),read(b/'feedback_capture_manifest.json')
    assert {s['asset'] for s in ma['snapshots']} == {s['asset'] for s in mb['snapshots']} == set(case['capture_assets'])
    for original in ma['snapshots']:
        candidate = next(s for s in mb['snapshots'] if s['asset'] == original['asset'])
        target = next(r for r in expected if r['asset'] == original['asset'])
        assert original['observation_sha256'] == target['original']['observation_sha256']
        assert original['action'] == target['original']['action'] and original['hidden_after_sha256'] == target['original']['hidden_after_sha256']
        assert candidate['hidden_sha256'] == original['hidden_sha256'] and candidate['rng_before_sha256'] == original['rng_before_sha256']
        prediction = target['intervention']
        assert candidate['observation_sha256'] == prediction['observation_sha256'] and candidate['action'] == prediction['action']
        assert candidate['hidden_after_sha256'] == prediction['hidden_after_sha256'] and candidate['rng_after_sha256'] == prediction['rng_after_sha256']
    return dict(case=case['case'],baseline_full_anchor_equal=baseline,first_modified_input_s=first,
        physical_and_nn_prefix_equal=True,first_one_step_action_hidden_RNG_reproduced=True,
        capture_states_verified=len(ma['snapshots']),full_match_equal_if_no_fallback=first is None)


def performance_pair(a,b):
    return candidate_pair(Path(a),Path(b))
