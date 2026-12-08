"""高く速い航跡が自軍護衛へ向かっているか（最接近距離CPA・狙いの角度）。L2のGブロック、新しい対戦0。"""
import glob,json,lzma,math,sys
from pathlib import Path
ROOT=Path('/Users/masahiro/dev/defence-ai/experiments')
sys.path.insert(0,str(ROOT/'2026-12-05_e2-source/helpers'))
from s1_reference import is_escort_track
dirs=['2026-12-05_e2-exploration','2026-12-05_ev1-exploration','2026-12-06_rc-exploration']
files=sorted({f for d in dirs for f in glob.glob(str(ROOT/d/'runs/exploration_*_01/job01/recovered/files/*/matches/*_G_*_L2_normal'))})
CP=[5e3,10e3,20e3,30e3];AIM=[5,10,20]
out=open(sys.argv[1],'w')
for m in files:
    name=Path(m).name;opp=name.split('_')[5]
    try:
        vr=json.load(open(Path(m)/'0/validation_results.json'));det=vr['details']['0'];score=det['scores'][vr['own']]
    except Exception:continue
    first={};t_last=0.0;seen=set();mins=[]
    for line in lzma.open(Path(m)/'s1_legal.jsonl.xz','rt'):
        r=json.loads(line);i=r['input'];t=float(i['t']);t_last=max(t_last,t)
        if t in seen:continue
        seen.add(t)
        esc=i['escort'];en=i['enemies']
        if isinstance(esc,str):esc=eval(esc)
        if isinstance(en,str):en=eval(en)
        if esc is None:continue
        ep=esc['p'];ev=esc['v']
        for p,v in en:
            if not all(math.isfinite(x) for x in (*p,*v)) or is_escort_track(p,v):continue
            alt=-p[2];spd=math.sqrt(sum(x*x for x in v))
            if not(alt>=10500 and spd>=400):continue
            rx,ry=p[0]-ep[0],p[1]-ep[1];vx,vy=v[0]-ev[0],v[1]-ev[1]
            vv=vx*vx+vy*vy;tc=-(rx*vx+ry*vy)/vv if vv>0 else 0.0
            tc=max(0.0,tc);cpa=math.hypot(rx+vx*tc,ry+vy*tc)
            hv=math.hypot(v[0],v[1]);d=math.hypot(rx,ry)
            aim=math.degrees(math.acos(max(-1,min(1,(-rx*v[0]-ry*v[1])/max(1e-9,hv*d)))))
            keys=[f'cpa{int(c/1e3)}' for c in CP if cpa<=c and tc<=600]+[f'aim{a}' for a in AIM if aim<=a]
            for k in keys:
                if k not in first:first[k]=t
            mins.append((t,round(cpa),round(aim,1),round(d)))
    out.write(json.dumps(dict(m=name,opp=opp,score=score,t_end=t_last,first=first,early=[x for x in mins if x[0]<=360][:60]))+'\n');out.flush()
