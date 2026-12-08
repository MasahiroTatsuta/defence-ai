"""HG引き金の候補を、L2のGブロック記録で比べる（新しい対戦0）。1試合1行のJSONを出す。"""
import glob,json,lzma,math,sys
from pathlib import Path
ROOT=Path('/Users/masahiro/dev/defence-ai/experiments')
sys.path.insert(0,str(ROOT/'2026-12-05_e2-source/helpers'))
from s1_reference import is_escort_track
dirs=['2026-12-05_e2-exploration','2026-12-05_ev1-exploration','2026-12-06_rc-exploration']
files=[]
for d in dirs:
    files+=glob.glob(str(ROOT/d/'runs/exploration_*_01/job01/recovered/files/*/matches/*_G_*_L2_normal'))
files=sorted(set(files))
RS=[250e3,200e3,150e3,120e3,100e3,80e3]
XS=[50e3,0.0,-30e3,-60e3]
out=open(sys.argv[1],'w')
for m in files:
    name=Path(m).name;opp=name.split('_')[5];color=name.split('_')[6]
    try:
        vr=json.load(open(Path(m)/'0/validation_results.json'));det=vr['details']['0'];own=vr['own']
        score=det['scores'][own];end=det['endReason'];alive=det['numAlives']
    except Exception as e:
        continue
    first={};seen_t=set();t_last=0.0;esc_last=None;guard_alt=None
    for line in lzma.open(Path(m)/'s1_legal.jsonl.xz','rt'):
        r=json.loads(line);i=r['input'];t=float(i['t']);t_last=max(t_last,t)
        if t in seen_t:continue
        seen_t.add(t)
        esc=i['escort']
        if isinstance(esc,str):esc=eval(esc)
        en=i['enemies']
        if isinstance(en,str):en=eval(en)
        if esc is None:continue
        ep=esc['p'];ev=esc['v']
        for p,v in en:
            if not all(math.isfinite(x) for x in (*p,*v)) or is_escort_track(p,v):continue
            alt=-p[2];spd=math.sqrt(sum(x*x for x in v))
            if not(alt>=10500 and spd>=400):continue
            rel=[p[k]-ep[k] for k in range(3)];dist=math.sqrt(sum(x*x for x in rel))
            rv=[v[k]-ev[k] for k in range(3)];closing=-sum(rel[k]*rv[k] for k in range(3))/max(dist,1.0)
            keys=['T0']+[f'R{int(R/1e3)}' for R in RS if dist<=R]+[f'X{int(X/1e3)}' for X in XS if p[0]<=X]
            if closing>=200:keys+=[f'C{int(R/1e3)}' for R in RS if dist<=R]
            for k in keys:
                if k not in first:first[k]=(t,round(dist),round(p[0]),round(closing))
    out.write(json.dumps(dict(m=name,opp=opp,color=color,score=score,end=end,alive=alive,t_end=t_last,first=first))+'\n');out.flush()
