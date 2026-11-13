import itertools,json,math
from pathlib import Path
from reference import Aircraft as A,MissionSwitch,PARAMS,threat


def main():
    e=A('escort',(0.,0.,-10000.),(200.,0.,0.),0)
    friends=[A('F'+str(i),(i*1000.,0.,-2000.),(400.,0.,0.),4) for i in range(1,5)]
    n=0
    for order in itertools.permutations(friends):
        agents=[MissionSwitch() for _ in friends]
        out=[g.step(0,f.name,list(order),e,[]) for g,f in zip(agents,friends)]
        assert {r['guard'] for r in out}=={'F1'} and sum(r['intervenes'] for r in out)==1
        for r in out:
            if r['bearing'] is not None:assert math.isfinite(r['bearing']) and -math.pi<=r['bearing']<=math.pi
        n+=1
    g=MissionSwitch();assert g.step(0,'F1',friends,e,[])['mode']=='GUARD'
    close=((50000.,0.,-10000.),(-200.,0.,0.));far=((140000.,0.,-10000.),(-200.,0.,0.))
    assert threat(*close,e) is not None and threat(*far,e) is None
    assert g.step(3,'F1',friends,e,[close])['mode']=='INTERCEPT'
    assert g.step(6,'F1',friends,e,[],True)['mode']=='R0_EVADE'
    assert g.step(9,'F1',friends,e,[],None)['mode']=='R0_UNKNOWN_MWS'
    assert g.step(18,'F1',friends,e,[])['mode']=='INTERCEPT'
    assert g.step(21,'F1',friends,e,[])['mode']=='GUARD'
    distant=[A('F1',(61000.,0.,-2000.),(400.,0.,0.),4),*friends[1:]]
    assert g.step(24,'F1',distant,e,[close])['mode']=='RETURN'
    mid=[A('F1',(50000.,0.,-2000.),(400.,0.,0.),4),*friends[1:]]
    assert g.step(27,'F1',mid,e,[close])['mode']=='RETURN'
    near=[A('F1',(39000.,0.,-2000.),(400.,0.,0.),4),*friends[1:]]
    assert g.step(30,'F1',near,e,[])['mode']=='GUARD'
    exhausted=[A('F1',friends[0].p,friends[0].v,0),*friends[1:]]
    assert g.step(33,'F2',exhausted,e,[])['guard']=='F2'
    assert not MissionSwitch().step(3,'F1',friends,e,[])['intervenes']
    assert not g.step(36,'F2',exhausted,None,[])['intervenes']
    assert not g.step(39,'F2',[A(f.name,f.p,f.v,0) for f in friends],e,[])['intervenes']
    # Identical role and selected bearing under every enemy-row permutation.
    targets=[close,((40000.,10000.,-5000.),(-100.,-40.,0.)),far]
    first=[]
    for order in itertools.permutations(targets):
        z=MissionSwitch();z.step(0,'F1',friends,e,[]);first.append(z.step(3,'F1',friends,e,list(order)))
    assert all(x==first[0] for x in first)
    assert all(math.isfinite(v) for v in PARAMS.values())
    result=dict(status='passed',friendly_permutations=n,enemy_permutations=len(first),mode_hysteresis_and_stale_track_expiry=True,
                role_handoff_and_reset_checked=True,own_MWS_priority_checked=True,invalid_input_falls_back=True,
                native_yaw_conversion_or_flight_effect_tested=False,ML_or_ASRC_imported=False)
    (Path(__file__).parent/'reference_checks.json').write_text(json.dumps(result,indent=2)+'\n');print(result)


if __name__=='__main__':main()
