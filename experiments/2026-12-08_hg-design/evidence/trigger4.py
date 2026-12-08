"""各ステップの航跡の数（高い・高く速い・低い）を記録（L2のGブロック、新しい対戦0）。"""
import glob,json,lzma,math,sys
from pathlib import Path
ROOT=Path('/Users/masahiro/dev/defence-ai/experiments')
sys.path.insert(0,str(ROOT/'2026-12-05_e2-source/helpers'))
from s1_reference import is_escort_track
dirs=['2026-12-05_e2-exploration','2026-12-05_ev1-exploration','2026-12-06_rc-exploration']
files=sorted({f for d in dirs for f in glob.glob(str(ROOT/d/'runs/exploration_*_01/job01/recovered/files/*/matches/*_G_*_L2_normal'))})
out=open(sys.argv[1],'w')
for m in files:
    name=Path(m).name;opp=name.split('_')[5]
    try:
        vr=json.load(open(Path(m)/'0/validation_results.json'));det=vr['details']['0'];score=det['scores'][vr['own']]
    except Exception:continue
    steps={};t_last=0.0
    for line in lzma.open(Path(m)/'s1_legal.jsonl.xz','rt'):
        r=json.loads(line);i=r['input'];t=float(i['t']);t_last=max(t_last,t)
        en=i['enemies']
        if isinstance(en,str):en=eval(en)
        c=[0,0,0,0,0]  # high>=10500, highfast (>=10500 & >=400), low <6000, mid, all non-escort
        for p,v in en:
            if not all(math.isfinite(x) for x in (*p,*v)) or is_escort_track(p,v):continue
            alt=-p[2];spd=math.sqrt(sum(x*x for x in v));c[4]+=1
            if alt>=10500:
                c[0]+=1
                if spd>=400:c[1]+=1
            elif alt<6000:c[2]+=1
            else:c[3]+=1
        old=steps.get(t)
        steps[t]=c if old is None else [max(a,b) for a,b in zip(old,c)]
    out.write(json.dumps(dict(m=name,opp=opp,score=score,t_end=t_last,steps=sorted([t]+c for t,c in steps.items() if c[4]>0)))+'\n');out.flush()
