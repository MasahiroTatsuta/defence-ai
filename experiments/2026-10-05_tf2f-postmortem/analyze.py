"""Analyze all80 recorded pairs, no simulator, NN, or unpickling."""
from collections import Counter, defaultdict
from pathlib import Path
import base64
import csv
import importlib.util
import itertools
import json
import math
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CAMPAIGN=ROOT/'experiments/2026-10-05_tf2-feedback-channel-retry'
PROOF=ROOT/'experiments/2026-10-05_tf2f-final-recovery'
OLD=ROOT/'experiments/2026-10-04_tf2-postmortem/analyze.py'
spec=importlib.util.spec_from_file_location('legacy_postmortem',OLD)
legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
read,sha,pin,rows=legacy.read,legacy.sha,legacy.pin,legacy.rows


def save(name,value):
    (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def csv_save(name,data):
    assert data
    with (HERE/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)


def load():
    proof=read(PROOF/'verification.json');pin(PROOF/'verification.json')
    assert proof['status']=='all172_verified_no_candidate_selected' and proof['error_matches']==0
    assert proof['total_matches_verified']==172 and proof['aggregate']['performance_matches_verified']==160
    pin(OLD);pin(legacy.FROZEN/'fallback_core.py')
    campaign=read(CAMPAIGN/'campaign.json');pin(CAMPAIGN/'campaign.json')
    matches=[];inventories={r['job']:r for r in proof['inventories']}
    for n in range(4,24):
        job=CAMPAIGN/f'job{n:02d}';report=read(job/'recovery_report.json')
        pin(job/'recovery_report.json',proof['reports_sha256'][str(n)])
        invpath=job/'recovered/inventory.json';pin(invpath,inventories[n]['inventory_sha256']);inv=read(invpath)
        run=job/'recovered/files'/report['run_id']
        pin(run/'summary.json',inv[report['run_id']+'/summary.json']['sha256'])
        assert read(run/'summary.json')['matches']==report['matches'] and report['phase']==2 and report['error_matches']==0
        for row in report['matches']:
            assert row['weight_sha256']==campaign['fixed_weight_sha256'] and row['variant'] in ('A','TF2F')
            matches.append((row,run/row['directory']))
    assert len(matches)==len({(r['seed'],r['color'],r['opponent'],r['variant']) for r,_ in matches})==160
    return matches,proof['aggregate']


def feedback(ar,ap,br,bp,events):
    for r,p in ((ar,ap),(br,bp)):
        pin(p/'decisions.jsonl.gz',r['files_sha256']['decisions.jsonl.gz'])
        pin(p/'channel.jsonl.gz',r['files_sha256']['channel.jsonl.gz'])
    channel={}
    for r in rows(bp/'channel.jsonl.gz'):
        key=(r['time'],r['asset']);assert key not in channel;channel[key]=r
        if r['changed']:
            ab=base64.b64decode(r['actual_parent']['bytes_base64']);nb=base64.b64decode(r['nn_parent']['bytes_base64'])
            assert ab[:12]==nb[:12] and ab[36:]==nb[36:] and ab[12:36]!=nb[12:36]
    first=br['fallback']['first_change_time'];assets={e['asset'] for e in events if e['time_s']==first}
    result=dict(first_change_s=first,first_channel_change_s=br['channel']['first_change_s'],
        common_frames=0,last_common_s=None,prefix_nn_rows_equal=0,
        changed_actors_at_next=0,next_shot_feedback_differences=0,next_other_parent_differences=0,
        next_observation_blocks_different=[],next_first_actor_steering_differences=0,
        first_team_steering_divergence_s=None,first_actor_steering_divergence_s=None,
        first_team_target_divergence_s=None,first_observed_input_divergence_s=None,
        channel_changes=br['channel']['changed_observations'])
    blocks=set()
    for a,b in zip(rows(ap/'decisions.jsonl.gz'),rows(bp/'decisions.jsonl.gz')):
        assert a['time']==b['time'];t=a['time'];result['common_frames']+=1;result['last_common_s']=t
        if first is None or t<=first:assert set(a['agents'])==set(b['agents'])
        for name in a['agents'].keys() & b['agents'].keys():
            da,db=a['agents'][name],b['agents'][name]
            aa,ba=da['original_action'][0],db['original_action'][0]
            pa,pb=da['observation']['parent_features'][0],db['observation']['parent_features'][0]
            if first is None or t<=first:
                assert aa==ba and pa==pb;result['prefix_nn_rows_equal']+=1;continue
            steering=any(aa[k]!=ba[k] for k in ('turn','pitch'))
            asset=db['observation']['parent']
            if steering and result['first_team_steering_divergence_s'] is None:result['first_team_steering_divergence_s']=t
            if steering and asset in assets and result['first_actor_steering_divergence_s'] is None:result['first_actor_steering_divergence_s']=t
            if aa['target']!=ba['target'] and result['first_team_target_divergence_s'] is None:result['first_team_target_divergence_s']=t
            if da['observation']!=db['observation'] and result['first_observed_input_divergence_s'] is None:result['first_observed_input_divergence_s']=t
            if asset in assets and t==first+3:
                hook=channel[(t,asset)];assert hook['changed'] and hook['history']['time']==first
                result['changed_actors_at_next']+=1
                result['next_shot_feedback_differences']+=pa[3:9]!=pb[3:9]
                result['next_other_parent_differences']+=pa[:3]+pa[9:]!=pb[:3]+pb[9:]
                result['next_first_actor_steering_differences']+=steering
                for k in da['observation'].keys() | db['observation'].keys():
                    if da['observation'].get(k)!=db['observation'].get(k):blocks.add(k)
    result['next_observation_blocks_different']=sorted(blocks)
    assert sum(r['changed'] for r in channel.values())==br['channel']['changed_observations']
    return result


def summary(pairs):
    return dict(pairs=len(pairs),up=sum(p['score_delta']>0 for p in pairs),down=sum(p['score_delta']<0 for p in pairs),
        same=sum(p['score_delta']==0 for p in pairs),changed_pairs=sum(p['changed_actions']>0 for p in pairs),
        changed_actions=sum(p['changed_actions'] for p in pairs),channel_changes=sum(p['channel_changes'] for p in pairs),
        missile_delta=sum(p['missile_delta'] for p in pairs),escort_saved=sum(not p['a_escort_alive'] and p['b_escort_alive'] for p in pairs),
        escort_lost=sum(p['a_escort_alive'] and not p['b_escort_alive'] for p in pairs))


def main():
    matches,formal=load();details={};paths={}
    for i,(row,path) in enumerate(matches,1):
        adapted=dict(row,variant='TF2' if row['variant']=='TF2F' else 'A')
        detail=legacy.inspect(adapted,path);detail['row']=row
        for collection in ('events','commands','launches','suppressed'):
            for event in detail[collection]:event['variant']=row['variant']
        key=(row['seed'],row['color'],row['opponent'],row['variant']);details[key]=detail;paths[key]=path
        if i%8==0:print('全原票解析:',i,'/160',flush=True)
    pairs=[];events=[];commands=[];launches=[];suppressed=[]
    for key in sorted(k[:3] for k in details if k[3]=='TF2F'):
        a,b=details[(*key,'A')],details[(*key,'TF2F')];ar,br=a['row'],b['row'];pid=len(pairs)
        first=[e for e in b['events'] if e['time_s']==br['fallback']['first_change_time']]
        fb=feedback(ar,paths[(*key,'A')],br,paths[(*key,'TF2F')],b['events'])
        for detail in (a,b):
            for collection,dest in (('events',events),('commands',commands),('launches',launches),('suppressed',suppressed)):
                dest.extend(dict(e,pair_id=pid) for e in detail[collection])
        pairs.append(dict(pair_id=pid,seed=key[0],color=key[1],opponent=key[2],
            a_score=ar['score'],b_score=br['score'],score_delta=br['score']-ar['score'],a_outcome=ar['outcome'],b_outcome=br['outcome'],
            changed_actions=len(b['events']),first_change_s=br['fallback']['first_change_time'],
            a_escort_alive=ar['own_escort_alive'],b_escort_alive=br['own_escort_alive'],
            a_fighters_alive=ar['own_fighters_alive'],b_fighters_alive=br['own_fighters_alive'],
            a_missiles=ar['own_missiles_fired'],b_missiles=br['own_missiles_fired'],missile_delta=br['own_missiles_fired']-ar['own_missiles_fired'],
            a_fire_commands=ar['own_fire_commands'],b_fire_commands=br['own_fire_commands'],
            first_pending=any(e['teammate_pending_same_chosen'] for e in first),
            first_simultaneous=any(e['same_frame_other_accepted_same_chosen'] for e in first),
            first_mws=any(e['mws_count'] for e in first),first_escort_to_fighter=any(e['original_target_is_escort'] and not e['chosen_target_is_escort'] for e in first),
            no_near_launch=sum(e['nearby_same_asset_target_launches']==0 and not e['nearby_own_launch_target_unknown'] for e in b['events']),
            **{k:v for k,v in fb.items() if k!='first_change_s'}))
        if len(pairs)%8==0:print('NN入力・行動比較:',len(pairs),'/80',flush=True)
    assert len(pairs)==80 and len(events)==sum(r['fallback']['changed_actions'] for r,_ in matches)
    unchanged=[p for p in pairs if p['changed_actions']==0]
    assert all(p['score_delta']==p['missile_delta']==p['channel_changes']==0 and p['a_outcome']==p['b_outcome'] for p in unchanged)
    changed=[p for p in pairs if p['changed_actions']]
    groups={o:summary([p for p in pairs if p['opponent']==o]) for o in ('H4','BenchMark')}
    for o in groups:
        group=[p for p in pairs if p['opponent']==o]
        assert math.isclose(sum(p['score_delta'] for p in group)/40,formal['statistics'][o]['paired_difference'],abs_tol=1e-14)
    event_totals=dict(changes=len(events),received_same_chosen=sum(e['received_same_chosen'] for e in events),
        physical_same_chosen=sum(e['team_same_target_physical']>0 for e in events),
        pending=sum(e['teammate_pending_same_chosen']>0 for e in events),simultaneous=sum(e['same_frame_other_accepted_same_chosen']>0 for e in events),
        no_near_own_launch=sum(e['nearby_same_asset_target_launches']==0 and not e['nearby_own_launch_target_unknown'] for e in events),
        near_unknown_target=sum(e['nearby_own_launch_target_unknown']>0 for e in events),
        not_tracked_due=sum(e['chosen_tracked_ceil_due'] is False for e in events),missing_due=sum(e['chosen_tracked_ceil_due'] is None for e in events),
        mws=sum(e['mws_count']>0 for e in events),escort_to_fighter=sum(e['original_target_is_escort'] and not e['chosen_target_is_escort'] for e in events),
        original_fighter_to_escort=sum(not e['original_target_is_escort'] and e['chosen_target_is_escort'] for e in events))
    fb_totals=dict(changed_pairs=len(changed),next_actor_comparable_pairs=sum(p['changed_actors_at_next']>0 for p in changed),
        next_shot_feedback_different_pairs=sum(p['next_shot_feedback_differences']>0 for p in changed),
        next_other_parent_different_pairs=sum(p['next_other_parent_differences']>0 for p in changed),
        next_steering_different_pairs=sum(p['next_first_actor_steering_differences']>0 for p in changed),
        team_steering_diverged=sum(p['first_team_steering_divergence_s'] is not None for p in changed),
        next_team_steering_diverged=sum(p['first_team_steering_divergence_s']==p['first_change_s']+3 for p in changed),
        actor_steering_diverged=sum(p['first_actor_steering_divergence_s'] is not None for p in changed))
    subgroups={flag:{str(b):summary([p for p in changed if p[flag]==b]) for b in (False,True)}
        for flag in ('first_pending','first_simultaneous','first_mws','first_escort_to_fighter')}
    command_totals={mode:dict(commands=sum(c['variant']==mode for c in commands),launches=sum(l['variant']==mode for l in launches),
        unknown_launch_targets=sum(l['variant']==mode and l['target'] is None for l in launches)) for mode in ('A','TF2F')}
    save('analysis.json',dict(status='all80_pairs_posthoc_only',new_matches=0,performance_samples_added=0,
        fixed_selection='no_candidate_selected',formal_statistics=formal['statistics'],pairs=pairs,events=events,
        totals=summary(pairs),by_opponent=groups,event_totals=event_totals,feedback_totals=fb_totals,
        command_totals=command_totals,posthoc_subgroups=subgroups,
        limitations=['Near launches are associations without command IDs, not caused-launch counts.',
        'True target type and pipeline queues are diagnostic only; never Actor inputs.',
        'Compared NN observation logs are recorded extracts, not complete NN snapshots.',
        'Missing next actors or truncated common trajectories are not zero differences.',
        'Posthoc subgroups do not provide new performance samples or adoption evidence.']))
    for name,data in [('pairs.csv',pairs),('changed_events.csv',events),('fire_commands.csv',commands),('launches.csv',launches),('shadow_exclusions.csv',suppressed)]:csv_save(name,data)
    save('source_verification.json',dict(status='all_consumed_sources_sha_verified',files=legacy.SOURCES,
        implementation_sha256=sha(Path(__file__)),legacy_reader_sha256=sha(OLD),new_matches=0,local_nn_simulator_started=False))
    assert not any(n in ('torch','ray') or n.startswith('ASRCAISim1') for n in sys.modules)
    print(json.dumps(dict(totals=summary(pairs),by_opponent=groups,event_totals=event_totals,feedback_totals=fb_totals,
        command_totals=command_totals,posthoc_subgroups=subgroups),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
