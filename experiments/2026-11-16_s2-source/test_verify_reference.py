"""verify_reference.py の検査。test_agent.py の境界stubでadapterを時系列に動かして行を作り、
正しい記録は通ること、1か所でも書き換えると Violation になることを確かめる。"""
import copy,math,types
import test_agent as T
from verify_reference import check_match,Violation,ARMS
adapter=T.adapter
PITCH=[math.radians(x) for x in T.PITCH_DEG]

def simulate(arm,mws_at=(30.,33.),no_launch_before=15.):
    """4機ぶんの行を作る。相手護衛の航跡は9秒から、RNormは0.8から3秒ごとに0.05ずつ下がる。"""
    f=ARMS[arm];adapter.STRIKERS=1;adapter.ALTITUDE_HOLD=f['ALTITUDE_HOLD'];adapter.FORCE_ESCORT_SHOT=f['FORCE_ESCORT_SHOT']
    if f['HOLD_ALTITUDE_M'] is not None:adapter.HOLD_ALTITUDE_M=f['HOLD_ALTITUDE_M']
    agents={own:T.agent(own,alt=10000.) for own in ('F1','F2','F3','F4')};rows=[]
    for step in range(22):
        t=3.*step;T.CLOCK['t']=t;T.RANGE.update(value=round(.8-.05*step,2),error=None);T.LAUNCH.update(value=t>=no_launch_before,error=None)
        for own,(a,name,raw) in agents.items():
            a.lastTrackInfo=T.tracks(3 if t>=9. else 1)
            m=[types.SimpleNamespace(dir=lambda:T.Vec([1.,0.,0.]))] if own=='F4' and t in mws_at else []
            nn=dict(turn=5,pitch=2,target=1,shotInterval=3,shotThreshold=2)
            snap=adapter._snapshot(a,name,a.ourObservables[0],m)
            applied=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],m,nn)
            rows.append(dict(input=dict(t=snap[0],own=snap[1],friends=[dict(name=x.name,p=list(x.p),v=list(x.v),ammo=x.ammo) for x in snap[2]],
                escort=dict(name=snap[3].name,p=list(snap[3].p),v=list(snap[3].v),ammo=0),enemies=[[list(p),list(v)] for p,v in snap[4]],own_mws=snap[5]),
                nn_action=dict(nn),applied_action=dict(applied),decision=copy.deepcopy(a._s1_last_decision),pitch_table=list(PITCH)))
    T.CLOCK['t']=0.;T.RANGE.update(value=.1,error=None);T.LAUNCH.update(value=True,error=None)
    return rows

def broken(rows,arm,edit):
    r=copy.deepcopy(rows);edit(r)
    try:check_match(r,arm)
    except Violation:return True
    return False

def main():
    summary={}
    for arm in ARMS:
        rows=simulate(arm);summary[arm]=check_match(rows,arm)
    s=summary
    assert s['S1a']['pitch_changed']==0 and s['S1a']['shot_forced']==0 and s['S1a']['intervened']==20
    assert s['S2a']['pitch_changed']==20 and s['S2a']['shot_forced']==0
    # RNormが0.5以下になるのは18秒から。18・39・60秒で差し替え（30・33秒は自機MWSで非介入）
    assert s['S2b']['shot_forced']==3 and s['S2b']['forced_max_rnorm']==.5 and s['S2c']['shot_forced']==3 and s['S2c']['pitch_changed']==20
    assert s['S2d']['shot_forced']==3 and s['S2d']['pitch_changed']==0 and s['S2d']['intervened']==20
    rows=simulate('S2b');strike=[i for i,r in enumerate(rows) if r['decision']['intervenes']];forced=[i for i in strike if r_forced(rows[i])]
    idle=[i for i,r in enumerate(rows) if not r['decision']['intervenes']];quiet=[i for i in strike if not r_forced(rows[i])]
    edits=dict(
        support_action_changed=lambda r:r[idle[0]]['applied_action'].update(pitch=7),
        pitch_not_reference=lambda r:r[strike[0]]['applied_action'].update(pitch=5),
        shot_changed_without_conditions=lambda r:r[quiet[0]]['applied_action'].update(target=2),
        forced_but_fields_wrong=lambda r:r[forced[0]]['applied_action'].update(shotThreshold=4),
        forced_flag_without_range=lambda r:r[forced[0]]['decision']['s2_shot'].update(rnorm=.6),
        forced_flag_not_launchable=lambda r:r[forced[0]]['decision']['s2_shot'].update(launchable=False),
        forced_inside_gap=lambda r:(r[quiet[-1]]['decision']['s2_shot'].update(forced=True,gap_ok=True,launchable=True,rnorm=.1),r[quiet[-1]]['applied_action'].update(target=2,shotInterval=0,shotThreshold=5)),
        wrong_track_index=lambda r:r[forced[0]]['decision']['s2_shot'].update(track_index=0),
        missing_record=lambda r:r[strike[0]]['decision'].pop('s2_altitude'),
        time_order=lambda r:r.reverse(),
        role_differs=lambda r:(r[idle[0]]['decision'].update(intervenes=True),))
    for name,edit in edits.items():assert broken(rows,'S2b',edit),name
    # 腕の取り違え：S2bの記録をS2a・S2c・S1aとして検査すると通らない
    for other in ('S1a','S2a','S2c','S2d'):assert broken(rows,other,lambda r:None),other
    assert not broken(rows,'S2b',lambda r:None)
    print('verify_reference tests passed',{k:(v['intervened'],v['pitch_changed'],v['shot_forced']) for k,v in summary.items()},'mutations rejected',len(edits)+4)
def r_forced(row):return bool(row['decision'].get('s2_shot',{}).get('forced'))
if __name__=='__main__':main()
