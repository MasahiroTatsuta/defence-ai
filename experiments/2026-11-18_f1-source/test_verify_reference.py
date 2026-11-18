"""verify_reference.check_match の検査：stubでF1 adapterを時系列に動かした記録（計測側と同じ形）が通り、
記録を1か所書き換えたもの・腕の取り違えは違反として検出されること。"""
import copy,hashlib,itertools,json,types
import test_agent as T
from verify_reference import check_match, Violation


def sha16(x):return hashlib.sha256(str(x).encode()).hexdigest()[:16]


def probe_rows(own,missiles,scene,targets,arm='F1'):
    """計測Notebookの probe と同じ形の行：input（合法snapshot）・nn_action・applied_action・decision・f1_probe。"""
    T.adapter.FIRE_DISCIPLINE=(arm=='F1');rows=[]
    a,name,raw=T.agent(own,missiles,scene)
    for step,target in enumerate(targets):
        T.CLOCK['t']=3.*step;nn=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
        snap=T.adapter._snapshot(a,name,a.ourObservables[0],a.mws[0])
        applied=T.adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(nn))
        d=copy.deepcopy(a._s1_last_decision)
        t,own_name,friends,escort,enemies,mws=snap
        row=dict(input=dict(t=t,own=own_name,friends=[dict(name=f.name,p=list(f.p),v=list(f.v),ammo=f.ammo) for f in friends],
                 escort=dict(name=escort.name,p=list(escort.p),v=list(escort.v),ammo=escort.ammo),enemies=[[list(p),list(v)] for p,v in enemies],own_mws=mws),
                 nn_action=nn,applied_action=dict(applied),decision=d)
        f=d.get('f1')
        if f is not None and f['inflight'] is not None:
            track=a.lastTrackInfo[f['track_index']];entries=[]
            for i,obs in enumerate(a.ourObservables):
                if not obs.contains_p('/weapon/missiles'):continue
                for j,m in enumerate(obs.at_p('/weapon/missiles')):
                    if m.at('isAlive')() and m.at('hasLaunched')():
                        tgt=T.Track(m['target']);entries.append(dict(friend=i,slot=j,id=sha16(tgt.ident),nil=tgt.ident is None,mode=m.at('mode')(),target_p=list(tgt.p)))
            row['f1_probe']=dict(candidate_id=sha16(track.ident),candidate_nil=track.ident is None,inflight=entries)
        rows.append(json.loads(json.dumps(row)))
    T.adapter.FIRE_DISCIPLINE=True
    return rows


def violates(rows,arm):
    try:check_match(rows,arm)
    except Violation:return True
    return False


def main():
    n=0;summary={}
    for own,missiles,scene in itertools.product(('F1','F4'),T.MISSILES,T.SCENES):
        targets=list(range(0,min(len(T.SCENES[scene])+2,6)))
        for arm in ('F1','S1a'):
            rows=probe_rows(own,missiles,scene,targets,arm)
            out=check_match(rows,arm);n+=1
            if arm=='F1':
                for k,v in out.items():
                    if isinstance(v,int):summary[k]=summary.get(k,0)+v
    assert summary['vetoed']>0 and summary['exempt']>0 and summary['candidates']>0 and summary['no_target']>0
    # 1か所の書き換えはすべて違反として検出する
    base=probe_rows('F1','mixed',4,[0,1,2,3,4,5])
    vetoed=next(i for i,r in enumerate(base) if r['decision']['f1']['applied'])
    candidate=next(i for i,r in enumerate(base) if r['decision']['f1']['inflight'])
    exempt=next(i for i,r in enumerate(base) if r['decision']['f1']['exempt'])
    def mutate(fn):
        rows=copy.deepcopy(base);fn(rows);return rows
    cases=dict(
        target_kept_although_vetoed=lambda r:r[vetoed]['applied_action'].update(target=r[vetoed]['nn_action']['target']),
        target_zeroed_without_veto=lambda r:r[exempt]['applied_action'].update(target=0),
        pitch_changed=lambda r:r[0]['applied_action'].update(pitch=7),
        shot_threshold_changed=lambda r:r[1]['applied_action'].update(shotThreshold=5),
        same_flag_flipped=lambda r:r[candidate]['decision']['f1']['inflight'][0].__setitem__(2,not r[candidate]['decision']['f1']['inflight'][0][2]),
        probe_identity_changed=lambda r:next(p for p,x in zip(r[vetoed]['f1_probe']['inflight'],r[vetoed]['decision']['f1']['inflight']) if x[2]).update(id='0'*16),
        probe_identity_matches_extra=lambda r:next(p for p,x in zip(r[vetoed]['f1_probe']['inflight'],r[vetoed]['decision']['f1']['inflight']) if not x[2]).update(id=r[vetoed]['f1_probe']['candidate_id']),
        probe_list_shortened=lambda r:r[candidate]['f1_probe']['inflight'].pop(),
        f1_record_missing=lambda r:r[2]['decision'].pop('f1'),
        record_reason_changed=lambda r:r[vetoed]['decision']['f1'].update(reason='no target'),
        exempt_flag_false=lambda r:r[exempt]['decision']['f1'].update(exempt=False),
        nn_target_record_changed=lambda r:r[3]['decision']['f1'].update(nn_target=0),
        time_order=lambda r:r[4]['input'].update(t=0.0),
        escort_moved_inside=lambda r:r[exempt]['input']['enemies'][r[exempt]['nn_action']['target']-1][0].__setitem__(0,60000.))
    for name,fn in cases.items():
        assert violates(mutate(fn),'F1'),name;n+=1
    # 腕の取り違え：F1の記録をS1aとして検査、S1aの記録をF1として検査
    assert violates(base,'S1a');n+=1
    s1a_rows=probe_rows('F1','mixed',4,[0,1,2,3,4,5],'S1a')
    assert violates(s1a_rows,'F1');n+=1
    s1a_rows[1]['applied_action']['target']=0
    assert violates(s1a_rows,'S1a');n+=1
    print('verify_reference checks passed:',n,'summary over F1 records:',summary)


if __name__=='__main__':main()
