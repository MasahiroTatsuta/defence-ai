"""既存G1探索160戦の自軍側の合法入力（g1_legal.jsonl.xz）をS1参照へ開ループで再生する（新対戦0）。
確認するもの：役の一致・同時介入数・非有限・判定と記憶の安定・計算時間・turn変更の頻度。
元の軌跡はS1に従っていないので、性能や到達の証拠にはしない。"""
import glob,json,lzma,math,statistics as st,sys,time,types
from collections import Counter,defaultdict
from common import HERE,ROOT,save,sha
pkg=types.ModuleType('s1_test');pkg.__path__=[str(HERE/'helpers')];sys.modules['s1_test']=pkg
from s1_test.s1_reference import Aircraft,StrikerSwitch,PARAMS,is_escort_track
from s1_test.s1_adapter import nearest_turn
EXP=ROOT/'experiments/2026-11-15_g1-exploration'
def wrap(a):return math.atan2(math.sin(a),math.cos(a))
def ac(d):return Aircraft(d['name'],tuple(d['p']),tuple(d['v']),int(d['ammo']))
dirs={};[dirs.setdefault(json.load(open(d+'/card.json'))['card_id'],d) for d in sorted(glob.glob(str(EXP/'runs/*/job01/recovered/files/*/matches/*')))]
assert len(dirs)==160,len(dirs)
pos_gate=lambda p:PARAMS['escort_x_min_m']<=p[0]<=PARAMS['escort_x_max_m'] and abs(-p[2]-PARAMS['escort_alt_m'])<=PARAMS['escort_alt_tol_m']
res={}
for k in (1,2):
    modes=Counter();disagree=0;over=0;frames=0;nonfinite=0;changed=0;striker_calls=0;times=[];gated_per_t=Counter();speed_pos=[];rejected_speed=0
    reobs=[];first_strike=[];files=[]
    for cid,d in sorted(dirs.items()):
        recs=[json.loads(l) for l in lzma.open(d+'/g1_legal.jsonl.xz','rt')]
        files.append(sha(d+'/g1_legal.jsonl.xz'))
        sw=defaultdict(lambda:StrikerSwitch(k));by_t=defaultdict(list);fs=None
        for r in recs:
            i=r['input'];a=r['agent'];s=sw[a]
            enemies=[(tuple(p),tuple(v)) for p,v in i['enemies']]
            if k==1:
                g=[(p,v) for p,v in enemies if pos_gate(p)]
                for p,v in g:speed_pos.append(math.hypot(v[0],v[1]))
                rejected_speed+=sum(not is_escort_track(p,v) for p,v in g)
            prev=s.memory
            t0=time.perf_counter();dec=s.step(float(i['t']),i['own'],[ac(f) for f in i['friends']],ac(i['escort']),enemies,i['own_mws']);times.append(time.perf_counter()-t0)
            if prev is not None and s.memory is not None and s.memory[0]>prev[0]:
                s2=StrikerSwitch(k);s2.memory=prev;q=s2.escort_at(s.memory[0]);obs=s.capsule.point(s.memory[1])[0]
                reobs.append((s.memory[0]-prev[0],math.hypot(q[0]-obs[0],q[1]-obs[1])))
            modes[dec['mode']]+=1;by_t[i['t']].append(dec)
            if dec['intervenes']:
                striker_calls+=1
                if not math.isfinite(dec['bearing']):nonfinite+=1
                rel=wrap(dec['bearing']-(r['body_yaw']-r['team_yaw']))
                if nearest_turn(r['turn_table'],rel,int(r['nn_action']['turn']))!=int(r['nn_action']['turn']):changed+=1
                if dec['mode']=='STRIKE' and fs is None:fs=i['t']
            if k==1:gated_per_t[(cid,i['t'])]=max(gated_per_t[(cid,i['t'])],dec.get('escort_tracks',0) if dec['intervenes'] else 0)
        if fs is not None:first_strike.append(fs)
        for t,ds in by_t.items():
            frames+=1
            if len({x['strikers'] for x in ds if x['strikers'] is not None})>1:disagree+=1
            if sum(x['intervenes'] for x in ds)>k:over+=1
    times.sort();reobs_err=sorted(e for dt,e in reobs if dt<=30);reobs_long=sorted(e for dt,e in reobs if dt>30)
    def q(v):
        v=sorted(v);return dict(n=len(v),median=round(st.median(v),1),p90=round(v[int(.9*len(v))],1),p99=round(v[int(.99*len(v))],1),max=round(v[-1],1)) if v else dict(n=0)
    res[f'K{k}']=dict(matches=len(dirs),calls=sum(modes.values()),modes=dict(modes),team_frames=frames,striker_set_disagreement_frames=disagree,
        over_k_intervention_frames=over,nonfinite_bearings=nonfinite,striker_calls=striker_calls,turn_changed_vs_NN=changed,
        turn_changed_frac=round(changed/striker_calls,4),first_STRIKE_s=q(first_strike),matches_with_STRIKE=len(first_strike),
        reobservation_prediction_error_m_gap_le30s=q(reobs_err),reobservation_prediction_error_m_gap_gt30s=q(reobs_long),
        local_step_seconds=dict(median=times[len(times)//2],p99=times[int(.99*len(times))],max=times[-1],note='Intel Mac local, informational only'))
    if k==1:
        speed_pos.sort();c=Counter(min(v,3) for v in gated_per_t.values())
        res['escort_gate']=dict(position_gate_track_obs=len(speed_pos),speed_rejected=rejected_speed,speed_quantiles=[round(speed_pos[int(len(speed_pos)*x)],1) for x in (0,.001,.01,.5,.99,.999)]+[round(speed_pos[-1],1)],
            striker_frames_by_gated_track_count=dict(sorted(c.items())))
out=dict(status='passed' if all(res[f'K{k}']['striker_set_disagreement_frames']==0 and res[f'K{k}']['over_k_intervention_frames']==0 and res[f'K{k}']['nonfinite_bearings']==0 for k in (1,2)) else 'failed',
    source='experiments/2026-11-15_g1-exploration g1_legal.jsonl.xz (own-side legal inputs, 160 matches)',open_loop=True,performance_evidence=False,
    reference_sha256=sha(HERE/'helpers/s1_reference.py'),input_files=len(files),**res)
save(HERE/'legal_replay.json',out);print(json.dumps(out,indent=1,ensure_ascii=False))
