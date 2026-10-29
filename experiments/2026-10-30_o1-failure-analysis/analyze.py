"""既存原票のみの事後診断。真値は分析専用、Agent/学習/評価へは戻さない。"""
import collections,csv,gzip,hashlib,json,math,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
EXP=ROOT/'experiments/2026-10-29_o1-raw-cpu-exploration'
PLAN=ROOT/'experiments/2026-10-29_o1-raw-cpu-plan'
PINS={}

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):
    p=Path(p);PINS[str(p.relative_to(ROOT))]=sha(p)
    return json.loads(p.read_bytes())
def save(name,v):(HERE/name).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def estimate(xs):
    n=len(xs);m=statistics.mean(xs);se=statistics.stdev(xs)/math.sqrt(n) if n>1 else None
    return dict(n=n,mean=m,se=se,mean_over_se=m/se if se else None)
def describe(xs):
    xs=[x for x in xs if x is not None]
    return dict(n=len(xs),mean=statistics.mean(xs) if xs else None,median=statistics.median(xs) if xs else None,min=min(xs) if xs else None,max=max(xs) if xs else None)
def geometry(state,own,escort,threat=None):
    g=state['fighters'][escort];fs=[f for name,f in state['fighters'].items() if f['team']==own and name!=escort and f['alive']]
    result=dict(snapshot_time=state['time'],escort_alive=g['alive'],fighters_alive=len(fs),nearest_to_escort_km=min((math.dist(f['pos'],g['pos'])/1000 for f in fs),default=None),median_to_escort_km=statistics.median([math.dist(f['pos'],g['pos'])/1000 for f in fs]) if fs else None)
    if threat is not None:
        s=state['fighters'][threat]['pos'];e=g['pos'];direction=[s[i]-e[i] for i in (0,1)];den=sum(x*x for x in direction)
        result['threat_to_escort_km']=math.dist(s,e)/1000
        result['nearest_to_threat_km']=min((math.dist(f['pos'],s)/1000 for f in fs),default=None)
        between=[]
        if den:
            for f in fs:
                delta=[f['pos'][i]-e[i] for i in (0,1)];projection=sum(delta[i]*direction[i] for i in (0,1))/den
                if 0<=projection<=1:between.append(math.sqrt(sum((delta[i]-projection*direction[i])**2 for i in (0,1)))/1000)
        result['fighters_between_threat_and_escort']=len(between);result['closest_between_lateral_km']=min(between,default=None)
    return result

def case(folder,inv,arc):
    def checked(name):
        p=folder/name;pin=inv[str(p.relative_to(arc))]
        assert p.stat().st_size==pin['bytes'] and sha(p)==pin['sha256'];PINS[str(p.relative_to(ROOT))]=pin['sha256'];return p
    card=json.loads(checked('card.json').read_bytes());rr=json.loads(checked('0/validation_results.json').read_bytes());d=next(iter(rr['details'].values()))
    assert rr['status']=='success' and d['error'] is False
    own=card['color'];foe='Blue' if own=='Red' else 'Red'
    roles=json.loads(checked('truth_roles.json').read_bytes());ids=json.loads(checked('track_ids_final.json').read_bytes());manifest=json.loads(checked('truth_manifest.json').read_bytes())
    escort,= [n for n,r in roles.items() if r=='escort' and n.startswith(own+'/')];enemy_escort,=[n for n,r in roles.items() if r=='escort' and n.startswith(foe+'/')]
    events=[];digest=hashlib.sha256()
    with gzip.open(checked('truth_events.jsonl.gz'),'rb') as f:
        for line in f:
            digest.update(line);events.append(json.loads(line))
    assert digest.hexdigest()==manifest['events']['sha256'] and len(events)==manifest['events']['rows']
    for r in events:
        if 'target' in r:r['resolved_target']=ids.get(r['target'],r['target'])
    shots=[r for r in events if r['kind']=='Shot'];hits=[r for r in events if r['kind']=='Hit'];by_missile={r['missile']:r for r in shots}
    assert len(by_missile)==len(shots) and all(r['resolved_target'] in roles for r in shots)
    guard_hits=[r for r in hits if r['resolved_target']==escort]
    first_hit=min(guard_hits,key=lambda r:r['time']) if guard_hits else None
    first_hit_shot=by_missile.get(first_hit['missile']) if first_hit else None
    enemy_guard_shots=[r for r in shots if r['team']==foe and r['resolved_target']==escort]
    own_guard_shots=[r for r in shots if r['team']==own and r['resolved_target']==enemy_escort]
    anchor= first_hit_shot['time'] if first_hit_shot else None
    targets=sorted(set([0.,60.,120.,180.,240.,360.,480.,600.]+([anchor] if anchor is not None else [])))
    snapshots={};index=0;last=None;death=None;death_prev=None;count=0;digest=hashlib.sha256()
    with gzip.open(checked('trace.jsonl.gz'),'rb') as f:
        for line in f:
            digest.update(line);frame=json.loads(line);current=frame['state'];when=current['time'];count+=1
            assert last is None or when>last['time']
            while index<len(targets) and targets[index]<when:
                target=targets[index]
                if last is not None and target>=last['time']:snapshots[target]=geometry(last,own,escort,first_hit_shot['shooter'] if anchor==target else None)
                index+=1
            if death is None and not current['fighters'][escort]['alive']:
                death=when;death_prev=last['time'] if last else None
            last=current
    trace=json.loads(checked('trace_manifest.json').read_bytes());assert count==trace['frames'] and digest.hexdigest()==trace['trace_sha256']
    while index<len(targets):
        t=targets[index]
        if t==last['time']:snapshots[t]=geometry(last,own,escort,first_hit_shot['shooter'] if anchor==t else None)
        index+=1
    own_shots=[r for r in shots if r['team']==own];foe_shots=[r for r in shots if r['team']==foe]
    first_own=min((r['time'] for r in own_shots),default=None);first_foe=min((r['time'] for r in foe_shots),default=None)
    row=dict(card_id=card['card_id'],seed=card['seed'],color=own,arm=card['variant'],result='win' if rr['win'] else 'loss' if rr['loss'] else 'draw',score=d['scores'][own],end_reason=d['endReason'],end_sim_time=last['time'],own_escort=escort,enemy_escort=enemy_escort,own_escort_alive=last['fighters'][escort]['alive'],enemy_escort_alive=last['fighters'][enemy_escort]['alive'],own_combat_survivors=sum(f['alive'] for n,f in last['fighters'].items() if roles[n]=='fighter' and f['team']==own),own_shots=len(own_shots),own_hits=sum(r['team']==own for r in hits),enemy_shots=len(foe_shots),first_own_shot=first_own,first_enemy_shot=first_foe,own_shots_at_enemy_escort=len(own_guard_shots),first_own_shot_at_enemy_escort=min((r['time'] for r in own_guard_shots),default=None),enemy_shots_at_own_escort=len(enemy_guard_shots),first_enemy_shot_at_own_escort=min((r['time'] for r in enemy_guard_shots),default=None),own_escort_first_hit=first_hit['time'] if first_hit else None,own_escort_death_frame=death)
    for t in (0,60,120,180,240,360,480,600):
        value=snapshots.get(float(t));row['alive_at_'+str(t)]=value['escort_alive'] if value else None;row['nearest_escort_km_at_'+str(t)]=value['nearest_to_escort_km'] if value else None
    unique_death_hit= bool(first_hit and death is not None and death_prev is not None and death_prev<first_hit['time']<=death and len([r for r in guard_hits if death_prev<r['time']<=death])==1)
    row['unique_hit_in_escort_death_step']=unique_death_hit
    row['first_hit_shooter']=first_hit_shot['shooter'] if first_hit_shot else None;row['first_hit_shot_time']=anchor
    row['own_shot_at_shooter_before_launch']=any(r['resolved_target']==first_hit_shot['shooter'] and r['time']<anchor for r in own_shots) if first_hit_shot else None
    row['own_shot_at_shooter_before_hit']=any(r['resolved_target']==first_hit_shot['shooter'] and r['time']<first_hit['time'] for r in own_shots) if first_hit_shot else None
    row['first_own_shot_at_shooter']=min((r['time'] for r in own_shots if first_hit_shot and r['resolved_target']==first_hit_shot['shooter']),default=None)
    g=snapshots.get(anchor) if anchor is not None else None
    if g is not None:
        for k,v in g.items():row['at_hit_shot_'+k]=v
        row['hit_shot_snapshot_lag_seconds']=anchor-g['snapshot_time']
    return row

def main():
    state=read(EXP/'state.json');rows=[]
    for item in state['jobs'].values():
        if not item.get('accepted_attempt'):continue
        attempt=EXP/item['accepted_attempt'];report=read(attempt/'job01/recovery_report.json');arc=attempt/'job01/recovered';inv=read(arc/'inventory.json');root=Path(report['run_root'])
        assert report['status']=='api_and_all_files_verified'
        for folder in sorted(p for p in root.iterdir() if p.is_dir()):rows.append(case(folder,inv,arc))
    assert len(rows)==120 and len({r['card_id'] for r in rows})==120
    columns=sorted({k for r in rows for k in r})
    with (HERE/'cases.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=columns,lineterminator="\n");w.writeheader();w.writerows(rows)
    save('cases.json',rows)
    by={(r['seed'],r['color'],r['arm']):r for r in rows};seeds=sorted({r['seed'] for r in rows});stats={};groups={};pairs={}
    for arm in ('R0','Ctrain','O1_raw'):
        for color in ('Red','Blue'):
            rs=[r for r in rows if (r['arm'],r['color'])==(arm,color)];loss=[r for r in rs if r['result']=='loss']
            groups[arm+'/'+color]=dict(n=len(rs),score=estimate([r['score'] for r in rs]),outcomes=dict(collections.Counter(r['result'] for r in rs)),losses_escort_dead=sum(not r['own_escort_alive'] for r in loss),losses_with_unique_hit_in_death_step=sum(r['unique_hit_in_escort_death_step'] for r in loss),losses_combat_survivors=dict(collections.Counter(r['own_combat_survivors'] for r in loss)),losses_with_prior_shot_at_first_hit_shooter=sum(r['own_shot_at_shooter_before_launch'] is True for r in loss),losses_with_zero_shot_at_first_hit_shooter_before_hit=sum(r['own_shot_at_shooter_before_hit'] is False for r in loss),loss_first_hit_launch_cover_distance=describe([r.get('at_hit_shot_nearest_to_escort_km') for r in loss]),loss_first_hit_launch_time=describe([r['first_hit_shot_time'] for r in loss]),all_cases_shots=describe([r['own_shots'] for r in rs]),all_cases_first_own_shot=describe([r['first_own_shot'] for r in rs]),all_cases_enemy_escort_shots=describe([r['own_shots_at_enemy_escort'] for r in rs]),cases_zero_enemy_escort_shots=sum(r['own_shots_at_enemy_escort']==0 for r in rs),all_cases_early_cover120=describe([r['nearest_escort_km_at_120'] for r in rs]))
    for candidate,control in (('Ctrain','R0'),('O1_raw','R0'),('O1_raw','Ctrain')):
        name=candidate+'-'+control
        for color in ('Red','Blue','paired_color_mean'):
            diffs=[statistics.mean(by[s,c,candidate]['score']-by[s,c,control]['score'] for c in ('Red','Blue')) if color=='paired_color_mean' else by[s,color,candidate]['score']-by[s,color,control]['score'] for s in seeds]
            stats[name+'/'+color]=estimate(diffs)
        for color in ('Red','Blue'):
            transitions=collections.Counter();regressions=[];improvements=[];cover_diffs=[];shot_diffs=[];first_shot_diffs=[];escort_shot_diffs=[]
            for s in seeds:
                a,b=by[s,color,candidate],by[s,color,control];transitions[b['result']+' -> '+a['result']]+=1
                if b['result']=='win' and a['result']=='loss':regressions.append(s)
                if b['result']=='loss' and a['result']=='win':improvements.append(s)
                if a['alive_at_120'] and b['alive_at_120']:cover_diffs.append(a['nearest_escort_km_at_120']-b['nearest_escort_km_at_120'])
                shot_diffs.append(a['own_shots']-b['own_shots'])
                if a['first_own_shot'] is not None and b['first_own_shot'] is not None:first_shot_diffs.append(a['first_own_shot']-b['first_own_shot'])
                escort_shot_diffs.append(a['own_shots_at_enemy_escort']-b['own_shots_at_enemy_escort'])
            pairs[name+'/'+color]=dict(transitions=dict(transitions),win_to_loss_seeds=regressions,loss_to_win_seeds=improvements,cover_distance_delta120_km=estimate(cover_diffs) if len(cover_diffs)>1 else describe(cover_diffs),total_own_shot_count_delta=estimate(shot_diffs),first_own_shot_time_delta_seconds=estimate(first_shot_diffs),enemy_escort_shot_count_delta=estimate(escort_shot_diffs))
    save('summary.json',dict(status='posthoc_descriptive_not_new_performance',groups=groups,paired_differences=stats,transitions=pairs,diagnostic_true_state_not_policy_input=True,extra_cpu_or_gpu_matches=0,measurement='distance at shot uses last saved state before shot, lag explicitly recorded; all fixed anchors compare only surviving/available matches',postselection_cannot_prove_causation=True))
    save('source_pins.json',PINS)
    print(json.dumps(dict(groups=groups,paired_differences=stats,transitions=pairs),ensure_ascii=False))

if __name__=='__main__':main()
