"""設計生成器をimportせず、カード・予算・保持原本・幾何の式を独立照合。"""
import ast,hashlib,json,math
from collections import Counter
from datetime import datetime,timezone,timedelta
from decimal import Decimal
from pathlib import Path

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];MIB=1024**2
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    full=read(HERE/'full_pipeline_budget.json');pilot=read(HERE/'pilot_budget.json');cards=read(HERE/'cards.json');jobs=read(HERE/'jobs.json')
    assert len(cards)==559 and len(jobs)==77
    assert Counter(c['phase'] for c in cards)==dict(native=12,resource=20,exploration=160,confirmation=360,ZIP=7)
    assert len({c['card_id'] for c in cards})==559 and len({j['id'] for j in jobs})==77
    assert Counter(n for j in jobs for n in j['cards'])==Counter(c['card_id'] for c in cards)
    lookup={c['card_id']:c for c in cards};seen=set()
    for j in jobs:assert set(j['requires'])<=seen;seen.add(j['id'])
    slots={c['seed_slot'] for c in cards};assert len(slots)==85 and all(type(s) is str for s in slots)
    for phase,count in [('exploration',20),('confirmation',45)]:
        cs=[c for c in cards if c['phase']==phase];blocks={}
        for c in cs:blocks.setdefault(c['seed_slot'],set()).add((c['opponent'],c['color'],c['variant']))
        assert len(blocks)==count and all(b=={(o,c,a) for o in ('B26','A25') for c in ('Red','Blue') for a in ('R0','G1')} for b in blocks.values())
    assert not {c['seed_slot'] for c in cards if c['phase']=='exploration'}&{c['seed_slot'] for c in cards if c['phase']=='confirmation'}
    assert sum(full['allocations_MiB'].values())==1466 and sum(pilot['allocations_MiB'].values())==320
    # Normal-job caps are subsets of the component reservations, with no missing retry pool.
    for phase,key in [('native','native12'),('resource','resource20'),('exploration','exploration160'),('confirmation','confirmation360'),('ZIP','selected_ZIP7')]:
        assert sum(j['retention_MiB'] for j in jobs if j['phase']==phase)==full['allocations_MiB'][key]
    assert full['allocations_MiB']['one_CPU_retry_max8cases']>=8*4+2
    assert sum(j['phase'] in ('source_contract','native','resource') for j in jobs)==pilot['normal_jobs']==10
    assert sum(len(j['cards']) for j in jobs if j['phase'] in ('native','resource'))==pilot['normal_matches']==32
    assert full['upper_matches']==559+8 and full['upper_jobs']==77+2 and pilot['upper_matches']==32+8
    carry=read(HERE/'proposed_carry_inventory.json')
    for name,pin in carry.items():assert sha(ROOT/name)==pin['sha256'] and (ROOT/name).stat().st_size==pin['bytes'],name
    releases=sum((s['old_reserved_MiB']-s['proposed_keep_MiB'])*MIB for s in full['proposed_settlements'])
    assert releases==492*MIB==full['proposed_released_bytes']
    assert full['current_active_global_bytes']-releases+1466*MIB==full['proposed_global_reserved_bytes']==17152643825
    assert 16*1024**3-full['proposed_global_reserved_bytes']==full['retention_margin_bytes']==27225359
    assert full['total_wall_hours']==sum(full['phase_wall_hours'].values())==67 and pilot['total_wall_hours']==18
    at=datetime.fromisoformat(full['designed_at']);end=datetime.fromisoformat(full['original_deadline_utc'])
    assert end-at<timedelta(hours=67) and end-at>=timedelta(hours=18)
    assert full['deadline_fit'] is False and pilot['deadline_fit'] is True
    assert full['launch_ready'] is pilot['launch_ready'] is False and full['settlement_activated'] is False
    assert full['GPU_additional_seconds']==pilot['GPU_additional_seconds']==0 and full['new_POST']==0
    assert Decimal(full['GPU_prior_seconds'])==Decimal('73986.009')<Decimal(79200)
    # Independent quadratic entry calculation (b uses2*r.u), against the reference function.
    from reference import Aircraft,threat
    checked=0
    escort=Aircraft('E',(0.,0.,0.),(0.,0.,0.),0)
    for x in (0.,10000.,30000.,50000.,90000.,100000.):
        for y in (0.,10000.,40000.):
            for vx in (-1000.,-300.,0.,300.):
                for vy in (-100.,0.,100.):
                    a=vx*vx+vy*vy;b=2*(x*vx+y*vy);c=x*x+y*y-30000**2
                    entry=0. if c<=0 else None
                    if c>0 and a>0 and b<0 and b*b-4*a*c>=0:entry=(-b-math.sqrt(b*b-4*a*c))/(2*a)
                    valid=math.hypot(x,y)<=90000 and entry is not None and 0<=entry<=120
                    r=threat((x,y,0.),(vx,vy,0.),escort);assert (r is not None)==valid
                    if valid:assert math.isclose(r[0],entry,abs_tol=1e-9)
                    checked+=1
    replay=read(HERE/'existing_input_replay.json');assert replay['calls']==68600 and len(replay['cases'])==80 and replay['role_disagreement_frames']==0
    assert replay['mode_counts'].get('INTERCEPT',0)==0 and replay['counterfactual_trajectory_or_score_estimated'] is False
    for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p),feature_version=(3,10))
    result=dict(status='passed',cards=559,jobs=77,seed_slots=85,numeric_seeds_audited_or_reserved=False,carry_files_SHA_verified=len(carry),
        independently_checked_CV_cases=checked,full_hours=67,pilot_hours=18,full_deadline_fit=False,pilot_deadline_fit=True,
        full_retention_fits_after_proposed_settlement=True,proposal_not_activated=True,reference_only_no_native_compatibility_claim=True,new_matches=0,new_GPU_seconds=0)
    (HERE/'independent_check.json').write_text(json.dumps(result,indent=2)+'\n');print(result)


if __name__=='__main__':main()
