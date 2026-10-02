"""Read-only review of validated diagnostic logs; no policy or simulator runs."""
from collections import Counter
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RECEIPT = ROOT / 'experiments/2026-10-02_shadow-gates/download_recovery_inventory.json'


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stream(path):
    with gzip.open(path, 'rt') as source:
        for line in source:
            yield json.loads(line)


def write(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def is_escort(asset):
    # Diagnostic truth-label classification only; never a proposed policy input.
    if asset is None:
        return None
    return asset.split('/')[-1] in ('RedE', 'BlueE')


def review():
    receipt = read(RECEIPT)
    run = ROOT / receipt['run_directory']
    source_hashes = {}
    for name, item in receipt['files'].items():
        p = ROOT / item['stored']
        assert p.stat().st_size == item['bytes'] and sha(p) == item['sha256'], name
        source_hashes[name] = item['sha256']
    assert sha(ROOT / receipt['archive']) == receipt['source_zip_sha256']
    state = read(run / 'summary.json')
    expected = read(ROOT / 'experiments/2026-10-02_shadow-gates/manifest.json')
    assert read(run / 'comparison_spec.json') == state['comparison'] == expected
    verified = read(ROOT / 'experiments/2026-10-02_shadow-gates/download_verification_report.json')
    assert verified['status'] == 'passed_output_integrity_and_replay'
    all_rows, all_fires, case_reports = [], [], []
    for match in state['matches']:
        if match['mode'] != 'shadow':
            continue
        case, color = match['case'], match['color']
        dest = run / match['directory']
        config = read(dest / 'initial_config.json')
        delays = {}
        for i in range(1, 5):
            delays[f'{color}/{color}F{i}'] = float(
                config['factory']['Controller'][f'{color}Fighter{i}HumanIntervention']['config']['delay'])
        physical, launches, seen = {}, [], set()
        for frame in stream(dest / 'trace.jsonl.gz'):
            s = frame['state']
            missiles = {}
            for identity, missile in s['missiles'].items():
                target = missile['target'].get('truth') if isinstance(missile['target'], dict) else None
                shooter = identity.rsplit('/', 1)[0]
                missiles[identity] = dict(alive=missile['alive'], shooter=shooter,
                    team=missile['team'], target=target)
                if identity not in seen:
                    seen.add(identity)
                    launches.append(dict(missile=identity, shooter=shooter,
                        launch_time_s=missile['launched_time']['value'],
                        first_sample_time_s=s['time'], first_sample_target=target,
                        target_is_escort=is_escort(target)))
            physical[s['time']] = dict(
                fighters={k:dict(alive=v['alive'], remaining=v['remaining_missiles'])
                          for k, v in s['fighters'].items()}, missiles=missiles)
        terminal = physical[max(physical)]
        pipeline = {p['time']: {f['asset']: f for f in p['fighters']}
                    for p in stream(dest / 'weapon_pipeline.jsonl.gz')}
        decisions = {}
        for frame in stream(dest / 'decisions.jsonl.gz'):
            for r in frame['agents'].values():
                decisions[(frame['time'], r['observation']['parent'])] = r
        rows, fires = [], []
        for r in stream(dest / 'shadow_gates.jsonl.gz'):
            t, asset = r['time'], r['asset']
            obs = decisions[(t, asset)]['observation']
            p = pipeline[t][asset]
            assert p['queue_available'] and p['alive']
            if r['normal_fire_accepted']:
                target = next(c['target_truth'] for c in r['candidates'] if c['selected'])
                lower = math.floor((t + delays[asset]) / 3) * 3
                upper = math.ceil((t + delays[asset]) / 3) * 3
                nearby = [x for x in launches if x['shooter'] == asset
                          and t <= x['launch_time_s'] <= t + delays[asset] + 3]
                snapshots = []
                for when in sorted({t, lower, upper}):
                    if when not in pipeline:
                        continue
                    fighter = pipeline[when][asset]
                    snapshots.append(dict(time_s=when, alive=fighter['alive'],
                        target_tracked=target in fighter['tracked_truths'],
                        queue=[dict(recognized_time_s=q['recognized_time_s'], age_s=q['age_s'],
                                    target=q['target']['truth'], tracked=q['tracked_at_sample'])
                               for q in fighter['queue']]))
                fires.append(dict(case=case, asset=asset, command_time_s=t, target=target,
                    delay_s=delays[asset], nearby_launches=nearby,
                    snapshots=snapshots, no_nearby_launch=not nearby,
                    causal_command_link_established=False))
            if not r['h1_has_alternative']:
                continue
            selected = next(c for c in r['candidates'] if c['selected'])
            alternatives = [c for c in r['candidates'] if c['h1_alternative']]
            # Offline reading of a proposed tie rule, never a counterfactual trajectory.
            proposed = min(alternatives, key=lambda c: (c['r_norm'], c['index']))
            live = [v for v in physical[t]['missiles'].values() if v['alive']]
            unengaged = [c for c in alternatives if not any(
                v['shooter'] == asset and v['target'] == c['target_truth'] for v in live)]
            guarded = min(unengaged, key=lambda c: (c['r_norm'], c['index'])) if unengaged else None
            floor_t = math.floor((t + delays[asset]) / 3) * 3
            ceil_t = math.ceil((t + delays[asset]) / 3) * 3
            floor_p = pipeline.get(floor_t, {}).get(asset)
            ceil_p = pipeline.get(ceil_t, {}).get(asset)
            future_shots = [x for x in launches if x['shooter'] == asset and x['launch_time_s'] > t]
            own_escort = f'{color}/{color}E'
            opponent = 'Blue' if color == 'Red' else 'Red'
            enemy_escort = f'{opponent}/{opponent}E'
            row = dict(case=case, seed=match['seed'], color=color, time_s=t, asset=asset,
                original_target=selected['target_truth'], original_target_is_escort=is_escort(selected['target_truth']),
                original_r_norm=selected['r_norm'], proposed_target=proposed['target_truth'],
                proposed_target_index=proposed['action_target'], proposed_target_is_escort=is_escort(proposed['target_truth']),
                proposed_r_norm=proposed['r_norm'], threshold=proposed['shot_threshold'],
                guarded_target=None if guarded is None else guarded['target_truth'],
                guarded_target_index=None if guarded is None else guarded['action_target'],
                guarded_r_norm=None if guarded is None else guarded['r_norm'],
                shot_interval_s=proposed['shot_interval'], elapsed_since_command_s=proposed['elapsed_since_shot'],
                alternative_count=len(alternatives), remaining_missiles=p['remaining_missiles'],
                queue_count=len(p['queue']), mws_count=obs['mws_count'], delay_s=delays[asset],
                flying_own_missiles=r['normal_gates']['flying_missiles'],
                own_live_missiles_to_proposed=sum(v['shooter'] == asset and v['target'] == proposed['target_truth'] for v in live),
                team_live_missiles_to_proposed=sum(v['team'] == color and v['target'] == proposed['target_truth'] for v in live),
                proposed_tracked_at_t=proposed['target_truth'] in p['tracked_truths'],
                baseline_floor_due_s=floor_t, baseline_ceil_due_s=ceil_t,
                proposed_tracked_at_floor_due=None if floor_p is None else proposed['target_truth'] in floor_p['tracked_truths'],
                proposed_tracked_at_ceil_due=None if ceil_p is None else proposed['target_truth'] in ceil_p['tracked_truths'],
                guarded_tracked_at_t=None if guarded is None else guarded['target_truth'] in p['tracked_truths'],
                guarded_tracked_at_ceil_due=None if guarded is None or ceil_p is None else guarded['target_truth'] in ceil_p['tracked_truths'],
                own_escort_alive=physical[t]['fighters'][own_escort]['alive'],
                enemy_escort_alive=physical[t]['fighters'][enemy_escort]['alive'],
                baseline_later_asset_shots=len(future_shots),
                baseline_later_asset_escort_shots=sum(x['first_sample_target'] == enemy_escort for x in future_shots),
                baseline_terminal_remaining=terminal['fighters'][asset]['remaining'],
                hypothetical_added_launch=False)
            assert row['queue_count'] == 0 and row['remaining_missiles'] > 0
            assert selected['gates']['range_ok'] is False and proposed['all_pass'] is True
            rows.append(row)
        rows.sort(key=lambda r: (r['asset'], r['time_s']))
        windows = []
        for row in rows:
            if windows and windows[-1]['asset'] == row['asset'] and windows[-1]['end_s'] + 3 == row['time_s']:
                windows[-1]['end_s'] = row['time_s']
                windows[-1]['decision_count'] += 1
                windows[-1]['targets'].add(row['proposed_target'])
            else:
                windows.append(dict(asset=row['asset'], start_s=row['time_s'], end_s=row['time_s'],
                                    decision_count=1, targets={row['proposed_target']}))
        for w in windows:
            w['targets'] = sorted(w['targets'])
        own_shots = [x for x in launches if x['shooter'].startswith(color + '/')]
        case_reports.append(dict(case=case, duration_s=max(physical), opportunities=len(rows), windows=windows,
            original_escort_selected=sum(r['original_target_is_escort'] for r in rows),
            proposed_escort_selected=sum(r['proposed_target_is_escort'] for r in rows),
            alternatives_not_tracked_at_t=sum(not r['proposed_tracked_at_t'] for r in rows),
            alternatives_not_tracked_at_ceil_due=sum(r['proposed_tracked_at_ceil_due'] is False for r in rows),
            mws_positive=sum(r['mws_count'] > 0 for r in rows),
            remaining_ammo_counts=dict(Counter(str(r['remaining_missiles']) for r in rows)),
            proposed_already_has_own_missile=sum(r['own_live_missiles_to_proposed'] > 0 for r in rows),
            proposed_already_has_team_missile=sum(r['team_live_missiles_to_proposed'] > 0 for r in rows),
            guarded_candidate_decisions=sum(r['guarded_target'] is not None for r in rows),
            launches=own_shots, fire_commands=len(fires),
            commands_without_nearby_launch=[r for r in fires if r['no_nearby_launch']]))
        all_rows.extend(rows)
        all_fires.extend(fires)
    assert len(all_rows) == verified['analysis']['selected_case_opportunity_decisions'] == 39
    assert sum(r['alternative_count'] for r in all_rows) == 49
    all_rows.sort(key=lambda r: (r['case'], r['time_s'], r['asset']))
    totals = dict(opportunity_decisions=len(all_rows), alternative_rows=49,
        contiguous_windows=sum(len(c['windows']) for c in case_reports),
        selected_escort=sum(r['original_target_is_escort'] for r in all_rows),
        proposed_escort=sum(r['proposed_target_is_escort'] for r in all_rows),
        mws_positive=sum(r['mws_count'] > 0 for r in all_rows),
        not_tracked_at_t=sum(not r['proposed_tracked_at_t'] for r in all_rows),
        not_tracked_at_ceil_due=sum(r['proposed_tracked_at_ceil_due'] is False for r in all_rows),
        own_missile_already_to_proposed=sum(r['own_live_missiles_to_proposed'] > 0 for r in all_rows),
        team_missile_already_to_proposed=sum(r['team_live_missiles_to_proposed'] > 0 for r in all_rows))
    totals['guarded_candidate_decisions'] = sum(r['guarded_target'] is not None for r in all_rows)
    write('analysis.json', dict(source_run=run.name, source_plan_id=expected['plan_id'],
        source_files_verified=len(source_hashes), source_zip_sha256=receipt['source_zip_sha256'],
        totals=totals, cases=case_reports, opportunities=all_rows,
        all_fire_commands=all_fires, candidate_policy_executed=False,
        performance_samples_added=0, independent_window_samples=False,
        note='All later tracking and launches are unchanged baseline evidence, not candidate outcomes.'))
    with (HERE / 'opportunity_context.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(all_rows[0]))
        writer.writeheader()
        writer.writerows(all_rows)
    print(json.dumps(totals, ensure_ascii=False, indent=2))
    for c in case_reports:
        print(json.dumps({k:v for k,v in c.items() if k not in ('launches','commands_without_nearby_launch','windows')}, ensure_ascii=False))


if __name__ == '__main__':
    review()
