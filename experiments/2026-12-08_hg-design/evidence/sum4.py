import json,sys,collections,statistics as st
rows=[json.loads(l) for l in open(sys.argv[1])]
by=collections.defaultdict(list)
for r in rows:by[r['opp']].append(r)
def med(x):return None if not x else round(st.median(x))
# descriptive: max simultaneous high tracks before 300s / before end; low seen before first highfast
print('opp  maxhigh<=300s dist | low seen before first HF % | max HF simultaneous dist')
for o in sorted(by):
    v=by[o];mh=collections.Counter();lowb=0;nhf=0;mhf=collections.Counter()
    for r in v:
        s=r['steps'];mh[min(4,max([c[1] for c in s if c[0]<=300],default=0))]+=1
        hf=[c for c in s if c[2]>0]
        mhf[min(4,max([c[2] for c in s],default=0))]+=1
        if hf:
            nhf+=1;t0=hf[0][0]
            if any(c[3]>0 for c in s if c[0]<=t0):lowb+=1
    print(o,dict(sorted(mh.items())),f'{100*lowb/max(1,nhf):.0f}%',dict(sorted(mhf.items())))
def trig(s,kind,cap):
    cum_high=0;low_seen=False
    for t,h,hf,lo,mi,al in s:
        cum_high=max(cum_high,h);low_seen=low_seen or lo>0
        if hf>0:
            if kind=='T0':return t
            if kind=='cap' and cum_high<=cap:return t
            if kind=='cap_low' and cum_high<=cap and low_seen:return t
            if kind=='step' and h<=cap:return t
    return None
def veto_after(s,t0,cap):
    return any(c[1]>cap for c in s if c[0]>t0)
print()
for kind,cap in [('T0',9),('cap',1),('cap',2),('cap_low',1),('cap_low',2),('step',1),('step',2)]:
    out=[]
    for o in sorted(by):
        v=by[o];L=[r for r in v if r['score']<0.5];W=[r for r in v if r['score']>0.5]
        f=[(r,trig(r['steps'],kind,cap)) for r in v];f=[(r,t) for r,t in f if t is not None]
        lead=sum(1 for r,t in f if r['score']<0.5 and r['t_end']-t>=120)
        va=sum(1 for r,t in f if veto_after(r['steps'],t,cap))
        out.append(f"{o}:{100*len(f)/len(v):.0f}%/{med([t for r,t in f])}/L{100*lead/max(1,len(L)):.0f}%/later>{cap}:{va}")
    print(f'{kind}{cap}'.ljust(9),'  '.join(out))
