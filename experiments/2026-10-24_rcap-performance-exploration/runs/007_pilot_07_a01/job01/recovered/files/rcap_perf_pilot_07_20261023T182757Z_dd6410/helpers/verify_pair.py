"""同CPU reference/recordedの原本を逐次照合。native実行と同じPython3.10で使用。"""
from itertools import zip_longest
from pathlib import Path
import sys

from evidence import digest, encoded, read, rows, save, sha
from shadow import Assignment, nr1
from trace_io import ReferenceNormalizer


def normalizer(dest):
    n = ReferenceNormalizer(); n.ids = read(dest/'track_ids_final.json'); return n


def stream_check(dest, item):
    import gzip
    import hashlib
    h = hashlib.sha256(); count = size = 0
    with gzip.open(dest/item['file'], 'rb') as stream:
        for line in stream:
            h.update(line); size += len(line); count += 1
    assert (h.hexdigest(), count, size) == (item['sha256'], item['rows'], item['bytes'])


def compare_stream(a, b, name):
    na, nb = normalizer(a), normalizer(b)
    count = 0
    for left, right in zip_longest(rows(a/name), rows(b/name)):
        assert left is not None and right is not None, 'missing/extra record: '+name
        assert encoded(na.normalize(left)) == encoded(nb.normalize(right)), f'{name}: first mismatch at row {count}'
        count += 1
    assert count > 0 or name == 'truth_events.jsonl.gz', 'empty required stream '+name
    return count


def check_shadows(dest):
    assignment = Assignment(); li_changes = nr_changes = decisions = 0
    frame, group = None, []
    observed_deploys = set()
    def flush(group):
        for r in sorted(group, key=lambda r: r['asset']): assignment.observe(r['view'])
        for r in group:
            actual = assignment.propose(r['view'], r['original_action'],
                lambda delta: local(r, delta))
            assert encoded(actual) == encoded(r['LI1']), 'LI1 replay mismatch'
        assert sum(r['LI1']['changed'] for r in group) <= 1, 'multiple assigned changes'
    def local(r, delta):
        assert delta == r['LI1']['delta'], 'native conversion argument mismatch'
        return r['LI1']['local_direction']
    for r in rows(dest/'decisions.jsonl.gz'):
        decisions += 1
        key=(r['time'],r['agent']); assert key not in observed_deploys, 'duplicate deploy'
        observed_deploys.add(key)
        assert r['original_action'] == r['applied_action'], 'non-shadow action'
        if r['kind'] != 'L50': continue
        stamp = (r['view']['epoch'], r['time'], r['team'])
        if frame != stamp:
            if group: flush(group)
            group = []; frame = stamp
        group.append(r)
        assert r['NR1'] == nr1(r['original_action'][0]['target'], r['NR1_candidates']), 'NR1 replay mismatch'
        evaluated = set(r['gates'])
        from native_hooks import GATES
        assert set(r['not_evaluated']) == set(GATES)-evaluated
        li_changes += r['LI1']['changed']; nr_changes += r['NR1']['changed']
    if group: flush(group)
    assert decisions > 0
    expected=set()
    for r in rows(dest/'common.jsonl.gz'):
        if r['kind']=='policy' and not r['done'] and not r['action_is_none']:
            expected.add((r['time'],r['agent']))
            if r['policy_kind']=='L50':
                assert r['forward']['valid'] and r['forward']['hidden_elements']==512
    assert observed_deploys==expected, 'missing/extra native decision records'
    return dict(decisions=decisions, LI1_changes=li_changes, NR1_changes=nr_changes)


def verify_pair(a, b):
    a, b = Path(a), Path(b)
    ma, mb = read(a/'metrics.json'), read(b/'metrics.json')
    ca, cb = dict(ma['card']), dict(mb['card'])
    assert ca.pop('variant') == 'reference' and cb.pop('variant') == 'recorded' and ca == cb
    for m, dest in [(ma, a), (mb, b)]:
        assert m['completed'] and m['failure'] is None and m['shadow_only']
        assert m['python_version'][:2] == [3, 10] and m['python_executable'] == sys.executable
        assert m['pending_deploy_records'] == 0
        assert 0 < m['peak_rss_bytes'] < 7.5*1024**3
        assert len(m['cpu_affinity']) <= 4
        for c in ('Red', 'Blue'):
            for key in ('team_action_seconds', 'conservative_team_seconds'):
                from shadow import finite
                values = m[key][c]; finite(values)
                assert values and all(0 <= t < 3.0 for t in values), key+' 3 second limit'
            assert len(m['team_action_seconds'][c]) == len(m['conservative_team_seconds'][c])
        for item in m['streams']: stream_check(dest, item)
        assert read(dest/'truth_manifest.json')['completed']
        log = (dest/'match.log').read_text()
        assert not any(v in log for v in ('TimeOut', 'Traceback (most recent call last)', 'MemoryLimitExceed'))
    for key in ('python_version','python_executable','cpu_identity','cpu_affinity','worker_session','torch_config','initial_rng','final_rng'):
        assert ma[key] == mb[key], 'environment/RNG mismatch '+key
    for key in ('torch_threads','torch_interop_threads','deterministic_algorithms'):
        assert ma[key]==mb[key], 'torch execution setting mismatch '+key
    assert ma['cpu_identity']['model name'] and ma['cpu_identity']['flags']
    for key in ('initial_state_sha256', 'config_sha256', 'steps', 'frames'):
        assert read(a/'trace_manifest.json')[key] == read(b/'trace_manifest.json')[key], key
    counts = {n: compare_stream(a, b, n) for n in ('common.jsonl.gz','trace.jsonl.gz','truth_events.jsonl.gz')}
    kinds={r['policy_kind'] for r in rows(b/'common.jsonl.gz') if r['kind']=='policy' and not r['done']}
    assert kinds=={k for k in (ca['focal'],ca['opponent']) if k!='BenchMark'}, 'instrumented model missing/extra'
    if 'L50' in kinds:
        calls=[r for r in rows(b/'common.jsonl.gz') if r['kind']=='policy' and r['policy_kind']=='L50' and not r['done']]
        assert calls[0]['cold_model'] and sum(r['cold_model'] for r in calls)==1, 'missing cold call or repeated model construction'
        assert ma['torch_threads']==mb['torch_threads']==1
    assert list(rows(a/'decisions.jsonl.gz')) == [], 'reference includes candidate diagnostics'
    shadows = check_shadows(b)
    if ca['phase'] != 'cold_prefix':
        from check_result import check_result
        for dest, m in [(a, ma), (b, mb)]:
            card = dict(color=ca['color'], seed=ca['seed'])
            check_result(dest, card)
        ra, rb = read(a/'0/validation_results.json'), read(b/'0/validation_results.json')
        da, = ra['details'].values(); db, = rb['details'].values()
        fields = ('scores','endReason','numAlives','step_count','diagnostics','error','red_error_message','blue_error_message')
        assert encoded({k: da[k] for k in fields}) == encoded({k: db[k] for k in fields}), 'full result mismatch'
        assert {k: ra[k] for k in ('status','own','win','loss','draw')} == {k: rb[k] for k in ('status','own','win','loss','draw')}
    else:
        assert read(a/'trace_manifest.json')['steps'] == read(b/'trace_manifest.json')['steps'] == 1
        assert not (a/'0/validation_results.json').exists() and not (b/'0/validation_results.json').exists()
    return dict(status='passed', card=ca, compared_rows=counts, shadows=shadows,
        exact=True, float_tolerance=0, native_execution_verified=True, performance_samples_added=0,
        cpp_rng_internal_state_captured=False,
        coverage='Python/NumPy/torch RNG・NN/hidden/action・公開物理軌跡・真値イベントは厳密一致。C++内部乱数状態は直接比較しない。',
        verification_python=list(sys.version_info[:3]), verification_executable=sys.executable,
        evidence_sha256={str(p.parent.name)+'/'+p.name: sha(p) for d in (a,b) for p in d.iterdir() if p.is_file()})


if __name__ == '__main__':
    assert sys.version_info[:2] == (3,10)
    a, b, output = map(Path, sys.argv[1:]); save(output, verify_pair(a,b))
