"""実シミュレータを起動せず保存版4の距離変化と行動要求を分析する。"""
import ast
from collections import Counter
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ARCHIVE=ROOT/'experiments/2026-09-24_h4-trace/recovered/h4_trace_20260924T155830Z_7bb3a2'
AGENT=ARCHIVE/'payload/eval/SubmissionAgent'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())


def split_change(p0,p1,e0,e1):
    """距離差を自機移動/護衛移動へ対称に分解する代数的恒等式（因果分解ではない）。"""
    r0=[a-b for a,b in zip(p0,e0)];r1=[a-b for a,b in zip(p1,e1)]
    d0=math.sqrt(sum(x*x for x in r0));d1=math.sqrt(sum(x*x for x in r1))
    if d0+d1==0:return 0.,0.
    projection=[(a+b)/(d0+d1) for a,b in zip(r0,r1)]
    own=sum((b-a)*u for a,b,u in zip(p0,p1,projection))/1000
    escort=-sum((b-a)*u for a,b,u in zip(e0,e1,projection))/1000
    assert math.isclose(own+escort,(d1-d0)/1000,abs_tol=1e-9)
    return own,escort


def get_actions(frame,own):
    mapping={agent:next(iter(group)) for agent,group in frame['state']['decisions'].items() if len(group)==1}
    return {mapping[k]:v[0] for k,v in frame['actions'].items() if k in mapping and mapping[k].startswith(f'{own}/{own}F')}


def analyze(row):
    path=ARCHIVE/row['directory']/'trace.jsonl.gz'
    with gzip.open(path,'rt') as stream:frames=[json.loads(line) for line in stream]
    own=row['color'];en='Blue' if own=='Red' else 'Red';escort=f'{own}/{own}E'
    names=[n for n in frames[0]['state']['fighters'] if n.startswith(f'{own}/{own}F')]
    per={n:dict(warning=Counter(),normal=Counter(),late=Counter(),last_warning_action=None,
                first_warning_action=None,first_departure_over_100km=None) for n in names}
    series=[];min_pairs={};launches={};first_all_far=None
    for i,frame in enumerate(frames):
        state=frame['state'];assets=state['fighters'];t=state['time'];alive=[n for n in names if assets[n]['alive']]
        distances={n:math.dist(assets[n]['pos'],assets[escort]['pos'])/1000 for n in alive}
        nearest=min(distances.values()) if distances else None
        if nearest is not None and nearest>100 and first_all_far is None:first_all_far=t
        for n,d in distances.items():
            if d>100 and per[n]['first_departure_over_100km'] is None:per[n]['first_departure_over_100km']=t
        for n in alive:
            for other,asset in assets.items():
                if not other.startswith(f'{en}/{en}F') or not asset['alive']:continue
                d=math.dist(assets[n]['pos'],asset['pos'])/1000
                if other not in min_pairs or d<min_pairs[other]['distance_km']:
                    min_pairs[other]=dict(distance_km=d,time=t,own_fighter=n)
        for n,m in state['missiles'].items():
            if n not in launches:launches[n]=dict(time=m['launched_time']['value'],team=m['team'],target=m['target'].get('truth') if m['target'] else None)
        series.append(dict(condition=f'{row["seed"]}_{own}',time=t,nearest_guard_distance_km=nearest,
            own_fighters_alive=len(alive),escort_alive=assets[escort]['alive']))
        if not i:continue
        pre=frames[i-1]['state'];actions=get_actions(frame,own)
        decisions={n:d for group in state['decisions'].values() for n,d in group.items()}
        assert frame['action_time']==pre['time'] and t-pre['time']==3
        for n,a in actions.items():
            assert pre['fighters'][n]['alive']
            warned=bool(pre['fighters'][n]['mws']['track'])
            assert (decisions[n]['Horizontal'][0]=='Az_NED')==warned
            move,emove=split_change(pre['fighters'][n]['pos'],assets[n]['pos'],pre['fighters'][escort]['pos'],assets[escort]['pos'])
            bucket=per[n]['warning' if warned else 'normal']
            bucket['samples']+=1;bucket['own_motion_km']+=move;bucket['escort_motion_km']+=emove
            bucket['distance_increase_km']+=move+emove
            bucket['positive_target_requests']+=a['target']>0
            bucket['accepted_fire_commands']+=bool(decisions[n]['Fire'][0])
            if warned:
                per[n]['last_warning_action']=pre['time']
                if per[n]['first_warning_action'] is None:per[n]['first_warning_action']=pre['time']
            if pre['time']>=429:  # 敗戦で全機のMWSが解消した後。記述用、方策の発動条件には使わない。
                late=per[n]['late'];late['samples']+=1;late['positive_target_requests']+=a['target']>0
                late['accepted_fire_commands']+=bool(decisions[n]['Fire'][0]);late['warning_samples']+=warned
                late['distance_increase_km']+=move+emove;late['own_motion_km']+=move;late['escort_motion_km']+=emove
        for n in names:
            if pre['fighters'][n]['alive']:
                assert n in actions
    for n,item in per.items():
        initial=math.dist(frames[0]['state']['fighters'][n]['pos'],frames[0]['state']['fighters'][escort]['pos'])/1000
        last=next(f['state'] for f in frames[1:] if not f['state']['fighters'][n]['alive']) if not frames[-1]['state']['fighters'][n]['alive'] else frames[-1]['state']
        end=math.dist(last['fighters'][n]['pos'],last['fighters'][escort]['pos'])/1000
        assert math.isclose(sum(item[k]['distance_increase_km'] for k in ('warning','normal')),end-initial,abs_tol=1e-8)
        item.update(initial_distance_km=initial,final_or_death_distance_km=end)
    requested=sum(v['late']['positive_target_requests'] for v in per.values())
    accepted=sum(v['late']['accepted_fire_commands'] for v in per.values())
    return dict(seed=row['seed'],color=own,outcome=row['outcome'],score=row['score'],
        trace_file_sha256=sha(path),trace_manifest_sha256=sha(path.parent/'trace_manifest.json'),
        first_all_alive_fighters_over_100km=first_all_far,nearest_fighter_to_each_enemy=min_pairs,
        per_fighter=per,late_positive_requests=requested,late_accepted_fire_commands=accepted,
        late_actual_launches=sum(x['team']==own and x['time']>=429 for x in launches.values()),
        last_actual_launch_time=max((x['time'] for x in launches.values() if x['team']==own),default=None),
        launches=launches),series,frames


def main():
    assert split_change([1,0,0],[2,0,0],[0,0,0],[0,0,0])==(0.001,0.)
    assert split_change([2,0,0],[2,0,0],[0,0,0],[1,0,0])==(0.,-0.001)
    ledger=read(ARCHIVE/'recovery.json')
    for rel,h in ledger['sha256'].items():assert sha(ARCHIVE/rel)==h,rel
    config=read(AGENT/'agent_config.json')
    assert config['maxParentNum']==1 and config['maxFriendNum']==4 and config['maxEnemyNum']==5
    assert config['use_friend_position'] and config['use_friend_velocity'] and config['use_action_mask']
    assert config['dstAz_relative'] and config['use_override_evasion'] and config['use_Rmax_fire']
    mission=read(ARCHIVE/'matches/24092401_Blue_0/initial_config.json')['manager']
    for c in ('Red','Blue'):
        pattern=mission['CommunicationBuffers'][c+'Datalink']['participants'][0].split(':',1)[1]
        import re
        assert all(re.fullmatch(pattern,f'{c}/{c}{suffix}') for suffix in ('E','F1','F2','F3','F4'))
    methods={n.name:n.lineno for n in ast.walk(ast.parse((AGENT/'R8ContestPyAgentSample01.py').read_text())) if isinstance(n,ast.FunctionDef)}
    rows=[];series=[];frame_sets={}
    for row in read(ARCHIVE/'summary.json')['matches']:
        if row['repeat']:continue
        result,points,frames=analyze(row);rows.append(result);series.extend(points)
        frame_sets[f'{row["seed"]}_{row["color"]}']=frames
    result=dict(run=ARCHIVE.name,baseline_commit='8f60f0e',analysis_script_sha256=sha(Path(__file__)),
        source_files={str(p.relative_to(ROOT)):sha(p) for p in [AGENT/'agent_config.json',AGENT/'R8ContestPyAgentSample01.py',AGENT/'model_config.json']},
        source_method_lines={k:methods[k] for k in ['makeObs','extractFriendObservables','extractEnemyObservables','makeFriendStateObservation','makeActionMask','deploy','control']},
        conditions=rows,notes=['距離100kmと429秒は記述用。最適な護衛距離や汎用発動条件ではない。',
            '距離差の分解は実軌跡の恒等式で、回避OFFの反実仮想や因果寄与ではない。',
            '正のtarget番号は有効な航跡の存在を示すが、敵ID/射程/発射見送り理由は保存されていない。',
            'friendの護衛情報はコードと通信設定で利用経路を確認。学習済み方策が利用したかは未確認。'])
    (HERE/'analysis.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    with (HERE/'distance_series.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=list(series[0]));writer.writeheader();writer.writerows(series)
    # 描画のみ。torch/Ray/ASRCAISim1はimportしない。
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(12,4.8),layout='constrained')
    colors=['#2371ad','#d14936','#7560a8','#19836b']
    for row,color in zip(rows,colors):
        key=f'{row["seed"]}_{row["color"]}';points=[p for p in series if p['condition']==key]
        axes[0].plot([p['time'] for p in points],[p['nearest_guard_distance_km'] for p in points],label=f'{key}: {row["outcome"]}',color=color)
    axes[0].set(xlabel='Simulation time (s)',ylabel='Nearest alive fighter to own escort (km)',title='Four diagnostic conditions (one repeat each)')
    axes[0].legend(fontsize=8);axes[0].grid(alpha=.2)
    loss=frame_sets['24092401_Blue'];names=['Blue/BlueE','Red/RedF4','Blue/BlueF1','Blue/BlueF2','Blue/BlueF4']
    for n in names:
        points=[f['state']['fighters'][n]['pos'] for f in loss if f['state']['fighters'][n]['alive']]
        line,=axes[1].plot([p[0]/1000 for p in points],[p[1]/1000 for p in points],label=n)
        axes[1].scatter(points[0][0]/1000,points[0][1]/1000,color=line.get_color(),s=15)
        axes[1].scatter(points[-1][0]/1000,points[-1][1]/1000,color=line.get_color(),marker='x',s=28)
    axes[1].set(xlabel='Simulator x (km)',ylabel='Simulator y (km)',title='Loss: 24092401 Blue (dot=start, x=last alive)')
    axes[1].set_aspect('equal',adjustable='box');axes[1].legend(fontsize=8);axes[1].grid(alpha=.2)
    fig.savefig(HERE/'guard_distance.svg');fig.savefig(HERE/'guard_distance.png',dpi=160);plt.close(fig)
    print(json.dumps([dict(seed=r['seed'],color=r['color'],all_far=r['first_all_alive_fighters_over_100km'],late_requests=r['late_positive_requests'],late_fire=r['late_accepted_fire_commands'],fighters=r['per_fighter']) for r in rows],ensure_ascii=False))


if __name__=='__main__':main()
