"""Recompute downloaded report claims from packaged CSVs; no simulator imports."""
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = Path(__file__).resolve().parent
DATA = ROOT / 'results/deepresearch_stage2_20261001/attach_now'

def read(name):
    with (DATA / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

events = read('03_C01_C04_EVENTS.csv')
decisions = read('04_C01_C04_DECISIONS.csv')
trajectories = read('05_C01_C04_TRAJECTORIES.csv')
controls = read('06_C01_C04_CONTROLS.csv')
summaries = json.loads((DATA / '02_MATCH_SUMMARIES.json').read_text())
result = {'row_counts': { 'events': len(events), 'decisions': len(decisions),
                         'trajectories': len(trajectories), 'controls': len(controls)}}
assert result['row_counts'] == dict(events=207, decisions=8436, trajectories=50110, controls=8436)

def key(r, time='time_s'):
    return (r['case'], r['candidate'], r['asset'], float(r[time]))

dk = {key(r): r for r in decisions}
ck = {key(r, 'decision_time_s'): r for r in controls}
assert len(dk) == len(decisions) == len(ck) == len(controls)
assert dk.keys() == ck.keys()
for k, d in dk.items():
    c = ck[k]
    assert c['command_missing'] == 'False'
    assert d['fire_accepted'] == c['fire_command']
    assert int(d['mws_count']) == int(c['mws_count_before_action'])
    if d['fire_accepted'] == 'True':
        assert d['selected_target'] == c['fire_target']
result['join_checks'] = 'all 8436 unique pairs: command present, Fire, target and MWS agree'
result['horizontal_modes_by_mws'] = dict(Counter(
    f"{'positive' if int(c['mws_count_before_action']) else 'zero'}:{c['horizontal_type']}"
    for c in controls))
assert result['horizontal_modes_by_mws'] == {'zero:Az_BODY': 8169, 'positive:Az_NED': 267}
result['empty_gates'] = {g: sum(d[g] == '' for d in decisions)
    for g in ('launchable', 'simultaneous_ok', 'r_norm', 'range_ok', 'interval_ok')}
assert result['empty_gates'] == dict(launchable=5350, simultaneous_ok=5384,
    r_norm=5414, range_ok=5414, interval_ok=8289)

own_launches = []
ammo_checks = 0
raw_hashes = 0
for s in summaries:
    case, candidate, color = s['case'], s['candidate'], s['color']
    ev = [e for e in events if e['case'] == case and e['candidate'] == candidate
        and e['kind'] == 'missile_launch' and e['asset'].startswith(color + '/')]
    assert len(ev) == s['actual_launches']
    assert len({e['missile'] for e in ev}) == len(ev)
    own_launches.extend(ev)
    for a in s['per_asset']:
        tr = sorted([t for t in trajectories if t['case'] == case and
            t['candidate'] == candidate and t['kind'] == 'fighters' and t['asset'] == a['asset']],
            key=lambda t: float(t['time_s']))
        n = sum(e['asset'] == a['asset'] for e in ev)
        assert int(tr[0]['ammo']) == a['initial_ammo']
        assert int(tr[-1]['ammo']) == a['terminal_ammo']
        assert int(tr[0]['ammo']) - int(tr[-1]['ammo']) == n == a['actual_launches']
        assert (tr[-1]['alive'] == 'True') == a['terminal_alive']
        ammo_checks += 1
    for name, expected in s['source_files_sha256'].items():
        assert hashlib.sha256((ROOT / s['source_directory'] / name).read_bytes()).hexdigest() == expected
        raw_hashes += 1
result['launches_ammo_provenance'] = dict(own_launches=len(own_launches), assets_checked=ammo_checks,
    original_files_sha256_checked=raw_hashes)
assert len(own_launches) == 74 and ammo_checks == 32
matched = set()
for e in own_launches:
    candidates = [d for d in decisions if d['case'] == e['case'] and d['candidate'] == e['candidate']
        and d['asset'] == e['asset'] and d['selected_target'] == e['target']
        and d['fire_accepted'] == 'True' and 0 <= float(e['time_s']) - float(d['time_s']) <= 6]
    assert len(candidates) == 1
    matched.add(key(candidates[0]))
result['heuristic_0_6s_launch_matching'] = {'unique_candidates': 74,
    'causal_command_id_confirmed': False}
result['c01_unmatched_fire'] = [{k: d[k] for k in ('candidate', 'asset', 'time_s', 'selected_target')}
    for d in decisions if d['case'] == 'C01' and d['fire_accepted'] == 'True' and key(d) not in matched]

result['c01_f4'] = {}
for candidate in ('L50', 'B42'):
    ds = [d for d in decisions if d['case'] == 'C01' and d['candidate'] == candidate and d['asset'] == 'Red/RedF4']
    tr = [t for t in trajectories if t['case'] == 'C01' and t['candidate'] == candidate
        and t['asset'] == 'Red/RedF4' and t['kind'] == 'fighters']
    assert not any(int(d['mws_count']) for d in ds)
    assert not any(t['mws_warning'] == 'True' for t in tr)
    targeted = [e for e in events if e['case'] == 'C01' and e['candidate'] == candidate
        and e['kind'] == 'missile_launch' and e['target'] == 'Red/RedF4']
    result['c01_f4'][candidate] = dict(decision_rows=len(ds), truth_rows=len(tr),
        mws_positive=0, targeted_launches=[{k: e[k] for k in ('asset', 'missile', 'time_s')} for e in targeted])
assert result['c01_f4']['L50']['targeted_launches'][0]['asset'] == 'Blue/BlueF2'
assert float(result['c01_f4']['L50']['targeted_launches'][0]['time_s']) == 331
assert len(result['c01_f4']['L50']['targeted_launches']) == 1
assert not result['c01_f4']['B42']['targeted_launches']

positions = {key(t): t for t in trajectories if t['kind'] == 'fighters'}
result['c01_l50_f4_enemy_min_distance'] = {}
for enemy in ('Blue/BlueF2', 'Blue/BlueF4'):
    samples = []
    for t in trajectories:
        if t['case'] != 'C01' or t['candidate'] != 'L50' or t['asset'] != 'Red/RedF4' or t['kind'] != 'fighters':
            continue
        other = positions.get(('C01', 'L50', enemy, float(t['time_s'])))
        if other is None or t['alive'] != 'True' or other['alive'] != 'True':
            continue
        distance = math.sqrt(sum((float(t[p]) - float(other[p])) ** 2 for p in ('x_km','y_km','altitude_km')))
        samples.append((distance, float(t['time_s'])))
    distance, at = min(samples)
    result['c01_l50_f4_enemy_min_distance'][enemy] = dict(distance_km=distance, time_s=at)
assert round(result['c01_l50_f4_enemy_min_distance']['Blue/BlueF2']['distance_km'],3) == 44.989
assert round(result['c01_l50_f4_enemy_min_distance']['Blue/BlueF4']['distance_km'],3) == 99.803

result['c01_l50_post_final_launch'] = {}
for asset, after, expected in [('Red/RedF2',400,351), ('Red/RedF3',613,280)]:
    ds = [d for d in decisions if d['case'] == 'C01' and d['candidate'] == 'L50'
          and d['asset'] == asset and float(d['time_s']) > after]
    assert len(ds) == expected
    blocked = [d for d in ds if d['blocked_reason'] == 'range_ok_blocked']
    result['c01_l50_post_final_launch'][asset] = dict(decisions=len(ds), reasons=dict(Counter(d['blocked_reason'] for d in ds)),
        range_target_counts=dict(Counter(d['selected_target'] for d in blocked)),
        r_norm_above_point5=sum(float(d['r_norm']) > .5 for d in blocked))
assert result['c01_l50_post_final_launch']['Red/RedF2']['r_norm_above_point5'] == 120
assert result['c01_l50_post_final_launch']['Red/RedF3']['r_norm_above_point5'] == 115
result['h1_observable_upper_candidates'] = {}
for case in ('C01', 'C04'):
    blocked = [d for d in decisions if d['case'] == case and d['candidate'] == 'L50' and d['blocked_reason'] == 'range_ok_blocked']
    result['h1_observable_upper_candidates'][case] = dict(range_blocked=len(blocked),
        multiple_tracks=sum(int(d['observed_track_count']) > 1 for d in blocked), actual_alternatives_launchable='unknown')
assert result['h1_observable_upper_candidates']['C01']['multiple_tracks'] == 99
assert result['h1_observable_upper_candidates']['C04']['multiple_tracks'] == 336

result['selected_per_asset_shots'] = {s['case'] + '_' + s['candidate']:
    {a['asset']: {'shots': a['actual_launches'], 'enemy_E_shots': a['enemy_escort_launches']}
     for a in s['per_asset']} for s in summaries}
c01 = next(s for s in summaries if s['case'] == 'C01' and s['candidate'] == 'L50')
initial = sum(a['initial_ammo'] for a in c01['per_asset'])
alive_ammo = sum(a['terminal_ammo'] for a in c01['per_asset'] if a['terminal_alive'])
lost_ammo = sum(a['terminal_ammo'] for a in c01['per_asset'] if not a['terminal_alive'])
enemy_assets = {t['asset'] for t in trajectories if t['case'] == 'C01' and t['candidate'] == 'L50'
    and t['kind'] == 'fighters' and t['team'] == 'Blue'}
enemy_losses = sum(positions[('C01', 'L50', a, c01['duration_s'])]['alive'] == 'False' for a in enemy_assets)
proxy = enemy_losses / (initial - alive_ammo)
bonus = .1 if c01['duration_s'] < 900 else .1 * max(0, 2 - c01['duration_s'] / 900)
score = .6 + .3 * proxy + bonus
assert math.isclose(score, c01['score'], abs_tol=1e-12)
result['c01_l50_score'] = dict(initial_ammo=initial, terminal_alive_ammo=alive_ammo,
    lost_unfired_ammo=lost_ammo, denominator=initial-alive_ammo, enemy_losses=enemy_losses,
    actual_launches=c01['actual_launches'], hit_rate_proxy=proxy, time_bonus=bonus, score=score)
result['range_blocked_missing_interval'] = sum(d['blocked_reason'] == 'range_ok_blocked'
    and d['interval_ok'] == '' for d in decisions)

(DEST / 'audit_results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False, indent=2))
