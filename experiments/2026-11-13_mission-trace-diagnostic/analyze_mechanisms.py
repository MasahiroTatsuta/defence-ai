#!/usr/bin/env python3
"""全派生時系列から遅延・射程・護衛距離を追加集計。事後診断で採否は変えない。"""
import csv
import hashlib
import itertools
import json
import lzma
import math
from collections import Counter,defaultdict
from pathlib import Path
import statistics
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def read(p):return json.loads(p.read_bytes())
def save(n,o):(HERE/n).write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def mean(a):
    a=[x for x in a if x is not None]
    return statistics.mean(a) if a else None
def quantile(a,q):
    a=sorted(x for x in a if x is not None)
    return a[round((len(a)-1)*q)] if a else None
def numeric(r):
    return {k:(None if v=='' else v if k in ('card_id','module','agent','target_range_class') else float(v)) for k,v in r.items()}


def main():
    if (HERE/'completion.json').exists():raise SystemExit('completed phase is immutable')
    sources={r['card_id']:r for r in read(HERE/'case_sources.json')}
    summaries={(r['card_id'],r['module']):r for r in read(HERE/'case_team_summary.json')}
    detail=[];commands=[];groups=defaultdict(Counter);delays=Counter();delay_distributions=defaultdict(Counter)
    controls={}
    for card,src in sources.items():
        initial=read(ROOT/src['case_path']/'initial_config.json');cfg=initial['factory']
        per={}
        for team in ('Red','Blue'):
            for n in range(1,5):
                pilot=cfg['PhysicalAsset'][f'{team}Fighter{n}']['config']['pilot']['model']
                delay=cfg['Controller'][pilot]['config']['delay'];assert 1<=delay<=5 and int(delay)==delay
                per[(team,n)]=delay
        controls[card]=per
    with lzma.open(HERE/'all_agent_calls.csv.xz','rt') as f:
        for (card,module,agent),rs in itertools.groupby(csv.DictReader(f),key=lambda r:(r['card_id'],r['module'],r['agent'])):
            rows=[numeric(r) for r in rs];s=summaries[card,module];key=s['opponent']+'/'+s['variant']+'/'+module
            team=agent.split('_')[0];number=int(agent.split(':')[0].split('_')[-1]);delay=controls[card][team,number];delays[delay]+=1
            drops=[i for i,r in enumerate(rows) if r['ammo_drop_next']==1]
            fire=[i for i,r in enumerate(rows) if r['filtered_target'] is not None and r['filtered_target']>0]
            # (t_i,t_i+3] is an observation interval, not a Shot timestamp.
            # Include both endpoints conservatively at perception/control boundaries.
            candidate={i:[j for j in fire if rows[i]['t']-rows[j]['t']<=delay<=rows[i]['t']+3-rows[j]['t']] for i in drops}
            reverse={j:[i for i,js in candidate.items() if j in js] for j in fire}
            c=groups[key];c['chains']+=1;c['calls']+=len(rows);c['commands']+=len(fire);c['drops']+=len(drops)
            c['drops_unique_delay_command']+=sum(len(js)==1 and len(reverse[js[0]])==1 for js in candidate.values())
            c['drops_no_delay_command']+=sum(not js for js in candidate.values());c['drops_ambiguous_delay_command']+=sum(len(js)>1 for js in candidate.values())
            for j in fire:
                r=rows[j];hits=reverse[j];candidates=[i for i in hits if len(candidate[i])==1]
                status='unique_observation_interval' if len(hits)==1 and len(candidates)==1 else 'ambiguous' if hits else 'tail_censored' if rows[-1]['t']<=r['t']+delay else 'no_drop_in_expected_interval'
                c['command_'+status]+=1
                item=dict(card_id=card,module=module,agent=agent,t=r['t'],configured_delay_s=delay,
                    configured_delay_is_external_audit_only=True,status=status,intervals=[(rows[i]['t']-r['t'],rows[i]['t']+3-r['t']) for i in hits])
                commands.append(item)
                if status=='unique_observation_interval':delay_distributions[str(delay)][str(tuple(item['intervals'][0]))]+=1
            for r in rows:
                armed=r['ammo']>0;request=r['target']>0;visible=r['enemies']>0;eligible=armed and r['any_in_range']>0
                c['requested_outside_but_alternative_range_proxy']+=request and r['target_range_class']=='outside' and eligible
                c['requested_outside_no_range_proxy']+=request and r['target_range_class']=='outside' and not r['any_in_range']
                c['eligible_no_request']+=eligible and not request
                c['eligible_no_request_selfMWS']+=eligible and not request and r['self_mws']>0
                c['eligible_no_request_no_selfMWS']+=eligible and not request and not r['self_mws']
                c['visible_armed_no_target_no_maxrange']+=armed and visible and not request and not r['any_in_max_range']
                c['visible_armed_no_target_has_maxrange']+=armed and visible and not request and r['any_in_max_range']>0
                c['last60_calls']+=r['t']>=s['duration_s']-60
                c['under_2100m_calls']+=r['altitude']<=2100
                c['over_14900m_calls']+=r['altitude']>=14900
                c['pitch_min_calls']+=r['pitch_deg']==-45;c['pitch_max_calls']+=r['pitch_deg']==15
                c['MWS_self_calls']+=r['self_mws']>0;c['MWS_pooled_calls']+=r['pooled_mws']>0
                c['pooled_MWS_without_self']+=r['pooled_mws']>0 and not r['self_mws']
                c['requests_inside_self_MWS']+=request and r['target_range_class']=='inside' and r['self_mws']>0
    # One frame per team/3s. Aircraft calls are NOT treated as independent trials.
    with lzma.open(HERE/'all_team_frames.jsonl.xz','rt') as f:
        for (card,module),it in itertools.groupby((json.loads(line) for line in f),key=lambda r:(r['card_id'],r['module'])):
            frames=list(it);s=summaries[card,module];late=[x for x in frames if x['t']>=s['duration_s']-60]
            first_far={str(k):next((x['t'] for x in frames if x['nearest_fighter_m'] is not None and x['nearest_fighter_m']>k*1000),None) for k in (40,60,100)}
            r={k:s[k] for k in ('card_id','module','opponent','variant','seed','color','result','terminal_alive','terminal_observed_ammo','duration_s')}
            r.update(frames=len(frames),late_frames=len(late),first_all_fighters_far_s=first_far,
                     first_enemy_s=s['first_enemy_s'],last_observation_s=frames[-1]['t'],
                     late_min_nearest_fighter_m=min((x['nearest_fighter_m'] for x in late if x['nearest_fighter_m'] is not None),default=None),
                     late_median_nearest_fighter_m=quantile((x['nearest_fighter_m'] for x in late),.5),
                     late_min_observed_enemy_m=min((x['nearest_observed_enemy_m'] for x in late if x['nearest_observed_enemy_m'] is not None),default=None),
                     late_missing_enemy_frames=sum(x['nearest_observed_enemy_m'] is None for x in late),
                     late_any_enemy_within60km=any(x['nearest_observed_enemy_m'] is not None and x['nearest_observed_enemy_m']<60000 for x in late),
                     last_observed_fighters=frames[-1]['alive_fighters'],last_nearest_fighter_m=frames[-1]['nearest_fighter_m'],
                     first_fighter_counts=[len(x['fighters']) for x in frames[:1]],
                     near40km_frame_fraction=sum(x['nearest_fighter_m'] is not None and x['nearest_fighter_m']<=40000 for x in frames)/len(frames))
            detail.append(r)
    mission={}
    for variant in ('R0','SwitchResidual'):
        for outcome in ('Win','Lose'):
            rs=[r for r in detail if r['module']=='SubmissionAgent' and r['variant']==variant and r['result']==outcome]
            mission[variant+'/'+outcome]=dict(cases=len(rs),
                all_last60_nearest_fighter_gt100km=sum(r['late_frames']>0 and r['late_min_nearest_fighter_m'] is not None and r['late_min_nearest_fighter_m']>100000 for r in rs),
                no_observed_enemy_within60km_last60=sum(r['late_frames']>0 and not r['late_any_enemy_within60km'] for r in rs),
                no_late_observation_cases=sum(r['late_frames']==0 for r in rs),
                last_nearest_fighter_km_median=quantile((r['last_nearest_fighter_m']/1000 for r in rs if r['last_nearest_fighter_m'] is not None),.5),
                last_nearest_fighter_km_min=min((r['last_nearest_fighter_m']/1000 for r in rs if r['last_nearest_fighter_m'] is not None),default=None),
                terminal_ammo_median=quantile((r['terminal_observed_ammo'] for r in rs),.5),
                mean_near40km_frame_fraction=mean(r['near40km_frame_fraction'] for r in rs))
    save('mission_cases.json',detail)
    with (HERE/'mission_cases.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(detail[0]),lineterminator='\n');w.writeheader();w.writerows(detail)
    save('command_delay_intervals.json',commands)
    save('mechanisms.json',dict(groups={k:dict(v) for k,v in groups.items()},mission_outcome_strata=mission,
         configured_delay_chain_counts=dict(delays),delay_interval_distribution={k:dict(v) for k,v in delay_distributions.items()},
         caveats=['configured delay only external own-aircraft setup audit; not fed to Agent',
                  'unique interval association is not native Shot or target identity verification',
                  'unknown native gates make range-only opportunities insufficient proof of missed viable shots',
                  'late geometry and Win/Lose strata are post-hoc descriptive; winners can share same weakness',
                  'no escort MWS in tensor cannot establish no native warning or no incoming missile']))
    print(json.dumps(dict(groups={k:dict(v) for k,v in groups.items() if k.endswith('SubmissionAgent')},mission=mission,delays=dict(delays)),ensure_ascii=False))


if __name__=='__main__':main()
