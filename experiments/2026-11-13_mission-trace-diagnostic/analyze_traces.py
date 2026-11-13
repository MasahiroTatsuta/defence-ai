#!/usr/bin/env python3
"""保存済み160戦を全走査。stdlibのみ、Agent/native/ML/ネットワークを実行しない。"""
import base64
import csv
import hashlib
import json
import lzma
import math
import statistics
import struct
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PERF = ROOT/'experiments/2026-11-12_half-performance'
CFG = json.loads((HERE/'agent_config_reference.json').read_bytes())
SHAPES = {'common':[1], 'parent':[1,30], 'friend':[4,21], 'enemy':[5,7],
          'enemy_2d':[20,9], 'friend_missile':[16,20], 'enemy_missile':[12,9],
          'friend_enemy_relative':[5,5,6]}
PINS = {}


def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name, value): (HERE/name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
def pin(p):
    h=sha(p); PINS[str(p.relative_to(ROOT))]=h
    return h
def mean(values):
    a=[x for x in values if x is not None]
    return statistics.mean(a) if a else None
def minimum(values):
    a=[x for x in values if x is not None]
    return min(a) if a else None
def pos(v): return [v[0]*200000, v[1]*200000, v[2]*20000]
def vel(v): return [x*v[3]*300 for x in v[4:7]]
def distance(a,b): return math.dist(a,b)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def signature(v): return tuple(v[i] for i in (7,16,17,18,19,20))


def unpack(v):
    if not isinstance(v, dict): return v
    tag=v.get('@')
    if tag=='dict': return {k:unpack(x) for k,x in v['items']}
    if tag in ('tuple','list'): return [unpack(x) for x in v['items']]
    assert tag=='array' and v['dtype']=='<f4', ('unsupported packed value',tag,v.get('dtype'))
    dims=v['shape']; count=math.prod(dims); raw=base64.b64decode(v['data'],validate=True)
    assert len(raw)==count*4
    values=list(struct.unpack('<'+'f'*count,raw)); assert all(math.isfinite(x) for x in values)
    for n in reversed(dims[1:]): values=[values[i:i+n] for i in range(0,len(values),n)]
    return values


def discover():
    rows=[]
    for receipt in sorted((PERF/'comparison_accepted').glob('exploration_*.json')):
        a=read(receipt); pin(receipt); attempt=Path(a['attempt']); recovery=attempt/'job01/recovered'
        invpath=recovery/'inventory.json'; assert pin(invpath)==a['inventory_sha256']
        inventory=read(invpath); reportpath=attempt/'recovery_done.json'; pin(reportpath); report=read(reportpath)
        assert report['status']=='all_raw_independently_verified'
        for row in report['verified_rows']:
            assert row['verified'] and row['error'] is None and row['phase']=='exploration'
            paths=list((recovery/'files').glob('*/matches/'+row['card_id'])); assert len(paths)==1
            case=paths[0]
            for name in ('calls.jsonl.xz','stream_manifest.json','initial_config.json','initial_physics.json',
                         '0/validation_results.json','metrics.json','check.json','replay.json','card.json'):
                path=case/name; expected=inventory[str(path.relative_to(recovery))]
                assert path.stat().st_size==expected['bytes'] and pin(path)==expected['sha256'], str(path)
            assert sha(case/'0/validation_results.json')==row['raw_result_sha256']
            rows.append((row,case))
    assert len(rows)==160 and len({r['card_id'] for r,p in rows})==160
    expected={(seed,opp,color,variant) for seed in range(27935000,27935020)
              for opp in ('B26','A25') for color in ('Red','Blue') for variant in ('R0','SwitchResidual')}
    assert {(r['seed'],r['opponent'],r['color'],r['variant']) for r,p in rows}==expected
    return sorted(rows,key=lambda x:x[0]['card_id'])


def extract(row,case):
    data=read(case/'0/validation_results.json'); detail=data['details']['0']; diag=detail['diagnostics']
    assert detail['error'] is False and detail['endReason']=='ELIMINATION'
    assert data['own']==row['color'] and detail['scores'][row['color']]==row['score']
    assert detail['step_count']*3==diag['spent_time']
    initial=read(case/'initial_config.json'); ruler=initial['factory']['Ruler'][initial['manager']['Ruler']]['config']
    assert ruler['maxTime']==1800 and ruler['terminalAtElimination'] and not ruler['enableAdditionalTime']
    assert ruler['modelNamesToBeConsideredForElimination']=={'Blue':['.*Escorted.*'],'Red':['.*Escorted.*']}
    for a in ('Agent_0','Agent_1'): assert initial['factory']['Agent'][a]['config']==CFG
    manifest=read(case/'stream_manifest.json'); records=defaultdict(list); kinds=Counter(); rawhash=hashlib.sha256(); nbytes=0
    with lzma.open(case/'calls.jsonl.xz','rb') as f:
        for line in f:
            rawhash.update(line); nbytes+=len(line); rec=json.loads(line); kinds[rec['kind']]+=1
            if rec['kind']!='step': continue
            assert rec['module'] in ('SubmissionAgent','OpponentAgent') and rec['neural'] is True
            inp=rec['input']; assert inp['@']=='tuple'
            encoded=dict(inp['items'][0]['items'])
            assert set(encoded)==set(SHAPES)|{'observation_mask','action_mask'}
            for k,shape in SHAPES.items(): assert encoded[k]['shape']==shape
            obs=unpack(inp['items'][0]); action=unpack(rec['action']); mask=obs['observation_mask']
            assert len(action)==1 and set(action[0])=={'turn','pitch','target','shotInterval','shotThreshold'}
            assert inp['items'][2] is False and inp['items'][4]==rec['agent']
            assert mask['parent']==[1.0]
            for name,maskvalues in mask.items():
                values=sum(maskvalues,[]) if name=='friend_enemy_relative' else maskvalues
                assert all(v in (0.,1.) for v in values)
            ac=action[0]
            for k,v in ac.items(): assert isinstance(v,int) and obs['action_mask'][0][k][v]==1.
            assert obs['action_mask'][0]['target']==[1.]+mask['enemy']
            module=rec['module']; agent=rec['agent']; key=(module,agent); ordinal=len(records[key]); t=ordinal*3
            assert t<diag['spent_time']
            assert abs(obs['common'][0]-min(10,(1800-t)/60))<1e-5
            parent=obs['parent'][0]; own=parent[9:]; ownpos=pos(own); ownvel=vel(own)
            assert own[7].is_integer() and own[8].is_integer() and 0<=own[8]<=own[7]
            friends=[v for v,m in zip(obs['friend'],mask['friend']) if m]
            escorts=[v for v in friends if v[7]==0 and v[16]==16 and v[17]==0]
            assert len(escorts)<=1
            escort=escorts[0] if escorts else None; ep=pos(escort) if escort else None
            fighters=[own]+[v for v in friends if v[7]>0]
            enemies=[(i,v) for i,(v,m) in enumerate(zip(obs['enemy'],mask['enemy'])) if m]
            relative=obs['friend_enemy_relative'][0]
            for i,v in enemies: assert mask['friend_enemy_relative'][0][i]==1
            norms=[relative[i][2] for i,v in enemies]
            selected=ac['target']-1
            targetnorm=relative[selected][2] if selected>=0 else None
            targetpos=pos(obs['enemy'][selected]) if selected>=0 else None
            threshold=CFG['shotThresholdTable'][ac['shotThreshold']]
            mws=[v for v,m in zip(obs['enemy_missile'],mask['enemy_missile']) if m]
            self_mws=[]; escort_mws=[]; unmatched=[]; ambiguous=0
            alive=[('self',own)]+[('escort' if v[7]==0 and v[16]==16 else 'friend',v) for v in friends]
            for m in mws:
                origin=pos(m); candidates=[(name,distance(origin,pos(v))) for name,v in alive]
                close=[name for name,d in candidates if d<=.1]
                if len(close)==1:
                    if close[0]=='self': self_mws.append(m)
                    elif close[0]=='escort': escort_mws.append(m)
                elif not close: unmatched.append(min(d for name,d in candidates))
                else: ambiguous+=1
            heading=math.atan2(ownvel[1],ownvel[0])
            threat_dir=[sum(m[i] for m in self_mws) for i in range(3,6)]
            threat_norm=math.sqrt(dot(threat_dir,threat_dir)); speed=math.sqrt(dot(ownvel,ownvel))
            away=-dot(ownvel,threat_dir)/(speed*threat_norm) if threat_norm>1e-9 else None
            fm=[v for v,m in zip(obs['friend_missile'],mask['friend_missile']) if m]
            last=parent[3:9]; assert all(v in (0.,1.) for v in last)
            assert sum(last)==(0 if ordinal==0 else 1)
            r=dict(card_id=row['card_id'],module=module,agent=agent,step=ordinal,t=t,
                enemies=len(enemies),irst=int(sum(mask['enemy_2d'])),pooled_mws=len(mws),self_mws=len(self_mws),escort_mws=len(escort_mws),
                mws_unassigned=len(unmatched),mws_ambiguous=ambiguous,mws_capacity_reached=int(len(mws)==12),
                mws_nearest_unassigned_m=minimum(unmatched),friend_missiles=len(fm),friend_missile_capacity_reached=int(len(fm)==16),
                friend_missile_guided=sum(v[9]==1 for v in fm),friend_missile_self=sum(v[10]==1 for v in fm),friend_missile_memory=sum(v[11]==1 for v in fm),
                # Flight time offset7, target-distance8, mode9:12 verified from source.
                friend_missile_min_age_s=minimum(v[7]*60 for v in fm),
                ammo=int(own[8]),initial_ammo=int(own[7]),own_speed=speed,altitude=-ownpos[2],x=ownpos[0],y=ownpos[1],heading=heading,
                escort_alive=int(escort is not None),escort_distance_m=distance(ownpos,ep) if ep else None,
                escort_nearest_fighter_m=minimum(distance(pos(v),ep) for v in fighters) if ep else None,
                escort_fighters_within20km=sum(distance(pos(v),ep)<=20000 for v in fighters) if ep else None,
                escort_fighters_within40km=sum(distance(pos(v),ep)<=40000 for v in fighters) if ep else None,
                escort_nearest_observed_enemy_m=minimum(distance(pos(v),ep) for i,v in enemies) if ep else None,
                nearest_observed_enemy_m=minimum(distance(pos(v),ownpos) for i,v in enemies),min_RNorm=minimum(norms),
                any_in_range=int(any(v<threshold-1e-5 for v in norms)),any_in_max_range=int(any(v<.5-1e-5 for v in norms)),
                target=ac['target'],target_RNorm=targetnorm,target_distance_m=distance(ownpos,targetpos) if targetpos else None,
                threshold=threshold,interval=CFG['shotIntervalTable'][ac['shotInterval']],
                target_range_class=('none' if targetnorm is None else 'inside' if targetnorm<threshold-1e-5 else 'outside' if targetnorm>threshold+1e-5 else 'boundary'),
                turn_deg=CFG['turnTable'][ac['turn']],pitch_deg=CFG['pitchTable'][ac['pitch']],
                previous_filtered_target=last.index(1.) if sum(last) else None,
                filtered_target=None,ammo_drop_next=None,away_from_self_MWS_cos=away,
                _self=own,_friends=obs['friend'],_friend_mask=mask['friend'],_enemy=[pos(v) for i,v in enemies],
                _escort=ep,_ownpos=ownpos,_ownvel=ownvel)
            records[key].append(r)
    assert rawhash.hexdigest()==manifest['uncompressed_sha256'] and nbytes==manifest['uncompressed_bytes']
    assert sum(kinds.values())==manifest['rows'] and manifest['completed'] is True
    assert kinds['header']==1 and set(kinds)=={'header','step'}
    assert len(records)==8
    for key,rs in records.items():
        assert len(rs)<=detail['step_count']
        for a,b in zip(rs,rs[1:]):
            a['filtered_target']=b['previous_filtered_target']
            assert a['filtered_target'] in (0,a['target'])
            a['ammo_drop_next']=a['ammo']-b['ammo']; assert 0<=a['ammo_drop_next']<=1
    return records,detail,data,kinds


def summarize_team(row,module,records,detail,data):
    teams=[rs for (m,a),rs in records.items() if m==module]; assert len(teams)==4
    team=row['color'] if module=='SubmissionAgent' else ('Blue' if row['color']=='Red' else 'Red')
    first={rs[0]['agent']:rs[0] for rs in teams}; frames=[]; mismatches=[]
    allrows=[r for rs in teams for r in rs]
    # Friendly identity is inferred ONLY within each own team, from initial positions;
    # never match enemy/IRST row indices to aircraft identities.
    mappings={}
    for rs in teams:
        names=[]
        for v in rs[0]['_friends']:
            if v[7]==0 and v[16]==16: names.append('escort');continue
            candidates=[name for name,r in first.items() if distance(pos(v),r['_ownpos'])<.1]
            assert len(candidates)==1;names.append(candidates[0])
        assert len(set(names))==4 and rs[0]['agent'] not in names
        mappings[rs[0]['agent']]=names
    byagent={rs[0]['agent']:rs for rs in teams}
    for n in range(max(len(rs) for rs in teams)):
        current=[rs[n] for rs in teams if len(rs)>n]; assert current
        reference=current[0]
        for r in current:
            for name,v,alive in zip(mappings[r['agent']],r['_friends'],r['_friend_mask']):
                if name=='escort':
                    if alive: assert v[7]==0 and v[16]==16 and v[17]==0
                    continue
                other=byagent[name]
                assert bool(alive)==(n<len(other)), (row['card_id'],module,n,name,'call/mask discrepancy')
                if alive:
                    assert signature(v)==signature(other[n]['_self'])
                    err=distance(pos(v),other[n]['_ownpos'])
                    if err>.1: mismatches.append(err)
            assert r['escort_alive']==reference['escort_alive']
            if r['_escort'] and reference['_escort']: assert distance(r['_escort'],reference['_escort'])<.1
        assert not mismatches, ('time alignment shared-position discrepancy',max(mismatches))
        fr=dict(card_id=row['card_id'],module=module,t=n*3,alive_fighters=len(current),
            escort_alive=reference['escort_alive'],escort_pos=reference['_escort'],
            nearest_fighter_m=minimum(r['escort_distance_m'] for r in current),
            nearest_observed_enemy_m=minimum(r['escort_nearest_observed_enemy_m'] for r in current),
            escort_mws_present=any(r['escort_mws'] for r in current),self_mws_fighters=sum(r['self_mws']>0 for r in current),
            observed_enemy_count=max(r['enemies'] for r in current),requests=sum(r['target']>0 for r in current),
            filtered_commands=sum((r['filtered_target'] or 0)>0 for r in current),ammo_decrements=sum(r['ammo_drop_next'] or 0 for r in current),
            recorded_ammo=sum(r['ammo'] for r in current),any_armed_in_range=any(r['ammo']>0 and r['any_in_range'] for r in current),
            fighters=[dict(id=r['agent'],p=r['_ownpos'],a=r['ammo'],s=r['target'],f=r['filtered_target'],m=r['self_mws']) for r in current],
            observed_enemies=reference['_enemy'])
        frames.append(fr)
    win=(data['win']==1) if module=='SubmissionAgent' else (data['loss']==1)
    late=[f for f in frames if f['t']>=detail['diagnostics']['spent_time']-60]
    def first_time(pred):return next((f['t'] for f in frames if pred(f)),None)
    def count(pred):return sum(bool(pred(r)) for r in allrows)
    shots=detail['diagnostics']['launched_missiles'][team]
    observed_ammo=sum(r['ammo_drop_next'] or 0 for r in allrows)
    assert observed_ammo<=shots
    summary=dict(card_id=row['card_id'],seed=row['seed'],opponent=row['opponent'],variant=row['variant'],color=row['color'],module=module,team=team,
        team_policy=row['variant'] if module=='SubmissionAgent' else row['opponent'],result='Win' if win else 'Lose',
        score=detail['scores'][team],terminal_alive=detail['numAlives'][team],duration_s=detail['diagnostics']['spent_time'],
        calls=len(allrows),frames=len(frames),last_observation_s=frames[-1]['t'],unobserved_terminal_tail_s=detail['diagnostics']['spent_time']-frames[-1]['t'],
        enemy_visible_calls=count(lambda r:r['enemies']>0),armed_enemy_visible_calls=count(lambda r:r['enemies']>0 and r['ammo']>0),
        range_proxy_eligible_calls=count(lambda r:r['ammo']>0 and r['any_in_range']),
        eligible_no_target_calls=count(lambda r:r['ammo']>0 and r['any_in_range'] and r['target']==0),
        target_requests=count(lambda r:r['target']>0),known_followup_requests=count(lambda r:r['target']>0 and r['filtered_target'] is not None),
        censored_requests=count(lambda r:r['target']>0 and r['filtered_target'] is None),
        requested_outside_range=count(lambda r:r['target']>0 and r['target_range_class']=='outside'),
        outside_with_filtered=count(lambda r:r['target_range_class']=='outside' and (r['filtered_target'] or 0)>0),
        boundary_requests=count(lambda r:r['target_range_class']=='boundary'),
        inside_rejected_armed=count(lambda r:r['target_range_class']=='inside' and r['ammo']>0 and r['filtered_target']==0),
        requests_empty=count(lambda r:r['target']>0 and r['ammo']==0),
        filtered_commands=count(lambda r:(r['filtered_target'] or 0)>0),
        observed_ammo_decrements=observed_ammo,aggregate_launched_missiles=shots,unassigned_ammo_decrements=shots-observed_ammo,
        filtered_with_no_next_ammo_drop=count(lambda r:(r['filtered_target'] or 0)>0 and r['ammo_drop_next']==0),
        ammo_drop_without_filtered=count(lambda r:r['ammo_drop_next']==1 and not r['filtered_target']),
        hits=detail['diagnostics']['hit_counts'][team],
        first_enemy_s=first_time(lambda f:f['observed_enemy_count']>0),first_request_s=first_time(lambda f:f['requests']>0),
        first_filtered_s=first_time(lambda f:f['filtered_commands']>0),first_ammo_drop_s=first_time(lambda f:f['ammo_decrements']>0),
        first_armed_range_s=first_time(lambda f:f['any_armed_in_range']),first_escort_mws_s=first_time(lambda f:f['escort_mws_present']),
        escort_mws_frames=sum(f['escort_mws_present'] for f in frames),
        escort_threat_with_defender_within20km_frames=sum(f['escort_mws_present'] and f['nearest_fighter_m'] is not None and f['nearest_fighter_m']<=20000 for f in frames),
        escort_threat_nearest_fighter_mean_m=mean(f['nearest_fighter_m'] for f in frames if f['escort_mws_present']),
        late60_nearest_fighter_mean_m=mean(f['nearest_fighter_m'] for f in late),
        late60_observed_enemy_mean_m=mean(f['nearest_observed_enemy_m'] for f in late),
        late60_escort_mws_frames=sum(f['escort_mws_present'] for f in late),late60_frames=len(late),
        terminal_observed_ammo=frames[-1]['recorded_ammo'],terminal_observed_fighters=frames[-1]['alive_fighters'],
        own_MWS_calls=count(lambda r:r['self_mws']>0),pooled_MWS_calls=count(lambda r:r['pooled_mws']>0),
        mws_unassigned_rows=sum(r['mws_unassigned'] for r in allrows),mws_ambiguous_rows=sum(r['mws_ambiguous'] for r in allrows),
        mws_capacity_calls=sum(r['mws_capacity_reached'] for r in allrows),
        max_unassigned_origin_nearest_m=max((r['mws_nearest_unassigned_m'] or 0 for r in allrows),default=0),
        speed_mean=mean(r['own_speed'] for r in allrows),altitude_mean=mean(r['altitude'] for r in allrows),
        low_altitude2000_calls=count(lambda r:r['altitude']<=2100),high_altitude15000_calls=count(lambda r:r['altitude']>=14900),
        mean_away_cos_under_self_MWS=mean(r['away_from_self_MWS_cos'] for r in allrows),
        turn_extreme_calls=count(lambda r:abs(r['turn_deg'])==45),pitch_min_calls=count(lambda r:r['pitch_deg']==-45),
        pitch_max_calls=count(lambda r:r['pitch_deg']==15),
        friend_missile_capacity_calls=sum(r['friend_missile_capacity_reached'] for r in allrows))
    summary['first_request_after_enemy_s']=summary['first_request_s']-summary['first_enemy_s'] if summary['first_request_s'] is not None else None
    summary['first_filtered_after_request_s']=summary['first_filtered_s']-summary['first_request_s'] if summary['first_filtered_s'] is not None else None
    for r in allrows:
        r['turn_change_deg']=None;r['pitch_change_deg']=None;r['observed_heading_change_deg']=None
    for rs in teams:
        for a,b in zip(rs,rs[1:]):
            b['turn_change_deg']=abs(b['turn_deg']-a['turn_deg']);b['pitch_change_deg']=abs(b['pitch_deg']-a['pitch_deg'])
            b['observed_heading_change_deg']=math.degrees(math.remainder(b['heading']-a['heading'],2*math.pi))
    summary['mean_turn_change_deg']=mean(r['turn_change_deg'] for r in allrows)
    summary['mean_pitch_change_deg']=mean(r['pitch_change_deg'] for r in allrows)
    summary['mean_abs_observed_heading_change_deg']=mean(abs(r['observed_heading_change_deg']) for r in allrows if r['observed_heading_change_deg'] is not None)
    return summary,frames,allrows


def aggregate(summaries):
    groups={}; paired={}
    sum_keys=['calls','enemy_visible_calls','armed_enemy_visible_calls','range_proxy_eligible_calls','eligible_no_target_calls',
              'target_requests','known_followup_requests','censored_requests','requested_outside_range','outside_with_filtered','boundary_requests',
              'inside_rejected_armed','requests_empty','filtered_commands','observed_ammo_decrements','aggregate_launched_missiles',
              'unassigned_ammo_decrements','filtered_with_no_next_ammo_drop','ammo_drop_without_filtered','hits','own_MWS_calls',
              'pooled_MWS_calls','mws_unassigned_rows','mws_ambiguous_rows','mws_capacity_calls','escort_mws_frames',
              'escort_threat_with_defender_within20km_frames','friend_missile_capacity_calls']
    avg_keys=['score','duration_s','first_enemy_s','first_request_after_enemy_s','first_filtered_after_request_s',
              'first_escort_mws_s','late60_nearest_fighter_mean_m','late60_observed_enemy_mean_m','escort_threat_nearest_fighter_mean_m',
              'terminal_observed_ammo','speed_mean','altitude_mean','mean_away_cos_under_self_MWS','mean_turn_change_deg','mean_pitch_change_deg',
              'mean_abs_observed_heading_change_deg']
    for op in ('B26','A25'):
        for variant in ('R0','SwitchResidual'):
            for module in ('SubmissionAgent','OpponentAgent'):
                selected=[r for r in summaries if r['opponent']==op and r['variant']==variant and r['module']==module]
                assert len(selected)==40
                groups[op+'/'+variant+'/'+module]=dict(cases=40,wins=sum(r['result']=='Win' for r in selected),
                    sum={k:sum(r[k] for r in selected) for k in sum_keys},
                    mean={k:mean(r[k] for r in selected) for k in avg_keys},
                    losses_3plus_alive=sum(r['result']=='Lose' and r['terminal_alive']>=3 for r in selected),
                    losses_with_escort_MWS=sum(r['result']=='Lose' and r['escort_mws_frames']>0 for r in selected),
                    losses=sum(r['result']=='Lose' for r in selected))
        ps={}
        for k in avg_keys+['aggregate_launched_missiles','hits','target_requests','filtered_commands']:
            ds=[]
            for seed in range(27935000,27935020):
                block=[r for r in summaries if r['module']=='SubmissionAgent' and r['seed']==seed and r['opponent']==op]
                a=[r[k] for r in block if r['variant']=='R0']; b=[r[k] for r in block if r['variant']=='SwitchResidual']
                if any(v is None for v in a+b):continue
                ds.append(statistics.mean(b)-statistics.mean(a))
            ps[k]=dict(seed_blocks=len(ds),mean_delta=mean(ds),SE=statistics.stdev(ds)/math.sqrt(len(ds)) if len(ds)>1 else None)
        paired[op]=ps
    outcomes={}
    for v in ('R0','SwitchResidual'):
        for outcome in ('Win','Lose'):
            rs=[r for r in summaries if r['module']=='SubmissionAgent' and r['variant']==v and r['result']==outcome]
            outcomes[v+'/'+outcome]=dict(n=len(rs),mean={k:mean(r[k] for r in rs) for k in avg_keys},
                sum={k:sum(r[k] for r in rs) for k in sum_keys},escort_warning_cases=sum(r['escort_mws_frames']>0 for r in rs),
                warning_without20km_defender_cases=sum(r['escort_mws_frames']>0 and r['escort_threat_with_defender_within20km_frames']==0 for r in rs))
    return dict(groups=groups,paired_candidate_minus_R0=paired,outcome_conditioned_descriptive=outcomes,
                statistical_scope='post-hoc descriptive; 20 seeds block both colors; many outcomes examined; no adoption/causal claim; opponent views isolated')


def main():
    if (HERE/'completion.json').exists(): raise SystemExit('completed phase is immutable')
    budget=read(HERE/'budget.json'); assert datetime.now(timezone.utc)<datetime.fromisoformat(budget['phase_deadline_utc'])
    cases=discover();save('source_pins.json',PINS);summaries=[];sources=[];counts=Counter();writer=None
    with lzma.open(HERE/'all_agent_calls.csv.xz','wt',preset=1,newline='') as out, lzma.open(HERE/'all_team_frames.jsonl.xz','wt',preset=1) as frameout:
        for row,case in cases:
            records,detail,data,kinds=extract(row,case);counts.update(kinds)
            sources.append(dict(row,case_path=str(case.relative_to(ROOT)),stream_sha256=sha(case/'calls.jsonl.xz')))
            for module in ('SubmissionAgent','OpponentAgent'):
                summary,frames,allrows=summarize_team(row,module,records,detail,data);summaries.append(summary)
                for frame in frames:frameout.write(json.dumps(frame,separators=(',',':'),allow_nan=False)+'\n')
                for r in allrows:
                    public={k:v for k,v in r.items() if not k.startswith('_')}
                    if writer is None:writer=csv.DictWriter(out,fieldnames=list(public),lineterminator='\n');writer.writeheader()
                    writer.writerow(public)
            # No routine stdout polling; results written once after entire pass.
    with (HERE/'case_team_summary.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(summaries[0]),lineterminator='\n');w.writeheader();w.writerows(summaries)
    save('case_sources.json',sources);save('case_team_summary.json',summaries);save('analysis.json',aggregate(summaries))
    save('scan_receipt.json',dict(status='all_160_cases_and_both_saved_team_views_scanned',cases=160,team_cases=320,
        raw_record_counts=dict(counts),derived_calls=sum(s['calls'] for s in summaries),
        per_agent_chains=1280,source_files_SHA_verified=len(PINS),new_matches=0,new_GPU_seconds=0,
        caller_time_and_friendly_position_alignment_passed=True,paired_results_originals_unchanged=True,
        files={name:dict(bytes=(HERE/name).stat().st_size,sha256=sha(HERE/name)) for name in
               ['all_agent_calls.csv.xz','all_team_frames.jsonl.xz','case_team_summary.json','analysis.json','case_sources.json','source_pins.json']}))
    print(json.dumps(read(HERE/'scan_receipt.json'),ensure_ascii=False))


if __name__=='__main__': main()
