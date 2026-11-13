#!/usr/bin/env python3
"""解析器をimportせず原票へ戻る独立照合。別decoder(array.frombytes)で全行検査。"""
from array import array
import base64
from collections import Counter, defaultdict
import csv
from decimal import Decimal, localcontext
import hashlib
import itertools
import json
import lzma
import math
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def read(p):return json.loads(p.read_bytes())
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def mapping(v):
    assert v['@']=='dict'
    return dict(v['items'])
def floats(v):
    assert v['@']=='array' and v['dtype']=='<f4'
    a=array('f');a.frombytes(base64.b64decode(v['data'],validate=True))
    if sys.byteorder!='little':a.byteswap()
    assert len(a)==math.prod(v['shape']) and all(math.isfinite(x) for x in a)
    return list(a)
def meters(v):return (v[0]*200000,v[1]*200000,v[2]*20000)
def close(x,y):return math.isclose(float(x),float(y),rel_tol=1e-10,abs_tol=1e-7)


def main():
    pins=read(HERE/'source_pins.json')
    for name,h in pins.items():assert digest(ROOT/name)==h, name
    receipt=read(HERE/'scan_receipt.json')
    for name,p in receipt['files'].items():assert (HERE/name).stat().st_size==p['bytes'] and digest(HERE/name)==p['sha256']
    sources=read(HERE/'case_sources.json');summaries=read(HERE/'case_team_summary.json')
    expected={(s['card_id'],s['module']):s for s in summaries}; assert len(expected)==320
    source_by_id={s['card_id']:s for s in sources};assert len(source_by_id)==160
    accepted_ids=set()
    for p in (ROOT/'experiments/2026-11-12_half-performance/comparison_accepted').glob('exploration_*.json'):
        report=read(Path(read(p)['attempt'])/'recovery_done.json')
        accepted_ids.update(r['card_id'] for r in report['verified_rows'])
    assert accepted_ids==set(source_by_id)
    allcounts=Counter();initial_checked=0;range_checks=0;position_checks=0;agent_chains=0;checked_cases=0
    with lzma.open(HERE/'all_agent_calls.csv.xz','rt') as f:
        for card,derived in itertools.groupby(csv.DictReader(f),key=lambda r:r['card_id']):
            s=source_by_id[card];case=ROOT/s['case_path'];d=read(case/'0/validation_results.json')['details']['0']
            physical=read(case/'initial_physics.json');derived=list(derived)
            lookup={(r['module'],r['agent'],int(r['step'])):r for r in derived};assert len(lookup)==len(derived)
            counts=defaultdict(Counter);chains=defaultdict(list)
            with lzma.open(case/'calls.jsonl.xz','rb') as raw:
                for line in raw:
                    r=json.loads(line)
                    if r['kind']!='step':continue
                    m=r['module'];agent=r['agent'];n=len(chains[(m,agent)]);out=lookup.pop((m,agent,n))
                    obs=mapping(r['input']['items'][0]);p=floats(obs['parent']);friend=floats(obs['friend']);en=floats(obs['enemy']);rel=floats(obs['friend_enemy_relative'])
                    om=mapping(obs['observation_mask']);enemy_mask=floats(om['enemy']);friend_mask=floats(om['friend'])
                    action=mapping(r['action']['items'][0]);targ=action['target'];threshold=[0,.1,.2,.3,.4,.5][action['shotThreshold']]
                    assert int(out['t'])==n*3 and int(out['ammo'])==int(p[17]) and int(out['initial_ammo'])==int(p[16])
                    assert int(out['enemies'])==sum(enemy_mask) and int(out['target'])==targ
                    assert close(out['threshold'],threshold) and int(out['interval'])==[5,10,20,40,80][action['shotInterval']]
                    assert int(out['turn_deg'])==[-45,-30,-15,-10,-5,0,5,10,15,30,45][action['turn']]
                    assert int(out['pitch_deg'])==[-45,-30,-15,-10,-5,0,5,10,15][action['pitch']]
                    own=meters(p[9:12]);assert close(out['x'],own[0]) and close(out['y'],own[1]) and close(out['altitude'],-own[2])
                    assert abs(floats(obs['common'])[0]-min(10,(1800-n*3)/60))<1e-5
                    if n==0:
                        match=re.fullmatch(r'(Blue|Red)_\d+_([1-4]):Agent_\d+:Policy_\d+',agent);assert match
                        team,number=match.groups();world=physical[f'{team}/{team}F{number}']['pos']
                        transformed=(-world[1],world[0],world[2]) if team=='Blue' else (world[1],-world[0],world[2])
                        assert math.dist(own,transformed)<.03, (card,agent,own,transformed)
                        assert p[16]==p[17] and sum(p[3:9])==0
                        initial_checked+=1
                    assert n*3<d['diagnostics']['spent_time'] and d['step_count']*3==d['diagnostics']['spent_time']
                    eligible=[rel[j*6+2] for j in range(5) if enemy_mask[j]]
                    c=counts[m];c['calls']+=1;c['enemy_visible_calls']+=bool(eligible)
                    c['armed_enemy_visible_calls']+=bool(eligible) and p[17]>0
                    inrange=any(x<threshold-1e-5 for x in eligible)
                    assert int(out['any_in_range'])==inrange and int(out['any_in_max_range'])==any(x<.5-1e-5 for x in eligible)
                    c['range_proxy_eligible_calls']+=p[17]>0 and inrange
                    c['eligible_no_target_calls']+=p[17]>0 and inrange and targ==0
                    c['target_requests']+=targ>0;c['requests_empty']+=targ>0 and p[17]==0
                    norm=rel[(targ-1)*6+2] if targ else None
                    clas='none' if norm is None else 'inside' if norm<threshold-1e-5 else 'outside' if norm>threshold+1e-5 else 'boundary'
                    assert out['target_range_class']==clas
                    if targ: assert close(out['target_RNorm'],norm);range_checks+=1
                    c['requested_outside_range']+=clas=='outside';c['boundary_requests']+=clas=='boundary'
                    friends=[friend[i*21:(i+1)*21] for i in range(4) if friend_mask[i]]
                    escorts=[v for v in friends if v[7]==0 and v[16]==16 and v[17]==0]
                    assert int(out['escort_alive'])==len(escorts)
                    if escorts:
                        ep=meters(escorts[0]);assert close(out['escort_distance_m'],math.dist(ep,own))
                        ds=[math.dist(ep,meters(v)) for v in friends if v[7]>0]+[math.dist(ep,own)]
                        assert close(out['escort_nearest_fighter_m'],min(ds))
                        assert int(out['escort_fighters_within20km'])==sum(x<=20000 for x in ds)
                        assert int(out['escort_fighters_within40km'])==sum(x<=40000 for x in ds)
                        if eligible:assert close(out['escort_nearest_observed_enemy_m'],min(math.dist(ep,meters(en[j*7:j*7+3])) for j in range(5) if enemy_mask[j]))
                        position_checks+=1
                    mws=floats(obs['enemy_missile']);mm=floats(om['enemy_missile']);self_m=0;escort_m=0;unknown=0;ambiguous=0
                    for j in range(12):
                        if not mm[j]:continue
                        origin=meters(mws[j*9:j*9+3]);matches=[]
                        if math.dist(origin,own)<=.1:matches.append('self')
                        for v in friends:
                            if math.dist(origin,meters(v))<=.1:matches.append('escort' if v[7]==0 and v[16]==16 else 'friend')
                        if len(matches)==1:self_m+=matches[0]=='self';escort_m+=matches[0]=='escort'
                        elif not matches:unknown+=1
                        else:ambiguous+=1
                    assert int(out['self_mws'])==self_m and int(out['escort_mws'])==escort_m
                    assert int(out['mws_unassigned'])==unknown and int(out['mws_ambiguous'])==ambiguous
                    c['own_MWS_calls']+=self_m>0;c['pooled_MWS_calls']+=sum(mm)>0;c['mws_unassigned_rows']+=unknown;c['mws_ambiguous_rows']+=ambiguous
                    chains[(m,agent)].append((p,targ,clas,out))
            assert not lookup
            for (m,agent),rs in chains.items():
                agent_chains+=1;c=counts[m]
                for (p,targ,clas,out),(np,nt,nc,no) in zip(rs,rs[1:]):
                    onehot=np[3:9];assert sum(onehot)==1
                    cmd=onehot.index(1.);drop=p[17]-np[17]
                    assert int(out['filtered_target'])==cmd and int(out['ammo_drop_next'])==drop
                    assert cmd in (0,targ) and drop in (0,1)
                    c['known_followup_requests']+=targ>0;c['filtered_commands']+=cmd>0
                    c['observed_ammo_decrements']+=int(drop)
                    c['filtered_with_no_next_ammo_drop']+=cmd>0 and drop==0
                    c['ammo_drop_without_filtered']+=drop==1 and cmd==0
                    c['outside_with_filtered']+=clas=='outside' and cmd>0
                    c['inside_rejected_armed']+=clas=='inside' and p[17]>0 and cmd==0
                c['censored_requests']+=rs[-1][1]>0
                assert rs[-1][3]['filtered_target']=='' and rs[-1][3]['ammo_drop_next']==''
            for m,c in counts.items():
                exp=expected[(card,m)]
                for k,v in c.items():assert v==exp[k],(card,m,k,v,exp[k])
                assert exp['aggregate_launched_missiles']-exp['observed_ammo_decrements']==exp['unassigned_ammo_decrements']>=0
                allcounts.update(c)
            checked_cases+=1
    assert checked_cases==160 and agent_chains==1280 and initial_checked==1280
    assert allcounts['calls']==receipt['derived_calls']
    # Decimal score/paired SE is independently reconstructed from terminal raw scores.
    scores={}
    for s in sources:
        d=read(ROOT/s['case_path']/'0/validation_results.json')['details']['0']
        scores[s['opponent'],s['seed'],s['color'],s['variant']]=Decimal(str(d['scores'][s['color']]))
    decimal_deltas={}
    with localcontext() as ctx:
        ctx.prec=40
        for op in ('B26','A25'):
            ds=[sum(scores[op,seed,col,'SwitchResidual']-scores[op,seed,col,'R0'] for col in ('Red','Blue'))/2 for seed in range(27935000,27935020)]
            avg=sum(ds)/20;se=(sum((d-avg)**2 for d in ds)/19/20).sqrt()
            a=read(HERE/'analysis.json')['paired_candidate_minus_R0'][op]['score']
            assert abs(float(avg)-a['mean_delta'])<1e-14 and abs(float(se)-a['SE'])<1e-14
            decimal_deltas[op]=dict(mean=str(avg),SE=str(se))
    result=dict(status='passed',analysis_module_imported=False,decoder='independent stdlib array.frombytes',
        source_files_verified=len(pins),cases=checked_cases,agent_chains=agent_chains,initial_physics_transforms_checked=initial_checked,
        all_derived_rows_rechecked=allcounts['calls'],selected_range_checks=range_checks,escort_geometry_checks=position_checks,
        raw_counters=dict(allcounts),paired_score_decimal=decimal_deltas,
        scope='every raw policy call: timing, initial physics, action, firing chain, ammo, legal observed escort geometry, MWS origin; no native re-execution',
        new_matches=0,new_GPU_seconds=0)
    encoded=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    if (HERE/'completion.json').exists():assert (HERE/'independent_check.json').read_text()==encoded
    else:(HERE/'independent_check.json').write_text(encoded)
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
