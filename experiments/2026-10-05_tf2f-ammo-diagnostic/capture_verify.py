"""Stdlib checks; never unpickle simulator/torch objects on the Mac."""
import itertools
import math
from pathlib import Path
from shared_verify import check_match, equal_full, read, rows
from snapshot_core import sha_bytes


def check_capture(dest, row):
    dest = Path(dest)
    manifest = read(dest / 'feedback_capture_manifest.json')
    case = row['capture_case']
    assert manifest['completed'] and manifest['enabled'] == row['capture_enabled']
    assert manifest['case'] == read(dest / 'capture_case.json') == case
    assert read(dest / 'capture_enabled.json') == row['capture_enabled']
    assert manifest['preserves_original_actions'] and not manifest['additional_inference_during_match']
    assert manifest['standalone_policy_sha256'] == sha_bytes((dest / 'standalone_policy_source.py').read_bytes())
    snapshots = manifest['snapshots']
    expected = set(case['capture_assets']) if row['capture_enabled'] else set()
    assert {s['asset'] for s in snapshots} == expected and len(snapshots) == len(expected)
    decision = next(f for f in rows(dest / 'decisions.jsonl.gz') if f['time'] == case['capture_time_s'])
    for index, s in enumerate(snapshots):
        assert s['file'] == f'feedback_snapshot_{index:02d}.pkl' and s['time_s'] == case['capture_time_s']
        blob = (dest / s['file']).read_bytes()
        assert len(blob) == s['bytes'] and sha_bytes(blob) == s['sha256']
        actual = decision['agents'][s['agent']]
        assert actual['observation']['parent'] == s['asset'] and actual['original_action'] == s['action']
        assert all(isinstance(s[k], str) and len(s[k]) == 64 for k in (
            'observation_sha256', 'hidden_sha256', 'rng_before_sha256', 'rng_after_sha256'))
    checked = check_match(dest, row)
    times = manifest['compute_seconds']
    assert len(times) == checked['trace']['steps']
    assert all(math.isfinite(t) and 0 <= t < 3 for t in times)
    assert bool(any(times)) == row['capture_enabled']
    checked['feedback_capture'] = dict(snapshots=len(snapshots), preinference_rng_saved=True,
        original_actions_crosschecked=True, replay_not_yet_executed=True)
    return checked


def equal_shared(a, b):
    original = equal_full(a, b)
    for x, y in itertools.zip_longest(rows(Path(a) / 'shared_missiles.jsonl.gz'), rows(Path(b) / 'shared_missiles.jsonl.gz')):
        assert x is not None and y is not None
        # Within each match UUID -> truth was checked by shared_verify. Spelling
        # differs across processes; every other sidecar field must be identical.
        for record in (x, y):
            for key in ('missiles', 'candidates'):
                for item in record[key]:
                    item.pop('raw_target_uuid')
        assert x == y, 'shared observation replay mismatch'
    return dict(original, shared_original_stream_equal=True)
