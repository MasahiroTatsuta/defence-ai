"""固定Python3.10 workerで実行するNR1の境界・履歴・介入前厳密検査。"""
from itertools import zip_longest
from pathlib import Path
import sys

from evidence import encoded, read, rows, save, sha
from native_hooks import GATES
from shadow import finite, nr1
from verify_pair import normalizer, stream_check


def equal_stream(a, b, name, include=lambda r: True):
    na, nb = normalizer(a), normalizer(b)
    # 正規化のCRS割当順も全行を通して固定し、その後でprefixを取り出す。
    def selected(dest, norm):
        for row in rows(dest/name):
            value = norm.normalize(row)
            if include(row): yield value
    count = 0
    for left, right in zip_longest(selected(a,na),selected(b,nb)):
        assert left is not None and right is not None, 'prefix length mismatch '+name
        assert encoded(left) == encoded(right), f'{name}: prefix mismatch at {count}'
        count += 1
    return count


def prefix(a, b, when):
    common = lambda r: (r['kind'] == 'reset_rng' or r.get('time',float('inf')) < when or
        (r.get('time') == when and r['kind'] in ('observation','policy','actions')))
    return {name:equal_stream(a,b,name,include) for name,include in
        [('common.jsonl.gz',common),('trace.jsonl.gz',lambda r:r['state']['time'] <= when),
         ('truth_events.jsonl.gz',lambda r:r['time'] < when)]}


def check_decision(row, live):
    original, applied = row['original_action'], row['applied_action']
    assert len(original) == len(applied) == 1 and set(original[0]) == set(applied[0])
    assert {k:v for k,v in original[0].items() if k != 'target'} == {k:v for k,v in applied[0].items() if k != 'target'}
    target = int(original[0]['target']); gates = row['gates']; cfg = row['gate_config']
    assert set(row['not_evaluated']) == set(GATES)-set(gates)
    assert row['live'] is live
    assert gates['target_requested'] == (target > 0)
    candidates = row['NR1_candidates']
    if not gates['fire_accepted']:
        assert not candidates and applied == original
    else:
        assert target > 0 and row['raw_rnorm'][str(target-1)] == gates['r_norm']
        assert all(gates[k] is True for k in ('track_available','launchable','simultaneous_ok','range_ok','interval_ok'))
        assert gates['r_norm'] <= cfg['threshold'] and gates['elapsed_since_shot'] >= cfg['interval']
        assert gates['flying_missiles'] < cfg['max_simultaneous']
        tracks = row['view']['tracks'][:cfg['max_enemy']]
        assert [c['target'] for c in candidates] == list(range(1,len(tracks)+1))
        for c,t in zip(candidates,tracks):
            assert c['raw_rnorm'] == row['raw_rnorm'][str(t['index'])]
            if c['target'] == target:
                assert c['all_pass'] is True
                assert c['gates'] == {k:gates[k] for k in GATES if k in gates}
                continue
            actual = c['gates']
            expected = {'mask_ok':row['action_mask'][0]['target'][c['target']] == 1}
            passed = expected['mask_ok']
            if passed:
                assert isinstance(actual['launchable'],bool)
                expected['launchable'] = actual['launchable']; passed = actual['launchable']
            if passed:
                expected['simultaneous_ok'] = gates['flying_missiles'] < cfg['max_simultaneous']; passed = expected['simultaneous_ok']
            if passed:
                expected['range_ok'] = c['raw_rnorm'] <= cfg['threshold']; passed = expected['range_ok']
            if passed:
                age = row['last_shot_elapsed_before'].get(t['id'],row['epoch_elapsed'])
                expected['elapsed_since_shot'] = age
                expected['interval_ok'] = age >= cfg['interval']; passed = expected['interval_ok']
            assert actual == expected and c['all_pass'] == passed, 'alternative gate replay'
    proposal = nr1(target,candidates)
    assert row['NR1'] == proposal
    chosen = proposal['proposed_target'] if live else target
    assert applied[0]['target'] == chosen
    effective = chosen if gates['fire_accepted'] else 0
    assert row['effective_target'] == effective and row['native_fire_flag'] == (effective > 0)
    history = dict(row['last_shot_elapsed_before'])
    tracks = row['view']['tracks']
    if gates.get('range_ok') is True:
        history.setdefault(tracks[target-1]['id'],row['epoch_elapsed'])
    if effective:
        identity = tracks[effective-1]['id']; history[identity] = 0.
        assert row['native_target_id'] == identity
    else:
        assert row['native_target_id'] == '00000000-0000-0000-0000-000000000000'
    assert row['last_shot_elapsed_after'] == history, 'wrong-target timestamp or hidden history write'
    last = row['native_last_action'][row['asset']]
    assert len(last) == 4+cfg['max_enemy']
    assert last[3:] == [1. if i == effective else 0. for i in range(cfg['max_enemy']+1)], 'natural last action target'
    fire = row['native_decision']['Fire']
    assert fire[0] == row['native_fire_flag'] and fire[1]['truth'] == row['native_target_id']
    return bool(live and proposal['changed'])


def check_match(dest, live):
    m = read(dest/'metrics.json'); card = read(dest/'card.json')
    assert card == m['card'] and card['variant'] == ('NR1' if live else 'L50') and card['phase'] == 'pilot'
    assert m['completed'] and m['failure'] is None and m['live_nr1'] is live and m['shadow_only'] is (not live)
    assert m['pending_deploy_records'] == 0 and m['performance_samples_added'] == 0
    assert m['python_version'][:2] == [3,10] and m['python_executable'] == sys.executable
    assert m['includes_first_model_load'] and not m['model_warmup']
    assert 0 < m['peak_rss_bytes'] < 7.5*1024**3 and 0 < len(m['cpu_affinity']) <= 4
    for color in ('Red','Blue'):
        for field in ('team_action_seconds','conservative_team_seconds'):
            values = m[field][color]; finite(values)
            assert values and all(0 <= value < 3. for value in values), '3 second limit'
        assert len(m['team_action_seconds'][color]) == len(m['conservative_team_seconds'][color])
    for item in m['streams']: stream_check(dest,item)
    tm, truth = read(dest/'trace_manifest.json'),read(dest/'truth_manifest.json')
    assert tm['completed'] and truth['completed']
    stream_check(dest,dict(file='trace.jsonl.gz',sha256=tm['trace_sha256'],rows=tm['frames'],bytes=tm['uncompressed_bytes']))
    stream_check(dest,truth['events'])
    assert tm['frames'] == tm['steps']+1
    assert not any(s in (dest/'match.log').read_text() for s in ('TimeOut','Traceback (most recent call last)','MemoryLimitExceed'))
    from check_result import check_result
    check_result(dest,dict(seed=card['seed'],color=card['color']))
    policies, l50 = {}, []
    controls = {}
    for r in rows(dest/'common.jsonl.gz'):
        if r['kind'] == 'policy' and not r['done'] and not r['action_is_none']:
            key = (r['time'],r['agent']); assert key not in policies
            policies[key] = r
            if r['policy_kind'] == 'L50':
                assert r['forward']['valid'] and r['forward']['hidden_elements'] == 512
                l50.append(r)
        if r['kind'] == 'control':
            key = (r['time'],r['agent'])
            assert key not in controls
            controls[key] = r
    assert l50 and l50[0]['cold_model'] and sum(r['cold_model'] for r in l50) == 1
    decisions = {}; changes = []
    for row in rows(dest/'decisions.jsonl.gz'):
        key = (row['time'],row['agent']); assert key not in decisions
        decisions[key] = row
        assert key in policies and policies[key]['policy_kind'] == row['kind']
        assert policies[key]['action_sha256'] == row['original_action_sha256'], 'NN/deploy action differs'
        if row['kind'] != 'L50':
            assert row['original_action'] == row['applied_action']; continue
        if check_decision(row,live): changes.append(dict(time=row['time'],asset=row['asset'],agent=row['agent'],proposal=row['NR1']))
        weapon = controls[key]['commands'][row['asset']]['weapon']
        assert weapon['launch'] == row['native_fire_flag'] and weapon['target']['truth'] == row['native_target_id'], 'actual command target mismatch'
    assert set(decisions) == set(policies), 'missing/extra decision'
    assert read(dest/'metrics.json')['torch_threads'] == 1
    return m, sorted(changes,key=lambda r:(r['time'],r['asset']))


def verify_behavior(a, b, phase1=None):
    a,b = Path(a),Path(b)
    ma, _ = check_match(a,False); mb, changes = check_match(b,True)
    ca,cb = dict(ma['card']),dict(mb['card'])
    assert ca.pop('variant') == 'L50' and cb.pop('variant') == 'NR1' and ca == cb
    for key in ('python_version','python_executable','cpu_identity','cpu_affinity','worker_session','torch_config',
                'torch_threads','torch_interop_threads','deterministic_algorithms','initial_rng'):
        assert ma[key] == mb[key], 'same CPU/environment/initial RNG '+key
    assert ma['cpu_identity']['model name'] and ma['cpu_identity']['flags']
    for key in ('initial_state_sha256','config_sha256'):
        assert read(a/'trace_manifest.json')[key] == read(b/'trace_manifest.json')[key]
    when = changes[0]['time'] if changes else float('inf')
    compared = prefix(a,b,when)
    assert compared['common.jsonl.gz'] > 0 and compared['trace.jsonl.gz'] > 0
    if not changes:
        assert ma['final_rng'] == mb['final_rng']
        for name in ('common.jsonl.gz','trace.jsonl.gz','truth_events.jsonl.gz'): equal_stream(a,b,name)
        ra,rb = read(a/'0/validation_results.json'),read(b/'0/validation_results.json')
        da, = ra['details'].values(); db, = rb['details'].values()
        for field in ('scores','endReason','numAlives','step_count','diagnostics','error','red_error_message','blue_error_message'):
            assert da[field] == db[field], 'no intervention full result mismatch'
    support = None
    if ca['opponent'] == 'BenchMark':
        binding = read(a.parents[1]/'binding.json')
        event = binding['primary_events'][ca['color']]
        assert changes and (changes[0]['time'],changes[0]['asset']) == (event['time'],event['asset']), 'support live intervention missing'
        assert changes[0]['proposal']['original_target'] == event['original_target']
        assert changes[0]['proposal']['proposed_target'] == event['proposed_target']
        if phase1 is None:
            from binding import input_roots
            phase1 = input_roots(Path('/kaggle/input'),binding['phase1_proofs'])
        source = phase1[str(event['job'])]/event['match_path']
        support = {label:prefix(source,dest,event['time']) for label,dest in [('L50',a),('NR1',b)]}
    return dict(status='passed',phase=2,card=ca,live_changes=len(changes),first_change=changes[0] if changes else None,
        compared_prefix_rows=compared,phase1_support_prefix=support,exact_until_first_intervention=True,float_tolerance=0,
        targets_history_commands_checked=True,native_execution_verified=True,performance_samples_added=0,
        verification_python=list(sys.version_info[:3]),verification_executable=sys.executable,
        evidence_sha256={d.name+'/'+p.name:sha(p) for d in (a,b) for p in d.iterdir() if p.is_file()},
        cpp_rng_internal_state_captured=False)


if __name__ == '__main__':
    assert sys.version_info[:2] == (3,10)
    a,b,output = map(Path,sys.argv[1:]); save(output,verify_behavior(a,b))
