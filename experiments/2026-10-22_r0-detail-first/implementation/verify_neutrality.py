"""通常/詳細の原票を厳密比較し、実観測→指令→Shotの対応を検査。ML不要。"""
from collections import Counter
import copy
import math
from pathlib import Path
import sys
from contract import HERE, read, sha, validate_card, verify_build


def runtime_imports(root):
    runtime = Path(root) / 'build/runtime'
    sys.path.insert(0, str(runtime))
    from evidence import encoded, rows
    from check_block import stream
    from behavior_check import equal_stream
    from check_result import check_result
    from cold_gate import verify
    from nn_tree import digest, arrays
    return encoded, rows, stream, equal_stream, check_result, verify, digest, arrays


def check_decision(row):
    """追加native照会をせず、実際に通った短絡評価と自然な履歴更新を再生。"""
    if row['live'] is not False:
        raise ValueError('live intervention forbidden')
    action, = row['original_action']
    target = int(action['target'])
    tracks, gates, cfg = row['view']['tracks'], row['gates'], row['gate_config']
    expected = dict(flying_missiles=gates['flying_missiles'], target_requested=target > 0)
    if type(expected['flying_missiles']) is not int or expected['flying_missiles'] < 0:
        raise ValueError('invalid flying missile count')
    passed = target > 0
    if passed:
        expected['track_available'] = target - 1 < len(tracks)
        passed = expected['track_available']
    if passed:
        if type(gates['launchable']) is not bool:
            raise ValueError('missing actual launchable result')
        expected['launchable'] = gates['launchable']
        passed = expected['launchable']
    if passed:
        expected['simultaneous_ok'] = gates['flying_missiles'] < cfg['max_simultaneous']
        passed = expected['simultaneous_ok']
    if passed:
        rnorm = gates['r_norm']
        if not math.isfinite(rnorm):
            raise ValueError('non-finite actual range gate')
        expected.update(r_norm=rnorm, range_ok=rnorm <= cfg['threshold'])
        passed = expected['range_ok']
    history = dict(row['last_shot_elapsed_before'])
    if passed:
        identity = tracks[target - 1]['id']
        age = history.setdefault(identity, row['epoch_elapsed'])
        expected.update(elapsed_since_shot=age, interval_ok=age >= cfg['interval'])
        passed = expected['interval_ok']
        if passed:
            history[identity] = 0.0
    expected['fire_accepted'] = passed
    if gates != expected or history != row['last_shot_elapsed_after']:
        raise ValueError('actual gate/history replay mismatch')
    ordered = ('target_requested', 'track_available', 'launchable', 'simultaneous_ok',
               'r_norm', 'range_ok', 'elapsed_since_shot', 'interval_ok', 'fire_accepted')
    if row['not_evaluated'] != [k for k in ordered if k not in gates]:
        raise ValueError('short-circuited gate misclassified')
    effective = target if passed else 0
    if row['effective_target'] != effective or row['native_fire_flag'] != passed:
        raise ValueError('command does not match actual gates')
    identity = tracks[target - 1]['id'] if passed else '00000000-0000-0000-0000-000000000000'
    if row['native_target_id'] != identity or row['native_decision']['Fire'][0] != passed or row['native_decision']['Fire'][1]['truth'] != identity:
        raise ValueError('actual native target differs')
    last = row['native_last_action'][row['asset']]
    if len(last) != 4 + cfg['max_enemy'] or last[3:] != [float(i == effective) for i in range(cfg['max_enemy'] + 1)]:
        raise ValueError('natural previous-action observation changed')


def verify_pair(left, right, root=HERE):
    root = Path(root)
    plan = verify_build(root)
    encoded, rows, stream, equal_stream, check_result, cold, digest, arrays = runtime_imports(root)
    destinations = [Path(left), Path(right)]
    cards = [read(p / 'card.json') for p in destinations]
    for c in cards:
        validate_card(c, plan)
    if [c['measurement'] for c in cards] != ['baseline', 'detail'] or cards[0]['block_id'] != cards[1]['block_id']:
        raise ValueError('complete ordered normal/detail pair required')
    meta = [read(p / 'metrics.json') for p in destinations]
    gates, common = [], []
    for path, card, m in zip(destinations, cards, meta):
        if m['card'] != card or not m['completed'] or m['failure'] is not None or m['live_nr1'] or m['pending_deploy_records']:
            raise ValueError('failed or modified match')
        check_result(path, card)
        gates.append(cold(m))
        if m['performance_samples_added'] != 0 or m['torch_threads'] != 1:
            raise ValueError('diagnostic execution setting differs')
        op = card['opponent'] if card['opponent'] in ('C0', 'A25', 'B26') else 'C0'
        binding = read(root / 'binding.json')
        if m['projection_sha256'] != {'PoolFocal': plan['selected_members'], 'PoolOpponent': binding['packages'][op]['members']}:
            raise ValueError('fixed focal/opponent bytes differ')
        if {x['file'] for x in m['streams']} != {'common.jsonl.gz', 'decisions.jsonl.gz'} or len(m['streams']) != 2:
            raise ValueError('missing/duplicate evidence streams')
        for item in m['streams']:
            stream(path / item['file'], item)
        t, truth = read(path / 'trace_manifest.json'), read(path / 'truth_manifest.json')
        if not t['completed'] or not truth['completed']:
            raise ValueError('incomplete physical evidence')
        stream(path / 'trace.jsonl.gz', dict(frames=t['frames'], bytes=t['uncompressed_bytes'], sha256=t['trace_sha256']))
        stream(path / 'truth_events.jsonl.gz', truth['events'])
        stream(path / 'shot_links.jsonl.gz', truth['shot_links'])
        common.append(list(rows(path / 'common.jsonl.gz')))
        if any(r['kind'] in ('policy_failure', 'invalid_nn') for r in common[-1]):
            raise ValueError('invalid NN evidence')
        calls = [r for r in common[-1] if r['kind'] == 'policy' and r['policy_kind'] == 'L50' and not r['done']]
        if not calls or any(not r.get('forward', {}).get('valid') or r['forward']['hidden_elements'] != 512 or
                            sum(r['forward']['counts'].values()) != 37 for r in calls):
            raise ValueError('missing NN/hidden health evidence')
        colors = [card['color']] if card['opponent'] == 'H4' else ['Red', 'Blue']
        for color in ('Red', 'Blue'):
            if not any(r['kind'] == 'policy' and not r['done'] and r['agent'].startswith(color) for r in common[-1]):
                raise ValueError('missing instrumented team')
        if len([r for r in common[-1] if r['kind'] == 'reset_rng']) != 1:
            raise ValueError('one fresh reset RNG record required')
        for color in colors:
            if sum(r['cold_model'] for r in calls if r['agent'].startswith(color)) != 1:
                raise ValueError('missing/repeated cold model per team')
        reward_steps = [r for r in common[-1] if r['kind'] == 'step_return']
        policy_rewards = [r for r in common[-1] if r['kind'] == 'policy_reward']
        policy_calls = [r for r in common[-1] if r['kind'] == 'policy']
        if len(reward_steps) != t['steps'] or not reward_steps or len(policy_rewards) != len(policy_calls):
            raise ValueError('missing returned/consumed reward evidence')
        if [(r['time'], r['agent']) for r in policy_rewards] != [(r['time'], r['agent']) for r in policy_calls]:
            raise ValueError('policy reward sequence differs')
        all_physical = list(rows(path / 'trace.jsonl.gz'))
        if len(all_physical) != t['frames'] or t['frames'] != t['steps'] + 1 or all_physical[0]['kind'] != 'reset':
            raise ValueError('missing/extra physical reset frame')
        if __import__('hashlib').sha256(encoded(all_physical[0]['state'])).hexdigest() != t['initial_state_sha256']:
            raise ValueError('initial physical frame hash differs')
        physical = all_physical[1:]
        if any(r['kind'] != 'step' or r['index'] != i for i, r in enumerate(physical, 1)):
            raise ValueError('physical step sequence differs')
        if [(r['action_time'], r['time']) for r in reward_steps] != [(r['action_time'], r['state']['time']) for r in physical]:
            raise ValueError('returned reward step misaligned')
        config = read(path / 'initial_config.json')
        config_hash = __import__('hashlib').sha256(encoded({k: config[k] for k in ('manager', 'factory')})).hexdigest()
        if config_hash != t['config_sha256']:
            raise ValueError('initial config manifest differs')
    for key in ('python_version', 'python_executable', 'cpu_identity', 'cpu_affinity', 'worker_session',
                'torch_config', 'torch_threads', 'torch_interop_threads', 'deterministic_algorithms',
                'initial_rng', 'final_rng', 'projection_sha256'):
        if meta[0][key] != meta[1][key]:
            raise ValueError('same CPU/environment/RNG/package mismatch: ' + key)
    if not meta[0]['cpu_identity']['model name'] or not meta[0]['cpu_identity']['flags']:
        raise ValueError('missing CPU identity')
    traces = [read(p / 'trace_manifest.json') for p in destinations]
    for key in ('initial_state_sha256', 'config_sha256', 'steps', 'frames'):
        if traces[0][key] != traces[1][key]:
            raise ValueError('physical/config trace mismatch: ' + key)
    exact = {name: equal_stream(*destinations, name) for name in (
        'common.jsonl.gz', 'trace.jsonl.gz', 'truth_events.jsonl.gz', 'shot_links.jsonl.gz')}
    if any(True for _ in rows(destinations[0] / 'decisions.jsonl.gz')):
        raise ValueError('baseline must not contain detailed instrumentation')
    diagnostic = check_detail(destinations[1], cards[1], common[1], rows, digest, arrays)
    terminal = [copy.deepcopy(read(p / '0/validation_results.json')) for p in destinations]
    wall = []
    for result in terminal:
        detail, = result['details'].values()
        elapsed = detail.pop('finishedTime')
        if not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError('invalid wall time')
        wall.append(elapsed)
    if encoded(terminal[0]) != encoded(terminal[1]):
        raise ValueError('terminal result mismatch beyond wall time')
    source, = [c for c in plan['source_cases'] if c['card_id'] == cards[0]['source_card_id']]
    current, = terminal[0]['details'].values()
    current_result = 'win' if terminal[0]['win'] else 'loss' if terminal[0]['loss'] else 'draw'
    reproduction = dict(source_card_id=source['card_id'], original_result=source['result'],
        current_result=current_result, original_score=source['score'], current_score=current['scores'][cards[0]['color']],
        original_own_alives=source['own_alives'], current_own_alives=current['numAlives'][cards[0]['color']],
        original_escort_hit_time=source['own_escort_first_hit_time'], current_escort_hit_time=diagnostic['own_escort_first_hit'],
        original_loss_outcome_repeated=current_result == 'loss',
        source_case_full_replay_verified=False, not_required_for_neutrality=True)
    return dict(status='passed', block_id=cards[0]['block_id'], plan_sha256=sha(root / 'plan.json'),
                exact_stream_rows=exact, diagnostic=diagnostic, cold_timing=gates,
                original_case_comparison=reproduction,
                finished_wall_seconds=wall, nn_behavior_tolerance=0, same_cpu=True,
                returned_rewards_exact=True, cpp_rng_internal_state_captured=False,
                performance_samples_added=0, raw_result_hashes=[sha(p / '0/validation_results.json') for p in destinations])


def pilot_delays(config, assets):
    """実際のAssets→機体model→pilot modelを辿る。未知の設定は推測しない。"""
    def merge(left, right):
        out = copy.deepcopy(left)
        for key, value in right.items():
            out[key] = merge(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else copy.deepcopy(value)
        return out
    def resolve(category, name, visited=()):
        if name in visited:
            raise ValueError('cyclic factory model')
        value = config['factory'][category][name]
        base = resolve(category, value['model'], visited + (name,)) if 'model' in value else {}
        return merge(base, {k: v for k, v in value.items() if k != 'model'})
    found = {}
    for team in ('Red', 'Blue'):
        for group in config['manager']['Assets'][team]['elements']:
            if group.get('type') != 'group' or 'names' not in group:
                continue
            for name, element in zip(group['names'], group['elements']):
                asset = team + '/' + name
                if asset not in assets:
                    continue
                dispatch = config['manager']['AssetConfigDispatcher'][element['alias']]
                if group.get('order') != 'fixed' or dispatch.get('order') != 'fixed':
                    raise ValueError('non-fixed asset dispatch unsupported')
                selected = dispatch['elements'][element['index']]
                fighter = resolve('PhysicalAsset', selected['model'])
                pilot = resolve('Controller', fighter['config']['pilot']['model'])
                delay = pilot['config']['delay']
                if pilot['class'] != 'HumanIntervention' or type(delay) not in (float, int) or not math.isfinite(delay) or delay < 0:
                    raise ValueError('unsupported native pilot delay')
                if asset in found:
                    raise ValueError('duplicate native asset binding')
                found[asset] = delay
    if set(found) != set(assets):
        raise ValueError('missing native pilot delay binding')
    return found


def match_shot_commands(decisions, links, delays, own):
    """HumanInterventionの保存済み遅延と厳密一致する指令を一意に結ぶ。"""
    joined, used = [], set()
    for link in links:
        if link['team'] != own:
            continue
        candidates = [(key, d) for key, d in decisions.items()
                      if d['asset'] == link['shooter'] and d['native_fire_flag'] is True
                      and d['native_target_id'] == link['target'] and d['time'] <= link['action_time']
                      and d['time'] + delays[d['asset']] == link['time']]
        if len(candidates) != 1 or candidates[0][0] in used:
            raise ValueError('actual Shot has no unique delay-bound accepted command')
        key, decision = candidates[0]
        used.add(key)
        joined.append(dict(missile=link['missile'], shooter=link['shooter'], target=link['target'],
            command_time=decision['time'], event_step_action_time=link['action_time'],
            shot_time=link['time'], native_pilot_delay=delays[link['shooter']]))
    return joined, used


def check_detail(path, card, common, rows, digest, arrays):
    calls = {(r['time'], r['agent']): r for r in common if r['kind'] == 'policy' and r['policy_kind'] == 'L50'
             and r['agent'].startswith(card['color']) and not r['done'] and not r['action_is_none']}
    controls = {(r['time'], r['agent']): r for r in common if r['kind'] == 'control'}
    common_obs = {(r['time'], r['agent']): r['observation_sha256'] for r in common if r['kind'] == 'observation'}
    observations, forwards, decisions = {}, set(), {}
    for row in rows(path / 'decisions.jsonl.gz'):
        key = (row['time'], row['agent'])
        if not row['agent'].startswith(card['color']):
            raise ValueError('detail outside focal team')
        if row['kind'] == 'observation_detail':
            if key in observations or digest(row['observation']) != row['observation_sha256'] or common_obs.get(key) != row['observation_sha256']:
                raise ValueError('duplicate/changed detailed observation')
            list(arrays(row['observation']))
            observations[key] = row
        elif row['kind'] == 'nn_detail':
            if key in forwards or key not in calls:
                raise ValueError('extra/repeated NN forward')
            actual = calls[key]['forward']
            if digest(row['inputs']) != actual['inputs'] or digest(row['output']) != actual['output'] or row['rng_before'] != actual['rng_before'] or row['rng_after'] != actual['rng_after']:
                raise ValueError('detailed NN bytes/RNG differ from executed forward')
            list(arrays(row['inputs'])); list(arrays(row['output']))
            forwards.add(key)
        elif row['kind'] == 'mission_decision':
            if key in decisions or key not in calls or key not in observations:
                raise ValueError('missing/duplicate decision source')
            if row['original_action_sha256'] != calls[key]['action_sha256'] or row['observation_sha256'] != calls[key]['observation_sha256'] or observations[key]['observation_sha256'] != calls[key]['observation_sha256'] or row['view'] != observations[key]['view']:
                raise ValueError('NN/action/observation join differs')
            check_decision(row)
            weapon = controls[key]['commands'][row['asset']]['weapon']
            if weapon['launch'] != row['native_fire_flag'] or weapon['target']['truth'] != row['native_target_id']:
                raise ValueError('actual control command differs')
            decisions[key] = row
        else:
            raise ValueError('unexpected detail row kind')
    if not calls or set(calls) != forwards or set(calls) != set(decisions):
        raise ValueError('missing/extra focal NN/deploy coverage')
    ids, roles = read(path / 'track_ids_final.json'), read(path / 'truth_roles.json')
    own = card['color']; foe = 'Blue' if own == 'Red' else 'Red'
    own_escort, = [n for n, role in roles.items() if role == 'escort' and n.startswith(own + '/')]
    enemy_escort, = [n for n, role in roles.items() if role == 'escort' and n.startswith(foe + '/')]
    shots = [r for r in rows(path / 'truth_events.jsonl.gz') if r['kind'] == 'Shot']
    links = list(rows(path / 'shot_links.jsonl.gz'))
    if [{k: v for k, v in link.items() if k != 'action_time'} for link in links] != shots:
        raise ValueError('Shot/context event coverage differs')
    by_step = {(r['time'], r['asset']): r for r in decisions.values()}
    delays = pilot_delays(read(path / 'initial_config.json'), {r['asset'] for r in decisions.values()})
    shot_commands, used_commands = match_shot_commands(by_step, links, delays, own)
    launched = len(shot_commands)
    first_seen, first_nn, first_selected, first_accepted = {}, {}, {}, {}
    failures = Counter()
    for r in decisions.values():
        for track in r['view']['tracks']:
            name = ids.get(track['id'], track['id'])
            first_seen[name] = min(first_seen.get(name, r['time']), r['time'])
            if track['index'] < r['gate_config']['max_enemy']:
                first_nn[name] = min(first_nn.get(name, r['time']), r['time'])
        target = int(r['original_action'][0]['target'])
        if target > 0 and target <= len(r['view']['tracks']):
            track = r['view']['tracks'][target - 1]
            name = ids.get(track['id'], track['id'])
            first_selected[name] = min(first_selected.get(name, r['time']), r['time'])
            if r['native_fire_flag']:
                first_accepted[name] = min(first_accepted.get(name, r['time']), r['time'])
        failed = next((k for k in ('target_requested', 'track_available', 'launchable', 'simultaneous_ok', 'range_ok', 'interval_ok')
                       if r['gates'].get(k) is False), 'accepted')
        failures[failed] += 1
    hits = [r for r in rows(path / 'truth_events.jsonl.gz') if r['kind'] == 'Hit' and r['target'] == own_escort]
    fatal = min(hits, key=lambda r: r['time']) if hits else None
    fatal_shot = next((r for r in shots if fatal and r['missile'] == fatal['missile']), None)
    shooter = fatal_shot['shooter'] if fatal_shot else None
    first_escort_shot = min((r['time'] for r in shots if r['team'] == own and ids.get(r['target'], r['target']) == enemy_escort), default=None)
    return dict(focal_decisions=len(decisions), full_forwards=len(forwards), observation_records=len(observations),
                actual_focal_shots=launched, command_records_with_actual_shot=len(used_commands), gate_counts=dict(failures),
                shot_command_links=shot_commands, native_pilot_delays=delays,
                accepted_commands_without_observed_shot=sum(r['native_fire_flag'] for r in decisions.values()) - len(used_commands),
                delayed_command_join='unique exact command_time + configured native delay == Shot time; no tolerance',
                enemy_escort=dict(first_shared_track=first_seen.get(enemy_escort), first_nn_slot=first_nn.get(enemy_escort),
                    first_selected=first_selected.get(enemy_escort), first_accepted_command=first_accepted.get(enemy_escort),
                    first_actual_shot=first_escort_shot),
                own_escort_first_hit=fatal['time'] if fatal else None,
                fatal_shooter=dict(name=shooter, first_shared_track=first_seen.get(shooter), first_nn_slot=first_nn.get(shooter),
                    first_selected=first_selected.get(shooter), first_accepted_command=first_accepted.get(shooter),
                    fatal_launch_time=fatal_shot['time'] if fatal_shot else None),
                true_roles_used_only_in_postprocessing=True, first_track_is_not_guaranteed_intercept_opportunity=True)


if __name__ == '__main__':
    import argparse
    from contract import save
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--detail', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists() or any(p.resolve() in args.out.resolve().parents for p in (args.baseline, args.detail)):
        raise ValueError('write a fresh report outside immutable original directories')
    save(args.out, verify_pair(args.baseline, args.detail))
