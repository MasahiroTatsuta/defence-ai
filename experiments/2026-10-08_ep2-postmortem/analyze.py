"""Audit all recorded EP2 pairs using stdlib; no NN, simulation or unpickling."""
import csv
import gzip
import hashlib
import importlib.util
import itertools
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CAMPAIGN = ROOT/'experiments/2026-10-07_ep2-checker-resumption'
PROOF = ROOT/'experiments/2026-10-08_ep2-final-recovery'
SOURCES = {}


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''): h.update(chunk)
    return h.hexdigest()


def pin(path, expected=None):
    h = sha(path)
    assert expected is None or h == expected, str(path)
    SOURCES[str(path.relative_to(ROOT))] = dict(sha256=h, bytes=path.stat().st_size)
    return h


def read(path): return json.loads(path.read_text())


def rows(path):
    with gzip.open(path, 'rt') as f:
        for line in f: yield json.loads(line)


def save(name, data):
    (HERE/name).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def csv_save(name, data):
    assert data
    with (HERE/name).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        w.writeheader(); w.writerows(data)


def load():
    proof = read(PROOF/'verification.json'); pin(PROOF/'verification.json')
    assert proof['status'] == 'all184_raw_verified_no_candidate_selected' and proof['error_matches'] == 0
    pin(HERE/'analysis_plan.json')
    for n, h in proof['raw_recheck_sha256'].items(): pin(PROOF/n, h)
    pin(PROOF/'independent_statistics.json', proof['statistics_sha256'])
    for n, h in proof['csv_sha256'].items(): pin(PROOF/n, h)
    campaign = read(CAMPAIGN/'campaign.json'); pin(CAMPAIGN/'campaign.json')
    probe = CAMPAIGN/'selection_probe.py'; pin(probe, campaign['extra_helper_sha256']['selection_probe.py'])
    spec = importlib.util.spec_from_file_location('frozen_ep2_probe', probe)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    matches = []
    for item in proof['inventories']:
        if item['kernel'].split('/')[-1] not in {'defence-ai'+str(n) for n in range(206,226)}: continue
        f = ROOT/item['report']; pin(f, item['report_sha256']); report = read(f)
        invpath = f.parent/'recovered/inventory.json'; pin(invpath, item['inventory_sha256']); inv = read(invpath)
        run = f.parent/'recovered/files'/report['run_id']
        pin(run/'summary.json', inv[report['run_id']+'/summary.json']['sha256'])
        assert read(run/'summary.json')['matches'] == report['matches'] and report['phase'] == 3
        for m in report['matches']:
            assert m['phase'] == 3 and m['weight_sha256'] == campaign['fixed_weight_sha256']
            assert m['variant'] in ('A','EP2')
            matches.append((m, run/m['directory']))
    assert len(matches) == len({(r['seed'],r['color'],r['opponent'],r['variant']) for r,_ in matches}) == 160
    return matches, proof, module.choose


def observed_geometry(c, obs):
    escort = [f for f in obs['friends'].values() if f['initial_missiles'] == 0]
    assert len(escort) == 1
    if not escort[0]['alive']: return dict(distance_m=None, range_rate_mps=None)
    track = obs['enemy_tracks'][c['index']]
    assert track['truth'] == c['target_truth']
    for v in (escort[0]['pos'], escort[0]['vel'], track['pos'], track['vel']):
        assert len(v) == 3 and all(math.isfinite(x) for x in v)
    delta = [track['pos'][i]-escort[0]['pos'][i] for i in range(3)]
    velocity = [track['vel'][i]-escort[0]['vel'][i] for i in range(3)]
    distance = math.sqrt(sum(x*x for x in delta))
    assert distance > 0 and math.isfinite(distance)
    rate = sum(x*y for x,y in zip(delta,velocity))/distance
    assert math.isfinite(rate)
    return dict(distance_m=distance, range_rate_mps=rate)


def inspect(m, dest, choose):
    for n in ('ep2.jsonl.gz','fallback.jsonl.gz','weapon_pipeline.jsonl.gz','trace.jsonl.gz',
              'initial_config.json','0/validation_results.json'):
        pin(dest/n, m['files_sha256'][n])
    raw = read(dest/'0/validation_results.json')
    assert raw['status'] == 'success' and raw['own'] == m['color'] and raw['details']['0']['error'] is False
    assert raw['details']['0']['scores'][m['color']] == m['score'] and raw[m['outcome']] == 1
    config = read(dest/'initial_config.json')
    pipeline = {}
    for r in rows(dest/'weapon_pipeline.jsonl.gz'):
        assert r['time'] not in pipeline
        pipeline[r['time']] = {a['asset']:a for a in r['fighters']}
    delays = {name: config['factory']['Controller'][f'{m["color"]}Fighter{i}HumanIntervention']['config']['delay']
              for i in range(1,5) for name in [f'{m["color"]}/{m["color"]}F{i}']}
    events, commands = [], []
    counts = Counter()
    matched = itertools.zip_longest(rows(dest/'ep2.jsonl.gz'), rows(dest/'fallback.jsonl.gz'))
    for t, group in itertools.groupby(matched, key=lambda p: p[0]['time'] if p[0] else None):
        batch = list(group); accepted = []
        for e, r in batch:
            assert e is not None and r is not None
            assert (e['time'],e['agent'],e['asset']) == (r['time'],r['agent'],r['asset'])
            assert e['mode'] == m['variant'] and r['variant'] == ('TF1' if m['variant'] == 'EP2' else 'A')
            assert e['raw_nn_action'] == r['raw_nn_action'] and e['effective_deploy_action'] == r['effective_deploy_action']
            assert e['inputs_unchanged'] and r['history_unchanged'] and r['rng_unchanged']
            decision = choose(r, e['observation']); assert decision == e['decision']
            expected = json.loads(json.dumps(r['raw_nn_action']))
            if m['variant'] == 'EP2' and decision['changed']: expected[0]['target'] = decision['chosen_target']
            assert expected == r['effective_deploy_action']
            assert r['changed'] == e['changed'] == (m['variant'] == 'EP2' and decision['changed'])
            if m['variant'] == 'EP2': assert r['decision'] == decision
            counts['actor_decisions'] += 1
            counts['original_fireable'] += decision['trigger']
            counts['multiple_eligible'] += len(decision['eligible_targets']) > 1
            counts['shadow_ranking_changes'] += decision['changed']
            if not r['effective_gates'].get('fire_accepted',False): continue
            chosen = next(c for c in r['candidates'] if c['action_target'] == r['effective_deploy_action'][0]['target'])
            original = next(c for c in r['candidates'] if c['selected'])
            assert original['all_pass'] is True and chosen['all_pass'] is True
            cg, og = observed_geometry(chosen,e['observation']), observed_geometry(original,e['observation'])
            fighter = pipeline[t][r['asset']]
            assert fighter['queue_available'] and fighter['commands_available']
            cmd = dict(seed=m['seed'], color=m['color'], opponent=m['opponent'], variant=m['variant'],
                time_s=t, asset=r['asset'], target=chosen['target_truth'], original_target=original['target_truth'], changed=r['changed'],
                chosen_r_norm=chosen['r_norm'], original_r_norm=original['r_norm'],
                min_eligible_r_norm=min(c['r_norm'] for c in r['candidates'] if c['all_pass'] is True),
                escort_distance_m=cg['distance_m'], escort_range_rate_mps=cg['range_rate_mps'],
                original_escort_distance_m=og['distance_m'], original_range_rate_mps=og['range_rate_mps'],
                own_observed_same_target=sum(x['target']['truth'] == chosen['target_truth'] for x in r['own_observed_missiles']),
                teammate_pending_same_target=sum(q['target']['truth'] == chosen['target_truth'] for a in pipeline[t].values()
                    if a['asset'] != r['asset'] for q in a['queue']), remaining_missiles=fighter['remaining_missiles'])
            commands.append(cmd); accepted.append(cmd)
            if r['changed']:
                due = math.ceil((t+delays[r['asset']])/3)*3
                follow = pipeline.get(due,{}).get(r['asset'])
                events.append(dict(cmd, delay_s=delays[r['asset']], tracked_at_due=None if follow is None else chosen['target_truth'] in follow['tracked_truths'],
                    causal_command_link_established=False))
        by_target = Counter(c['target'] for c in accepted)
        for c in accepted: c['same_frame_other_accepted_same_target'] = by_target[c['target']]-1
        for e in events:
            if e['time_s'] == t: e['same_frame_other_accepted_same_target'] = by_target[e['target']]-1
    assert counts['actor_decisions'] == m['decision']['policy_calls'] == m['ep2']['records']
    assert counts['shadow_ranking_changes'] == m['ep2']['proposed_changes']
    assert len(commands) == m['own_fire_commands']
    assert len(events) == m['fallback']['changed_actions']
    assert min((e['time_s'] for e in events),default=None) == m['fallback']['first_change_time']
    seen, launches, losses, frames, roles = set(), [], [], 0, {}
    events_at = defaultdict(list)
    for e in events: events_at[e['time_s']].append(e)
    previously_alive = set()
    final = None
    for frame in rows(dest/'trace.jsonl.gz'):
        state = frame['state']; final = state; frames += 1
        if frames == 1:
            roles = {n: ('escort' if a['remaining_missiles'] == 0 else 'fighter') for n,a in state['fighters'].items()}
            previously_alive = {n for n,a in state['fighters'].items() if a['alive']}
        alive = {n for n,a in state['fighters'].items() if a['alive']}
        for asset in sorted(previously_alive-alive):
            losses.append(dict(seed=m['seed'],color=m['color'],opponent=m['opponent'],variant=m['variant'],asset=asset,
                time_s=state['time'],role=roles[asset],own=asset.startswith(m['color']+'/')))
        previously_alive = alive
        for name, missile in state['missiles'].items():
            if name in seen: continue
            seen.add(name)
            if missile['team'] != m['color']: continue
            target = missile['target']['truth'] if missile['target'] is not None else None
            assert target is not None or not missile['alive']
            launches.append(dict(seed=m['seed'],color=m['color'],opponent=m['opponent'],variant=m['variant'],
                missile=name,asset=name.rsplit('/',1)[0],time_s=missile['launched_time']['value'],
                target=target,target_role=roles.get(target,'unknown')))
        for e in events_at.get(state['time'],[]):
            live = [(n,x) for n,x in state['missiles'].items() if x['team'] == m['color'] and x['alive'] and x['target']['truth'] == e['target']]
            e['team_same_target_physical'] = len(live)
            e['teammate_same_target_physical'] = sum(n.rsplit('/',1)[0] != e['asset'] for n,x in live)
    assert frames == m['trace']['frames'] == len(pipeline)
    assert len(launches) == m['own_missiles_fired']
    assert final['fighters'][m['color']+'/'+m['color']+'E']['alive'] == m['own_escort_alive']
    for c in commands:
        c['target_role'] = roles[c['target']]; c['original_role'] = roles[c['original_target']]
    for e in events:
        e['target_role'] = roles[e['target']]; e['original_role'] = roles[e['original_target']]
        assert 'team_same_target_physical' in e
        near = [l for l in launches if l['asset'] == e['asset'] and l['target'] == e['target']
                and e['time_s'] < l['time_s'] <= e['time_s']+e['delay_s']+3]
        e['nearby_same_asset_target_launches'] = len(near)
        e['nearby_unknown_target_launches'] = sum(l['asset'] == e['asset'] and l['target'] is None
                and e['time_s'] < l['time_s'] <= e['time_s']+e['delay_s']+3 for l in launches)
    return dict(row=m,events=events,commands=commands,launches=launches,losses=losses,counts=dict(counts),
                hits=raw['details']['0']['hitCounts'][m['color']])


def summary(pairs):
    return dict(pairs=len(pairs), changed_pairs=sum(p['changed_actions']>0 for p in pairs),
        changed_actions=sum(p['changed_actions'] for p in pairs), up=sum(p['score_delta']>0 for p in pairs),
        down=sum(p['score_delta']<0 for p in pairs), same=sum(p['score_delta']==0 for p in pairs),
        escort_saved=sum(not p['A_escort_alive'] and p['EP2_escort_alive'] for p in pairs),
        escort_lost=sum(p['A_escort_alive'] and not p['EP2_escort_alive'] for p in pairs),
        A_missiles=sum(p['A_missiles'] for p in pairs), EP2_missiles=sum(p['EP2_missiles'] for p in pairs),
        A_hits=sum(p['A_hits'] for p in pairs), EP2_hits=sum(p['EP2_hits'] for p in pairs))


def main():
    matches, proof, choose = load(); details={}
    for i,(m,dest) in enumerate(matches,1):
        details[(m['seed'],m['color'],m['opponent'],m['variant'])] = inspect(m,dest,choose)
        if i%8 == 0: print('全原票・射撃先・距離変化:',i,'/160',flush=True)
    pairs, events, commands, launches, losses = [], [], [], [], []
    for key in sorted(k[:3] for k in details if k[3]=='EP2'):
        a,b = details[(*key,'A')],details[(*key,'EP2')]; ar,br=a['row'],b['row']; pid=len(pairs)
        for d in (a,b):
            for name,dest in [('events',events),('commands',commands),('launches',launches),('losses',losses)]:
                dest.extend(dict(r,pair_id=pid) for r in d[name])
        pairs.append(dict(pair_id=pid,seed=key[0],color=key[1],opponent=key[2],A_score=ar['score'],EP2_score=br['score'],
            score_delta=br['score']-ar['score'],A_outcome=ar['outcome'],EP2_outcome=br['outcome'],
            changed_actions=len(b['events']),first_change_s=br['fallback']['first_change_time'],
            A_escort_alive=ar['own_escort_alive'],EP2_escort_alive=br['own_escort_alive'],
            A_fighters_alive=ar['own_fighters_alive'],EP2_fighters_alive=br['own_fighters_alive'],
            A_missiles=ar['own_missiles_fired'],EP2_missiles=br['own_missiles_fired'],A_hits=a['hits'],EP2_hits=b['hits'],
            A_commands=len(a['commands']),EP2_commands=len(b['commands'])))
    assert len(pairs) == 80 and len(events) == 112 and sum(p['changed_actions']>0 for p in pairs) == 54
    for p in pairs:
        if not p['changed_actions']:
            assert all(p['A_'+k] == p['EP2_'+k] for k in ('score','outcome','escort_alive','fighters_alive','missiles','hits','commands'))
    by_opponent = {o:summary([p for p in pairs if p['opponent']==o]) for o in ('H4','BenchMark')}
    for o in by_opponent:
        assert math.isclose(sum(p['score_delta'] for p in pairs if p['opponent']==o)/40,proof['aggregate']['statistics'][o]['paired_difference'],abs_tol=1e-14)
    event_totals = dict(changes=len(events),chosen_not_closing=sum(e['escort_range_rate_mps']>=0 for e in events),
        original_closing_to_chosen_not_closing=sum(e['original_range_rate_mps']<0<=e['escort_range_rate_mps'] for e in events),
        chosen_closing=sum(e['escort_range_rate_mps']<0 for e in events),
        escort_to_fighter=sum(e['original_role']=='escort' and e['target_role']=='fighter' for e in events),
        fighter_to_escort=sum(e['original_role']=='fighter' and e['target_role']=='escort' for e in events),
        raw_RNorm_increased=sum(e['chosen_r_norm']>e['original_r_norm'] for e in events),
        raw_RNorm_decreased=sum(e['chosen_r_norm']<e['original_r_norm'] for e in events),
        chosen_min_RNorm=sum(e['chosen_r_norm']==e['min_eligible_r_norm'] for e in events),
        original_min_RNorm=sum(e['original_r_norm']==e['min_eligible_r_norm'] for e in events),
        own_observed_same_target=sum(e['own_observed_same_target']>0 for e in events),
        true_live_same_target=sum(e['team_same_target_physical']>0 for e in events),
        teammate_pending=sum(e['teammate_pending_same_target']>0 for e in events),
        simultaneous=sum(e['same_frame_other_accepted_same_target']>0 for e in events),
        no_near_launch=sum(e['nearby_same_asset_target_launches']==0 and e['nearby_unknown_target_launches']==0 for e in events),
        near_unknown_target=sum(e['nearby_unknown_target_launches']>0 for e in events))
    modes = {}
    for mode in ('A','EP2'):
        modes[mode] = dict(commands=sum(c['variant']==mode for c in commands),launches=sum(c['variant']==mode for c in launches),
            commands_at_escort=sum(c['variant']==mode and c['target_role']=='escort' for c in commands),
            launches_at_escort=sum(c['variant']==mode and c['target_role']=='escort' for c in launches),
            unknown_launch_target=sum(c['variant']==mode and c['target_role']=='unknown' for c in launches),
            commands_not_min_RNorm=sum(c['variant']==mode and c['chosen_r_norm']>c['min_eligible_r_norm'] for c in commands))
    save('analysis.json',dict(status='all80_pairs_posthoc_only',observed_at=datetime.now(timezone.utc).isoformat(),
        source_proof_sha256=sha(PROOF/'verification.json'),totals=summary(pairs),by_opponent=by_opponent,
        by_opponent_side={o+'/'+s:summary([p for p in pairs if p['opponent']==o and p['color']==s]) for o in ('H4','BenchMark') for s in ('Red','Blue')},
        event_totals=event_totals,command_totals=modes,
        actor_decisions=sum(d['counts']['actor_decisions'] for d in details.values()),
        actual_performance_pairs=80,new_matches=0,new_forwards=0,performance_samples_added=0,
        formal_statistics=proof['aggregate']['statistics'],fixed_selection='no_candidate_selected',auto_adopt=False,
        limitations=['Observed range rate is current kinematics, not enemy intent or actual missile threat.',
            'True target roles/pipeline queues/live missiles are diagnostic only, not policy inputs.',
            'Shared-missile Actor sidecar absent: its knowledge is unknown, not zero.',
            'Nearby launches without command IDs are association, not caused-launch counts.',
            'Posthoc subsets provide no new performance samples, causal outcome claims or adoption evidence.']))
    for name,data in [('pairs.csv',pairs),('changed_events.csv',events),('fire_commands.csv',commands),('launches.csv',launches),('losses.csv',losses)]:
        csv_save(name,data)
    save('source_verification.json',dict(status='all_consumed_sources_sha_verified',files=SOURCES,
        implementation_sha256=sha(Path(__file__)),new_matches=0,local_nn_simulator_started=False))
    assert not any(n in ('torch','ray') or n.startswith('ASRCAISim1') for n in sys.modules)
    print(json.dumps(dict(totals=summary(pairs),by_opponent=by_opponent,event_totals=event_totals,command_totals=modes),ensure_ascii=False,indent=2))


if __name__ == '__main__': main()
