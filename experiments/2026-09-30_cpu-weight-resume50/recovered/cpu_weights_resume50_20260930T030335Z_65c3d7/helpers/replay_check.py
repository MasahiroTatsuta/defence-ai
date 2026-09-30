"""失敗カードの再対戦は、追加の破壊済みミサイル記録以外を原本と照合する。"""
import gzip
import itertools
import json
from pathlib import Path

from check_outputs import check_pair


def read(path):
    return json.loads(Path(path).read_text())


def check_replay(original, replay):
    original, replay = Path(original), Path(replay)
    assert check_pair(original, replay), 'replay initial conditions changed'
    assert read(replay/'trace_manifest.json')['missile_recording_version'] == 2
    a, b = (read(p/'0/validation_results.json') for p in (original, replay))
    assert {k:a[k] for k in ('own','status','win','loss','draw')} == {k:b[k] for k in ('own','status','win','loss','draw')}
    a, b = next(iter(a['details'].values())), next(iter(b['details'].values()))
    assert {k:v for k,v in a.items() if k!='finishedTime'} == {k:v for k,v in b.items() if k!='finishedTime'}, 'replay result changed'
    a, b = (read(p/'decision_manifest.json') for p in (original, replay))
    assert {k:v for k,v in a.items() if k not in ('recording_seconds','note')} == {k:v for k,v in b.items() if k not in ('recording_seconds','note')}, 'policy/deploy decisions changed'
    old_seen, new_seen, first_seen = set(), set(), {}
    frames = 0
    with gzip.open(original/'trace.jsonl.gz','rt') as old, gzip.open(replay/'trace.jsonl.gz','rt') as new:
        for left, right in itertools.zip_longest(old, new):
            assert left is not None and right is not None, 'replay frame count changed'
            a, b = json.loads(left), json.loads(right)
            am, bm = a['state'].pop('missiles'), b['state'].pop('missiles')
            assert a == b, 'actions/fighter states/decisions changed'
            assert set(am) <= set(bm), 'previously recorded missile missing'
            for name, value in am.items():
                assert bm[name] == value, ('previous missile changed', name)
            for name in set(bm)-set(am):
                assert bm[name]['alive'] is False, ('unexpected live missile', name)
            for name in set(bm)-new_seen:
                first_seen[name] = dict(observed_at=b['state']['time'], state=bm[name])
            old_seen.update(am); new_seen.update(bm); frames += 1
    added = new_seen-old_seen
    assert added == {'Blue/BlueF1/Missile1'}, ('unexpected additional launch', added)
    missile = first_seen['Blue/BlueF1/Missile1']
    assert missile['observed_at'] == 219.0 and missile['state']['alive'] is False
    assert 218.0 <= missile['state']['launched_time']['value'] <= 219.0
    return dict(status='passed', frames=frames, actions_and_fighters_equal=True,
                policy_decisions_equal=True, results_equal=True, recovered_missile=missile,
                note='同じ失敗カードで記録修正以外の挙動が一致。全カードの再現保証ではない。')
