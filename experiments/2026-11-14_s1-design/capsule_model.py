"""護衛対象機の周回軌道モデル（公開の配布設定：CapsuleCoursePatrolAgent、中心線 x=±120km・y=±100km、半径5km）。
stdlibのみ。観測した位置・速度から軌道上の位相と周回方向を推定し、tau秒後の位置を返す。S1参照実装の核。"""
import math
H=100000.;R=5000.;LEG=2*H;ARC=math.pi*R;LOOP=2*LEG+2*ARC;STEP=250.
def point(cx,u):
    """反時計回りの弧長u→(位置,接線)。"""
    u%=LOOP
    if u<LEG:return (cx+R,-H+u),(0.,1.)
    u-=LEG
    if u<ARC:
        a=u/R;return (cx+R*math.cos(a),H+R*math.sin(a)),(-math.sin(a),math.cos(a))
    u-=ARC
    if u<LEG:return (cx-R,H-u),(0.,-1.)
    u-=LEG;a=math.pi+u/R;return (cx+R*math.cos(a),-H+R*math.sin(a)),(-math.sin(a),math.cos(a))
_N=int(LOOP/STEP)
def locate(cx,p,v):
    """最も近く、進行方向が合う軌道点を探す。戻り値(弧長u, 向きs=+1反時計/-1時計, 軌道からの距離)。"""
    best=None;sp=math.hypot(v[0],v[1])
    for i in range(_N):
        u=i*STEP;q,tg=point(cx,u);d=math.hypot(p[0]-q[0],p[1]-q[1])
        al=(v[0]*tg[0]+v[1]*tg[1])/sp if sp>1e-9 else 0.
        s=1 if al>=0 else -1;cost=d+2000.*(1-abs(al))
        if best is None or cost<best[0]:best=(cost,u,s,d)
    return best[1],best[2],best[3]
def predict(cx,p,v,tau):
    u,s,d=locate(cx,p,v);sp=math.hypot(v[0],v[1]);q,_=point(cx,u+s*sp*tau);return q,d
if __name__=='__main__':
    import json,lzma,statistics as st
    from collections import defaultdict
    from pathlib import Path
    SRC=Path(__file__).resolve().parents[1]/'2026-11-13_mission-trace-diagnostic'
    tr=defaultdict(dict)
    with lzma.open(SRC/'all_team_frames.jsonl.xz','rt') as f:
        for line in f:
            r=json.loads(line)
            if r['escort_alive']:tr[(r['card_id'],r['module'])][r['t']]=r['escort_pos']
    err=defaultdict(list);naive=defaultdict(list);off=[]
    for k,d in tr.items():
        T=sorted(d)
        for t in T[1::20]:
            if t-3 not in d:continue
            p=d[t];v=((p[0]-d[t-3][0])/3,(p[1]-d[t-3][1])/3)
            for tau in(60,180,300,450):
                if t+tau in d:
                    q,dist=predict(-120000.,p,v,tau);a=d[t+tau];err[tau].append(math.hypot(q[0]-a[0],q[1]-a[1]))
                    naive[tau].append(math.hypot(p[0]+v[0]*tau-a[0],p[1]+v[1]*tau-a[1]))
            off.append(locate(-120000.,p,v)[2])
    def q(v):v=sorted(v);return dict(n=len(v),median=round(v[len(v)//2]),p90=round(v[int(len(v)*.9)]),p99=round(v[int(len(v)*.99)]))
    out={'capsule_prediction_error_m':{tau:q(v) for tau,v in err.items()},'straight_line_prediction_error_m':{tau:q(v) for tau,v in naive.items()},'offtrack_distance_m':q(off)}
    json.dump(out,open(Path(__file__).parent/'capsule_prediction.json','w'),indent=1);print(json.dumps(out,indent=1))
