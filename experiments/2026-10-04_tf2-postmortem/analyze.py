"""Post-hoc TF2 diagnosis of verified logs; no simulation or policy change."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import csv
import gzip
import hashlib
import itertools
import json
import math
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / 'experiments/2026-10-04_tf2-recovery'
FROZEN = ROOT / 'experiments/2026-10-02_target-fallback-implementation/recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798/helpers'
sys.path.insert(0, str(FROZEN))
from fallback_core import choose

SOURCES = {}


def read(path):
    return json.loads(path.read_text())


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def pin(path, expected=None):
    h = sha(path)
    assert expected is None or h == expected, str(path)
    SOURCES[str(path.relative_to(ROOT))] = dict(sha256=h, bytes=path.stat().st_size)
    return h


def rows(path):
    with gzip.open(path, 'rt') as f:
        for line in f:
            yield json.loads(line)


def save(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def csv_save(name, data):
    assert data
    with (HERE / name).open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)


def escort(name):
    # True asset labels are only for diagnosis, never a proposed Actor input.
    return name.rsplit('/', 1)[-1] in ('RedE', 'BlueE')


def load():
    proof = read(SOURCE / 'final_recovery_verification.json')
    pin(SOURCE / 'final_recovery_verification.json')
    assert proof['status'] == 'all184_outputs_recovered_independently_raw_verified'
    assert proof['performance_matches_verified'] == 160 and proof['performance_pairs_verified'] == 80
    assert proof['errors_in_recovered_match_outputs'] == 0 and proof['selection_status'] == 'no_candidate_selected'
    aggregate = read(SOURCE / 'final_aggregate.json')
    pin(SOURCE / 'final_aggregate.json')
    assert aggregate == proof['aggregate']
    campaign = read(SOURCE / 'campaign.json')
    pin(SOURCE / 'campaign.json')
    pin(FROZEN / 'fallback_core.py', campaign['core_helper_sha256']['fallback_core.py'])
    inventories = {r['job']: r for r in proof['inventories']}
    matches = []
    for number in range(7, 27):
        job = SOURCE / f'job{number:02d}'
        report = read(job / 'recovery_report.json')
        pin(job / 'recovery_report.json', proof['reports_sha256'][str(number)])
        inv_path = job / 'recovered/inventory.json'
        pin(inv_path, inventories[number]['inventory_sha256'])
        inv = read(inv_path)
        run = job / 'recovered/files' / report['run_id']
        summary = run / 'summary.json'
        pin(summary, inv[report['run_id'] + '/summary.json']['sha256'])
        assert report['phase'] == 3 and report['error_matches'] == 0
        assert read(summary)['matches'] == report['matches']
        for r in report['matches']:
            assert r['phase'] == 3 and r['weight_sha256'] == campaign['fixed_weight_sha256']
            matches.append((r, run / r['directory']))
    assert len(matches) == len({(r['seed'], r['color'], r['opponent'], r['variant']) for r, _ in matches}) == 160
    return matches, aggregate


def inspect(row, dest):
    for name in ('fallback.jsonl.gz', 'shared_missiles.jsonl.gz', 'trace.jsonl.gz',
                 'weapon_pipeline.jsonl.gz', 'initial_config.json', 'track_ids.json'):
        pin(dest / name, row['files_sha256'][name])
    if row['variant'] == 'TF2':
        pin(dest / 'decisions.jsonl.gz', row['files_sha256']['decisions.jsonl.gz'])
    config = read(dest / 'initial_config.json')
    delays = {f"{row['color']}/{row['color']}F{i}": config['factory']['Controller'][
        f"{row['color']}Fighter{i}HumanIntervention"]['config']['delay'] for i in range(1, 5)}
    pipeline = {p['time']: {a['asset']: a for a in p['fighters']} for p in rows(dest / 'weapon_pipeline.jsonl.gz')}
    track_ids = read(dest / 'track_ids.json')
    events, commands, suppressed = [], [], []
    shadow = Counter()
    compared = policy_rows = 0
    combined = itertools.zip_longest(rows(dest / 'fallback.jsonl.gz'), rows(dest / 'shared_missiles.jsonl.gz'))
    def paired_records():
        nonlocal policy_rows
        for r, s in combined:
            assert r is not None and s is not None
            assert (r['time'], r['agent'], r['asset']) == (s['time'], s['actor'], s['asset'])
            assert s['mode'] == row['variant'] and r['rng_before_sha256'] == s['rng_before_sha256']
            own = {m['missile']: m['target']['truth'] for m in r['own_observed_missiles']}
            shared = {m['missile']: m['target']['truth'] for m in s['missiles']}
            assert all(shared.get(n) == t for n, t in own.items())
            for m in s['missiles']:
                assert m['raw_target_uuid'].startswith('UUID:') and track_ids[m['raw_target_uuid'][5:]] == m['target']['truth']
            policy_rows += 1
            yield r, s
    for t, group in itertools.groupby(paired_records(), key=lambda p: p[0]['time']):
        records = list(group)
        accepted = []
        for r, s in records:
            if r['effective_gates'].get('fire_accepted', False):
                target = next(c for c in r['candidates'] if c['action_target'] == r['effective_deploy_action'][0]['target'])
                command = dict(job=row['job'], seed=row['seed'], color=row['color'], opponent=row['opponent'],
                               variant=row['variant'], time_s=t, asset=r['asset'], target=target['target_truth'], changed=r['changed'],
                               received_own_same_target=sum(m['source'] == r['asset'] and m['target']['truth'] == target['target_truth'] for m in s['missiles']),
                               received_teammate_same_target=sum(m['source'] != r['asset'] and m['target']['truth'] == target['target_truth'] for m in s['missiles']))
                accepted.append(command)
                commands.append(command)
        for r, s in records:
            own_choice = choose(r, r['own_observed_missiles'])
            shared_choice = choose(r, s['missiles'])
            assert r['decision'] == (shared_choice if row['variant'] == 'TF2' else own_choice)
            assert set(shared_choice['eligible_targets']) <= set(own_choice['eligible_targets'])
            shadow['rows'] += 1
            shadow['own_opportunities'] += own_choice['chosen_target'] is not None
            shadow['shared_opportunities'] += shared_choice['chosen_target'] is not None
            differs = own_choice['chosen_target'] != shared_choice['chosen_target']
            shadow['shared_differs_from_own_choice'] += differs
            shadow['shared_suppresses_own_choice'] += differs and shared_choice['chosen_target'] is None
            shadow['shared_retargets_own_choice'] += differs and shared_choice['chosen_target'] is not None
            if differs:
                blocked = next(c for c in r['candidates'] if c['action_target'] == own_choice['chosen_target'])
                covered = [m for m in s['missiles'] if m['target']['truth'] == blocked['target_truth']]
                assert covered and all(m['source'] != r['asset'] for m in covered)
                suppressed.append(dict(job=row['job'], seed=row['seed'], color=row['color'], opponent=row['opponent'],
                    variant=row['variant'], time_s=t, asset=r['asset'], own_choice_target=blocked['target_truth'],
                    shared_choice_target=None if shared_choice['chosen_target'] is None else next(
                        c['target_truth'] for c in r['candidates'] if c['action_target'] == shared_choice['chosen_target']),
                    received_cover_count=len(covered), dead_source_cover=any(not m['source_alive'] for m in covered),
                    trajectory_replay_only=True, new_outcome_known=False))
            if not r['changed']:
                continue
            assert row['variant'] == 'TF2' and r['effective_gates']['fire_accepted']
            original = next(c for c in r['candidates'] if c['selected'])
            chosen = next(c for c in r['candidates'] if c['action_target'] == shared_choice['chosen_target'])
            assert chosen['all_pass'] and chosen['target_truth'] not in {m['target']['truth'] for m in s['missiles']}
            fighter = pipeline[t][r['asset']]
            pending = [(a['asset'], q) for a in pipeline[t].values() if a['asset'] != r['asset'] for q in a['queue']
                       if q['target']['truth'] == chosen['target_truth']]
            concurrent = [a for a in accepted if a['asset'] != r['asset'] and a['target'] == chosen['target_truth']]
            due = math.ceil((t + delays[r['asset']]) / 3) * 3
            follow = pipeline.get(due, {}).get(r['asset'])
            events.append(dict(job=row['job'], seed=row['seed'], color=row['color'], opponent=row['opponent'],
                time_s=t, asset=r['asset'], original_target=original['target_truth'], chosen_target=chosen['target_truth'],
                original_target_is_escort=escort(original['target_truth']), chosen_target_is_escort=escort(chosen['target_truth']),
                selected_r_norm=original['r_norm'], chosen_r_norm=chosen['r_norm'], shot_threshold=chosen['shot_threshold'],
                selected_range_margin=original['r_norm'] - original['shot_threshold'],
                own_choice_target=next(c['target_truth'] for c in r['candidates'] if c['action_target'] == own_choice['chosen_target']),
                shared_changes_own_choice=differs, received_live_missiles=len(s['missiles']),
                received_same_chosen=0, teammate_pending_same_chosen=len(pending),
                same_frame_other_accepted_same_chosen=len(concurrent), remaining_missiles=fighter['remaining_missiles'],
                queue_count=len(fighter['queue']), delay_s=delays[r['asset']], chosen_tracked_now=chosen['target_truth'] in fighter['tracked_truths'],
                ceil_due_sample_s=due, chosen_tracked_ceil_due=None if follow is None else chosen['target_truth'] in follow['tracked_truths'],
                causal_command_link_established=False))
    assert policy_rows == row['decision']['policy_calls']
    assert len(commands) == row['own_fire_commands']
    assert len(events) == row['fallback']['changed_actions']
    assert min((e['time_s'] for e in events), default=None) == row['fallback']['first_change_time']
    assert shadow['shared_opportunities' if row['variant'] == 'TF2' else 'own_opportunities'] == row['fallback']['opportunities']
    return finish_match(row, dest, pipeline, events, commands, suppressed, shadow)


def finish_match(row, dest, pipeline, events, commands, suppressed, shadow):
    by_event = {(e['time_s'], e['asset']): e for e in events}
    if row['variant'] == 'TF2':
        for frame in rows(dest / 'decisions.jsonl.gz'):
            for n in frame['agents'].values():
                event = by_event.get((frame['time'], n['observation']['parent']))
                if event:
                    assert n['changed'] and n['reason'] == 'target_fallback'
                    event['mws_count'] = n['observation']['mws_count']
                    event['own_escort_alive_observed'] = next(f['alive'] for f in n['observation']['friends'].values() if f['initial_missiles'] == 0)
    events_at = defaultdict(list)
    for e in events:
        events_at[e['time_s']].append(e)
    seen, launches, frame_count = set(), [], 0
    for frame in rows(dest / 'trace.jsonl.gz'):
        state = frame['state']
        frame_count += 1
        for name, missile in state['missiles'].items():
            if name in seen:
                continue
            seen.add(name)
            if missile['team'] == row['color']:
                target = None if missile['target'] is None else missile['target']['truth']
                assert target is not None or not missile['alive'], 'live missile target missing'
                launches.append(dict(job=row['job'], seed=row['seed'], color=row['color'], opponent=row['opponent'],
                    variant=row['variant'], missile=name, asset=name.rsplit('/', 1)[0],
                    time_s=missile['launched_time']['value'], first_sample_s=state['time'],
                    first_sample_alive=missile['alive'], target=target,
                    target_is_escort=None if target is None else escort(target)))
        for event in events_at.get(state['time'], []):
            live = [(name, missile) for name, missile in state['missiles'].items()
                    if missile['team'] == row['color'] and missile['alive'] and missile['target']['truth'] == event['chosen_target']]
            event['team_same_target_physical'] = len(live)
            event['teammate_same_target_physical'] = sum(n.rsplit('/', 1)[0] != event['asset'] for n, _ in live)
    assert frame_count == row['trace']['frames'] == len(pipeline)
    assert len(launches) == row['own_missiles_fired']
    for e in events:
        nearby = [m for m in launches if m['asset'] == e['asset'] and m['target'] == e['chosen_target']
                  and e['time_s'] < m['time_s'] <= e['time_s'] + e['delay_s'] + 3]
        e['nearby_same_asset_target_launches'] = len(nearby)
        e['nearby_launch_time_s'] = min((m['time_s'] for m in nearby), default=None)
        e['nearby_own_launch_target_unknown'] = sum(m['asset'] == e['asset'] and m['target'] is None
            and e['time_s'] < m['time_s'] <= e['time_s'] + e['delay_s'] + 3 for m in launches)
        e['nearby_other_asset_target_launches'] = sum(m['asset'] != e['asset'] and m['target'] == e['chosen_target']
             and e['time_s'] < m['time_s'] <= e['time_s'] + e['delay_s'] + 3 for m in launches)
        assert 'mws_count' in e and 'team_same_target_physical' in e
    command_groups = Counter((c['time_s'], c['target']) for c in commands)
    for c in commands:
        t = c['time_s']
        c['same_frame_other_accepted_same_target'] = command_groups[(t, c['target'])] - 1
        c['teammate_pending_same_target'] = sum(q['target']['truth'] == c['target']
            for a in pipeline[t].values() if a['asset'] != c['asset'] for q in a['queue'])
    return dict(row=row, events=events, commands=commands, launches=launches, suppressed=suppressed, shadow=dict(shadow))


def summarize(pairs):
    return dict(pairs=len(pairs), positive=sum(p['score_delta'] > 0 for p in pairs),
        negative=sum(p['score_delta'] < 0 for p in pairs), equal=sum(p['score_delta'] == 0 for p in pairs),
        changed_pairs=sum(p['changed_actions'] > 0 for p in pairs), changed_actions=sum(p['changed_actions'] for p in pairs),
        descriptive_mean_delta=sum(p['score_delta'] for p in pairs) / len(pairs) if pairs else None,
        outcome_transitions=dict(Counter(p['a_outcome'] + '->' + p['tf2_outcome'] for p in pairs)),
        total_missile_delta=sum(p['missile_delta'] for p in pairs),
        escort_saved=sum(not p['a_escort_alive'] and p['tf2_escort_alive'] for p in pairs),
        escort_lost=sum(p['a_escort_alive'] and not p['tf2_escort_alive'] for p in pairs))


def main():
    matches, aggregate = load()
    details = {}
    for i, (row, dest) in enumerate(matches, 1):
        details[(row['seed'], row['color'], row['opponent'], row['variant'])] = inspect(row, dest)
        if i % 8 == 0:
            print('原票解析:', i, '/160', flush=True)
    pairs, all_events, all_commands, all_launches, all_suppressed = [], [], [], [], []
    for key in sorted(k[:3] for k in details if k[3] == 'TF2'):
        a, b = details[(*key, 'A')], details[(*key, 'TF2')]
        first = [e for e in b['events'] if e['time_s'] == b['row']['fallback']['first_change_time']]
        pair_id = len(pairs)
        for part in (a, b):
            for collection, destination in ((part['events'], all_events), (part['commands'], all_commands),
                                            (part['launches'], all_launches), (part['suppressed'], all_suppressed)):
                for r in collection:
                    destination.append(dict(r, pair_id=pair_id))
        ar, br = a['row'], b['row']
        pairs.append(dict(pair_id=pair_id, seed=key[0], color=key[1], opponent=key[2],
            a_score=ar['score'], tf2_score=br['score'], score_delta=br['score'] - ar['score'],
            a_outcome=ar['outcome'], tf2_outcome=br['outcome'], changed_actions=len(b['events']),
            first_change_s=br['fallback']['first_change_time'],
            first_change_pending_same_target=any(e['teammate_pending_same_chosen'] for e in first),
            first_change_simultaneous_same_target=any(e['same_frame_other_accepted_same_chosen'] for e in first),
            first_change_shared_changes_own_choice=any(e['shared_changes_own_choice'] for e in first),
            first_change_mws=any(e['mws_count'] > 0 for e in first),
            first_change_escort_to_fighter=any(e['original_target_is_escort'] and not e['chosen_target_is_escort'] for e in first),
            a_escort_alive=ar['own_escort_alive'], tf2_escort_alive=br['own_escort_alive'],
            a_fighters_alive=ar['own_fighters_alive'], tf2_fighters_alive=br['own_fighters_alive'],
            a_missiles=ar['own_missiles_fired'], tf2_missiles=br['own_missiles_fired'], missile_delta=br['own_missiles_fired'] - ar['own_missiles_fired'],
            a_fire_commands=ar['own_fire_commands'], tf2_fire_commands=br['own_fire_commands'],
            a_escort_target_launches=sum(m['target_is_escort'] is True for m in a['launches']),
            tf2_escort_target_launches=sum(m['target_is_escort'] is True for m in b['launches']),
            a_unknown_target_launches=sum(m['target'] is None for m in a['launches']),
            tf2_unknown_target_launches=sum(m['target'] is None for m in b['launches']),
            changed_pending_same_target=sum(e['teammate_pending_same_chosen'] > 0 for e in b['events']),
            changed_simultaneous_same_target=sum(e['same_frame_other_accepted_same_chosen'] > 0 for e in b['events']),
            changes_without_nearby_launch=sum(e['nearby_same_asset_target_launches'] == 0 and not e['nearby_own_launch_target_unknown'] for e in b['events']),
            changed_escort_to_fighter=sum(e['original_target_is_escort'] and not e['chosen_target_is_escort'] for e in b['events']),
            a_shadow_suppressed=a['shadow']['shared_suppresses_own_choice'],
            tf2_shadow_suppressed=b['shadow']['shared_suppresses_own_choice']))
    assert len(pairs) == 80 and len(all_events) == 192
    unchanged = [p for p in pairs if p['changed_actions'] == 0]
    assert all(p['score_delta'] == 0 and p['missile_delta'] == 0 and p['a_outcome'] == p['tf2_outcome'] for p in unchanged)
    groups = {o: summarize([p for p in pairs if p['opponent'] == o]) for o in ('H4', 'BenchMark')}
    for o in groups:
        assert math.isclose(groups[o]['descriptive_mean_delta'], aggregate['comparisons'][o]['delta']['mean'], abs_tol=1e-15)
    event_totals = dict(changed_actions=len(all_events), live_same_chosen_received=sum(e['received_same_chosen'] for e in all_events),
        physical_same_chosen=sum(e['team_same_target_physical'] > 0 for e in all_events),
        pending_same_chosen=sum(e['teammate_pending_same_chosen'] > 0 for e in all_events),
        simultaneous_other_same_chosen=sum(e['same_frame_other_accepted_same_chosen'] > 0 for e in all_events),
        near_other_same_target_launch=sum(e['nearby_other_asset_target_launches'] > 0 for e in all_events),
        no_nearby_own_launch=sum(e['nearby_same_asset_target_launches'] == 0 and not e['nearby_own_launch_target_unknown'] for e in all_events),
        nearby_own_launch_target_unknown=sum(e['nearby_own_launch_target_unknown'] > 0 for e in all_events),
        not_tracked_ceil_due=sum(e['chosen_tracked_ceil_due'] is False for e in all_events),
        unknown_tracking_ceil_due=sum(e['chosen_tracked_ceil_due'] is None for e in all_events),
        mws_positive=sum(e['mws_count'] > 0 for e in all_events),
        escort_to_fighter=sum(e['original_target_is_escort'] and not e['chosen_target_is_escort'] for e in all_events),
        shared_changed_own_choice=sum(e['shared_changes_own_choice'] for e in all_events))
    command_totals, shadow_totals = {}, {}
    for variant in ('A', 'TF2'):
        commands = [c for c in all_commands if c['variant'] == variant]
        totals = Counter()
        for key, detail in details.items():
            if key[3] == variant:
                totals.update(detail['shadow'])
        shadow_totals[variant] = dict(totals)
        command_totals[variant] = dict(commands=len(commands), changed=sum(c['changed'] for c in commands),
            launch_targets_unknown=sum(m['target'] is None for m in all_launches if m['variant'] == variant),
            live_teammate_same_target=sum(c['received_teammate_same_target'] > 0 for c in commands),
            simultaneous_same_target=sum(c['same_frame_other_accepted_same_target'] > 0 for c in commands),
            pending_same_target=sum(c['teammate_pending_same_target'] > 0 for c in commands))
    flags = ('first_change_pending_same_target', 'first_change_simultaneous_same_target',
             'first_change_mws', 'first_change_escort_to_fighter')
    subgroups = {f: {str(v): summarize([p for p in pairs if p['changed_actions'] and p[f] == v])
                    for v in (False, True)} for f in flags}
    save('analysis.json', dict(status='verified_posthoc_diagnostic_only', created_at=datetime.now(timezone.utc).isoformat(),
        verified_matches=160, pair_count=80, new_matches=0, performance_samples_added=0, fixed_selection='no_candidate_selected',
        totals=summarize(pairs), by_opponent=groups, event_totals=event_totals, command_totals=command_totals,
        shadow_replay_totals=shadow_totals, posthoc_first_change_subgroups=subgroups, pairs=pairs, events=all_events,
        limitations=['Post-hoc subgroups are not candidate performance tests.',
            '192 interventions are not 192 independent matches or extra launches.',
            'Shadow TF1/TF2 choices on one trajectory do not reveal alternate outcomes.',
            'Pipeline queues and true escort labels are diagnostic only, not Actor inputs.',
            'Missiles already dead at first sample may have target=None; targets are not imputed.',
            'Same-time and nearby launches lack authoritative command IDs; association is not causality.']))
    csv_save('pairs.csv', pairs)
    csv_save('changed_events.csv', all_events)
    csv_save('fire_commands.csv', all_commands)
    csv_save('launches.csv', all_launches)
    csv_save('shadow_exclusions.csv', all_suppressed)
    save('source_verification.json', dict(status='all_consumed_sources_sha_verified', files=SOURCES,
        implementation_sha256=sha(Path(__file__)), performance_samples_added=0, local_ray_torch_simulator_started=False))
    assert not any(n == 'torch' or n == 'ray' or n.startswith('ASRCAISim1') for n in sys.modules)
    print(json.dumps(dict(totals=summarize(pairs), by_opponent=groups, event_totals=event_totals,
        command_totals=command_totals, shadow_replay_totals=shadow_totals, posthoc_first_change_subgroups=subgroups),
        ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
