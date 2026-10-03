"""Post-hoc review of the already verified 160 games. Standard library only."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import csv
import gzip
import hashlib
import itertools
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CAMPAIGN = ROOT / 'experiments/2026-10-03_tf1-image-pinned-parallel'
LEGACY = ROOT / 'experiments/2026-10-03_tf1-resumption'
FRESH = ROOT / 'experiments/2026-10-02_tf1-fresh'
SOURCES = {}


def read(path):
    return json.loads(path.read_text())


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def pin(path, expected=None):
    value = sha(path)
    assert expected is None or value == expected, str(path)
    SOURCES[str(path.relative_to(ROOT))] = dict(sha256=value, bytes=path.stat().st_size)
    return value


def stream(path):
    with gzip.open(path, 'rt') as source:
        for line in source:
            yield json.loads(line)


def save(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def csv_save(name, rows):
    assert rows
    with (HERE / name).open('w', encoding='utf-8-sig', newline='') as dest:
        writer = csv.DictWriter(dest, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def escort(name):
    # Diagnostic truth labels only, never a proposed policy input.
    return name.rsplit('/', 1)[-1] in ('RedE', 'BlueE')


def load_matches():
    verified_path = CAMPAIGN / 'final_recovery_verification.json'
    verified = read(verified_path); pin(verified_path)
    assert verified['status'] == 'full_160_raw_independently_verified'
    assert verified['total_raw_verified_matches'] == 160
    assert verified['total_verified_pairs'] == 80 and verified['resumption_match_errors'] == 0
    aggregate_path = CAMPAIGN / 'final_aggregate.json'
    pin(aggregate_path, verified['aggregate_sha256'])
    aggregate = read(aggregate_path)
    assert aggregate['primary'] == 'no_candidate_selected'
    legacy_path = LEGACY / 'legacy_import.json'; pin(legacy_path)
    old = read(legacy_path)
    assert old['status'] == 'legacy_prefix_revalidated' and len(old['matches']) == 12
    pin(FRESH / 'part1_recovery_inventory.json', old['source_inventory_sha256'])
    original_run = FRESH / 'part1_recovered/files' / old['matches'][0]['provenance']['run_id']
    matches = [(r, original_run / r['directory']) for r in old['matches']]
    for b in verified['batches']:
        d = CAMPAIGN / f"batch{b['batch']:02d}"
        report_path = d / 'recovery_report.json'; pin(report_path, b['recovery_report_sha256'])
        pin(d / 'recovered/inventory.json', b['inventory_sha256'])
        run = d / 'recovered/files' / b['run_id']
        pin(run / 'summary.json', b['summary_sha256'])
        matches.extend((r, run / r['directory']) for r in read(report_path)['matches'])
    assert [r['original_index'] for r, _ in matches] == list(range(160))
    assert len({(r['seed'], r['color'], r['opponent'], r['variant']) for r, _ in matches}) == 160
    assert all(r['weight_sha256'] == verified['fixed_weight_sha256'] for r, _ in matches)
    return matches, aggregate


def inspect_match(row, dest):
    names = ['trace.jsonl.gz']
    if row['variant'] == 'TF1':
        names += ['fallback.jsonl.gz', 'decisions.jsonl.gz', 'weapon_pipeline.jsonl.gz', 'initial_config.json']
    for name in names:
        pin(dest / name, row['files_sha256'][name])
    events = []
    if row['variant'] == 'TF1':
        for t, grouped in itertools.groupby(stream(dest / 'fallback.jsonl.gz'), key=lambda r: r['time']):
            group = list(grouped)
            for r in group:
                if not r['changed']: continue
                selected = next(c for c in r['candidates'] if c['selected'])
                chosen = next(c for c in r['candidates'] if c['action_target'] == r['decision']['chosen_target'])
                assert r['decision']['trigger'] and chosen['all_pass'] and r['effective_gates']['fire_accepted']
                assert chosen['target_truth'] not in {m['target']['truth'] for m in r['own_observed_missiles']}
                teammate = [m for other in group if other['asset'] != r['asset']
                            for m in other['own_observed_missiles'] if m['target']['truth'] == chosen['target_truth']]
                eligible = [c for c in r['candidates'] if c['action_target'] in r['decision']['eligible_targets']]
                observed_union = {m['target']['truth'] for other in group for m in other['own_observed_missiles']}
                alternate = [c for c in eligible if c['target_truth'] not in observed_union]
                alternate = min(alternate, key=lambda c: (c['r_norm'], c['index'])) if alternate else None
                events.append(dict(original_index=row['original_index'], seed=row['seed'], color=row['color'],
                    opponent=row['opponent'], time_s=t, asset=r['asset'],
                    original_target=selected['target_truth'], original_target_is_escort=escort(selected['target_truth']),
                    chosen_target=chosen['target_truth'], chosen_target_is_escort=escort(chosen['target_truth']),
                    selected_r_norm=selected['r_norm'], chosen_r_norm=chosen['r_norm'],
                    shot_threshold=chosen['shot_threshold'], shot_interval_s=chosen['shot_interval'],
                    teammate_same_target_observed_union=len(teammate),
                    union_filtered_choice=None if alternate is None else alternate['target_truth'],
                    union_filtered_action_differs=alternate is None or alternate['target_truth'] != chosen['target_truth'],
                    actor_shared_target_visibility_verified=False, causal_command_link_established=False))
        assert len(events) == row['fallback']['changed_actions']
        assert (min((e['time_s'] for e in events), default=None)) == row['fallback']['first_change_time']
        by_key = {(e['time_s'], e['asset']): e for e in events}; assert len(by_key) == len(events)
        for frame in stream(dest / 'decisions.jsonl.gz'):
            for record in frame['agents'].values():
                key = frame['time'], record['observation']['parent']
                if key not in by_key: continue
                event = by_key[key]; obs = record['observation']
                assert record['changed'] and record['reason'] == 'target_fallback'
                event['mws_count'] = obs['mws_count']
                event['own_escort_alive_observed'] = next(v['alive'] for v in obs['friends'].values() if v['initial_missiles'] == 0)
        config = read(dest / 'initial_config.json')
        delays = {f"{row['color']}/{row['color']}F{i}": config['factory']['Controller'][f"{row['color']}Fighter{i}HumanIntervention"]['config']['delay'] for i in range(1, 5)}
        pipeline = {f['time']: {a['asset']: a for a in f['fighters']} for f in stream(dest / 'weapon_pipeline.jsonl.gz')}
        for e in events:
            fighter = pipeline[e['time_s']][e['asset']]; assert fighter['queue_available']
            e.update(remaining_missiles=fighter['remaining_missiles'], queue_count=len(fighter['queue']),
                     delay_s=delays[e['asset']], chosen_tracked_now=e['chosen_target'] in fighter['tracked_truths'])
            future = math.ceil((e['time_s'] + e['delay_s']) / 3) * 3
            follow = pipeline.get(future, {}).get(e['asset'])
            e['ceil_due_sample_s'] = future
            e['chosen_tracked_ceil_due'] = None if follow is None else e['chosen_target'] in follow['tracked_truths']
    events_at = defaultdict(list)
    for e in events: events_at[e['time_s']].append(e)
    launches, seen = [], set(); frames = 0
    for frame in stream(dest / 'trace.jsonl.gz'):
        state = frame['state']; frames += 1
        for name, missile in state['missiles'].items():
            if name in seen: continue
            seen.add(name)
            if missile['team'] != row['color']: continue
            launches.append(dict(missile=name, asset=name.rsplit('/', 1)[0],
                time_s=missile['launched_time']['value'], first_sample_s=state['time'],
                target=missile['target']['truth'], target_is_escort=escort(missile['target']['truth'])))
        for e in events_at.get(state['time'], []):
            missiles = [(n, m) for n, m in state['missiles'].items() if m['alive'] and m['team'] == row['color']
                        and m['target']['truth'] == e['chosen_target']]
            e['team_same_target_physical'] = len(missiles)
            e['teammate_same_target_physical'] = sum(n.rsplit('/', 1)[0] != e['asset'] for n, _ in missiles)
            assert all(n.rsplit('/', 1)[0] != e['asset'] for n, _ in missiles)
    assert frames == row['trace']['frames'] and len(launches) == row['own_missiles_fired']
    for e in events:
        nearby = [m for m in launches if m['asset'] == e['asset'] and m['target'] == e['chosen_target']
                  and e['time_s'] < m['time_s'] <= e['time_s'] + e['delay_s'] + 3]
        e['nearby_same_asset_target_launches'] = len(nearby)
        e['nearby_launch_time_s'] = None if not nearby else min(m['time_s'] for m in nearby)
        assert 'mws_count' in e and 'team_same_target_physical' in e
    return events, launches


def summarize(pairs):
    return dict(pairs=len(pairs), positive=sum(p['score_delta'] > 0 for p in pairs),
        negative=sum(p['score_delta'] < 0 for p in pairs), equal=sum(p['score_delta'] == 0 for p in pairs),
        changed_pairs=sum(p['changed_actions'] > 0 for p in pairs), changes=sum(p['changed_actions'] for p in pairs),
        descriptive_mean_delta=sum(p['score_delta'] for p in pairs) / len(pairs) if pairs else None,
        outcome_transitions=dict(Counter(p['a_outcome'] + '->' + p['tf1_outcome'] for p in pairs)),
        escort_saved=sum(not p['a_escort_alive'] and p['tf1_escort_alive'] for p in pairs),
        escort_lost=sum(p['a_escort_alive'] and not p['tf1_escort_alive'] for p in pairs),
        mean_missile_delta=sum(p['missile_delta'] for p in pairs) / len(pairs) if pairs else None)


def main():
    matches, aggregate = load_matches()
    details = {}; all_events = []
    for number, (row, dest) in enumerate(matches, 1):
        events, launches = inspect_match(row, dest)
        details[(row['seed'], row['color'], row['opponent'], row['variant'])] = row, events, launches
        all_events.extend(events)
        if number % 8 == 0: print('原票解析:', number, '/ 160', flush=True)
    pairs = []
    for row, _ in matches:
        if row['variant'] != 'TF1': continue
        key = row['seed'], row['color'], row['opponent']
        a, _, a_launches = details[(*key, 'A')]
        tf, events, tf_launches = details[(*key, 'TF1')]
        first = [e for e in events if e['time_s'] == tf['fallback']['first_change_time']]
        pairs.append(dict(seed=row['seed'], color=row['color'], opponent=row['opponent'],
            a_index=a['original_index'], tf1_index=tf['original_index'],
            a_score=a['score'], tf1_score=tf['score'], score_delta=tf['score']-a['score'],
            a_outcome=a['outcome'], tf1_outcome=tf['outcome'], changed_actions=len(events),
            first_change_s=tf['fallback']['first_change_time'],
            first_change_teammate_covered_physical=any(e['teammate_same_target_physical'] > 0 for e in first),
            first_change_teammate_covered_observed_union=any(e['teammate_same_target_observed_union'] > 0 for e in first),
            first_change_mws=any(e['mws_count'] > 0 for e in first),
            a_escort_alive=a['own_escort_alive'], tf1_escort_alive=tf['own_escort_alive'],
            a_fighters_alive=a['own_fighters_alive'], tf1_fighters_alive=tf['own_fighters_alive'],
            a_missiles=a['own_missiles_fired'], tf1_missiles=tf['own_missiles_fired'],
            missile_delta=tf['own_missiles_fired']-a['own_missiles_fired'],
            a_escort_target_launches=sum(m['target_is_escort'] for m in a_launches),
            tf1_escort_target_launches=sum(m['target_is_escort'] for m in tf_launches),
            a_fire_commands=a['own_fire_commands'], tf1_fire_commands=tf['own_fire_commands'],
            changed_events_without_nearby_launch=sum(e['nearby_same_asset_target_launches'] == 0 for e in events),
            changed_events_teammate_covered=sum(e['teammate_same_target_physical'] > 0 for e in events),
            changed_events_escort_to_fighter=sum(e['original_target_is_escort'] and not e['chosen_target_is_escort'] for e in events)))
    pairs.sort(key=lambda p: (p['seed'], p['opponent'], p['color']))
    assert len(pairs) == 80 and len(all_events) == sum(p['changed_actions'] for p in pairs)
    unchanged = [p for p in pairs if p['changed_actions'] == 0]
    assert all(p['score_delta'] == 0 and p['missile_delta'] == 0 and p['a_outcome'] == p['tf1_outcome'] for p in unchanged)
    groups = {o: summarize([p for p in pairs if p['opponent'] == o]) for o in ['H4', 'BenchMark']}
    for o in groups: assert math.isclose(groups[o]['descriptive_mean_delta'], aggregate['comparisons'][o]['delta']['mean'], abs_tol=1e-15)
    # Grouping by an intervention's own changes is post-treatment and exploratory.
    subgroups = {}
    for flag in ['first_change_teammate_covered_physical', 'first_change_teammate_covered_observed_union', 'first_change_mws']:
        subgroups[flag] = {str(value): summarize([p for p in pairs if p['changed_actions'] and p[flag] == value]) for value in [False, True]}
    totals = dict(changed_events=len(all_events), teammate_covered_physical=sum(e['teammate_same_target_physical'] > 0 for e in all_events),
        teammate_covered_observed_union=sum(e['teammate_same_target_observed_union'] > 0 for e in all_events),
        union_filtered_choices_differ=sum(e['union_filtered_action_differs'] for e in all_events),
        union_filtered_no_alternative=sum(e['union_filtered_choice'] is None for e in all_events),
        no_nearby_same_asset_target_launch=sum(e['nearby_same_asset_target_launches'] == 0 for e in all_events),
        mws_positive=sum(e['mws_count'] > 0 for e in all_events),
        queue_nonempty=sum(e['queue_count'] > 0 for e in all_events),
        not_tracked_now=sum(not e['chosen_tracked_now'] for e in all_events),
        not_tracked_ceil_due=sum(e['chosen_tracked_ceil_due'] is False for e in all_events),
        escort_to_fighter=sum(e['original_target_is_escort'] and not e['chosen_target_is_escort'] for e in all_events),
        fighter_to_escort=sum(not e['original_target_is_escort'] and e['chosen_target_is_escort'] for e in all_events),
        remaining_ammo_counts=dict(Counter(str(e['remaining_missiles']) for e in all_events)))
    save('analysis.json', dict(status='checked_posthoc_diagnostic_only',created_at=datetime.now(timezone.utc).isoformat(),
        verified_matches=160,pair_count=80,performance_samples_added=0,auto_adopt=False,
        fixed_selection='no_candidate_selected',totals=summarize(pairs),by_opponent=groups,
        event_totals=totals,first_change_posthoc_subgroups=subgroups,pairs=pairs,events=all_events,
        limitations=['subgroups chosen after outcomes; no new strength test', '210 changes are not 210 independent games',
            'truth target labels are diagnostic only', 'union of other actors observations does not prove recipient shared observables',
            'nearby launches lack an authoritative command ID; association is not causality',
            'replaying a different selector on logged TF1 trajectories is not a TF2 game outcome']))
    csv_save('pairs.csv',pairs);csv_save('changed_events.csv',all_events)
    save('source_verification.json',dict(status='consumed_sources_sha_verified',files=SOURCES,
        implementation_sha256=sha(Path(__file__)),performance_samples_added=0,local_ray_torch_simulator_started=False))
    print(json.dumps(dict(totals=summarize(pairs),by_opponent=groups,event_totals=totals,first_change_posthoc_subgroups=subgroups),ensure_ascii=False,indent=2),flush=True)


if __name__ == '__main__': main()
