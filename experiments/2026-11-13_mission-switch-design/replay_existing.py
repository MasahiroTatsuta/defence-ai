"""保存済みR0の80戦で参照設計の入力被覆/役割一致を監査。反実仮想の勝敗を作らない。"""
import base64,json,lzma,math,struct
from collections import Counter,defaultdict
from pathlib import Path
import hashlib
from reference import Aircraft,MissionSwitch,PARAMS

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]


def decode(v):
    if not isinstance(v,dict):return v
    tag=v['@']
    if tag=='dict':return {k:decode(x) for k,x in v['items']}
    if tag in ('list','tuple'):return [decode(x) for x in v['items']]
    assert tag=='array' and v['dtype']=='<f4'
    raw=base64.b64decode(v['data'],validate=True);a=list(struct.unpack('<'+'f'*(len(raw)//4),raw))
    assert all(math.isfinite(x) for x in a)
    for n in reversed(v['shape'][1:]):a=[a[i:i+n] for i in range(0,len(a),n)]
    return a
def p(v):return (v[0]*200000,v[1]*200000,v[2]*20000)
def vel(v):return tuple(x*v[3]*300 for x in v[4:7])
def save(n,o):(HERE/n).write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def main():
    sources=json.loads((ROOT/'experiments/2026-11-13_mission-trace-diagnostic/case_sources.json').read_bytes())
    pins=json.loads((ROOT/'experiments/2026-11-13_mission-trace-diagnostic/source_pins.json').read_bytes())
    cases=[];totals=Counter();frames=0;disagreements=0
    for source in sources:
        if source['variant']!='R0':continue
        path=ROOT/source['case_path']/'calls.jsonl.xz';assert hashlib.sha256(path.read_bytes()).hexdigest()==pins[str(path.relative_to(ROOT))]
        by=defaultdict(list)
        with lzma.open(path,'rt') as f:
            for line in f:
                r=json.loads(line)
                if r.get('kind')=='step' and r['module']=='SubmissionAgent':by[r['agent']].append(decode(r['input']['items'][0]))
        assert len(by)==4
        initial={name:p(rs[0]['parent'][0][9:]) for name,rs in by.items()};maps={}
        for name,rs in by.items():
            ids=[]
            for row in rs[0]['friend']:
                if row[7]==0 and row[16]==16:ids.append('escort')
                else:
                    matches=[k for k,q in initial.items() if math.dist(p(row),q)<.1];assert len(matches)==1;ids.append(matches[0])
            maps[name]=ids
        agents={name:MissionSwitch() for name in by};counts=Counter();local_disagree=0;own_unknown=0;max_d=0;chosen0=[]
        for n in range(max(map(len,by.values()))):
            decisions=[]
            for name,rs in by.items():
                if n>=len(rs):continue
                obs=rs[n];selfrow=obs['parent'][0][9:];me=Aircraft(name,p(selfrow),vel(selfrow),int(selfrow[8]));friends=[me];escort=None
                for id,row,m in zip(maps[name],obs['friend'],obs['observation_mask']['friend']):
                    if not m:continue
                    obj=Aircraft(id,p(row),vel(row),int(row[8]))
                    if id=='escort':escort=obj
                    else:friends.append(obj)
                enemies=[(p(row),vel(row)) for row,m in zip(obs['enemy'],obs['observation_mask']['enemy']) if m]
                missile=[row for row,m in zip(obs['enemy_missile'],obs['observation_mask']['enemy_missile']) if m]
                own_mws=any(math.dist(p(row),me.p)<=.1 for row in missile)
                if not own_mws and len(missile)==12:own_mws=None;own_unknown+=1
                out=agents[name].step(n*3,name,friends,escort,enemies,own_mws)
                assert out['bearing'] is None or math.isfinite(out['bearing'])
                counts[out['mode']]+=1;decisions.append(out)
                max_d=max(max_d,out.get('escort_planar_distance_m',0))
                if n==0:chosen0.append(out['guard'])
            guards={d['guard'] for d in decisions};local_disagree+=len(guards)>1
            assert sum(x['intervenes'] for x in decisions)<=1
            frames+=1
        assert len(set(chosen0))==1
        cases.append(dict(card_id=source['card_id'],seed=source['seed'],opponent=source['opponent'],color=source['color'],
                          calls=sum(counts.values()),modes=dict(counts),role_disagreement_frames=local_disagree,
                          initial_guard=chosen0[0],max_reference_guard_distance_m=max_d,self_MWS_unresolved_calls=own_unknown))
        totals.update(counts);disagreements+=local_disagree
    assert len(cases)==80 and sum(totals.values())==68600 and disagreements==0
    save('existing_input_replay.json',dict(status='passed_on_all80_saved_R0_cases',cases=cases,mode_counts=dict(totals),
        calls=sum(totals.values()),team_frames=frames,role_disagreement_frames=disagreements,
        params=PARAMS,parameter_sweep=False,new_performance_samples=0,native_action_conversion_checked=False,
        counterfactual_trajectory_or_score_estimated=False,observation_scope='each own Agent legal input; friendly slot identity fixed from own initial views; no enemy/IRST identity matching'))
    print(json.dumps(dict(status='passed',cases=80,calls=sum(totals.values()),modes=dict(totals),disagreement=disagreements)))


if __name__=='__main__':main()
