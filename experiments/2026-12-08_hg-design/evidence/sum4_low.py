"""trigger4 の出力で「高く速い航跡を見た」かつ「低い航跡が同じ時刻に k 以上」（両方がそろった時刻が by_t 以下）の候補を比べる。"""
import json,sys,collections,statistics as st
rows=[json.loads(l) for l in open(sys.argv[1])]
by=collections.defaultdict(list)
for r in rows:by[r['opp']].append(r)
med=lambda x:None if not x else round(st.median(x))
def first(s,f):
    for c in s:
        if f(c):return c[0]
    return None
print('first time with >=k low tracks at the same time: per opp fired%/median t')
for k in (1,2,3):
    print(k,'  '.join(f"{o}:{100*sum(1 for r in v if first(r['steps'],lambda c:c[3]>=k) is not None)/len(v):.0f}%/{med([x for x in (first(r['steps'],lambda c:c[3]>=k) for r in v) if x is not None])}" for o,v in sorted(by.items())))
def trig(s,lowk,cap=None,by_t=None):
    hf=None;low=None;cum=0
    for t,h,f,lo,mi,al in s:
        cum=max(cum,h)
        if f>0 and hf is None:hf=t
        if lo>=lowk and low is None:low=t
        if hf is not None and low is not None and (cap is None or cum<=cap):
            tt=max(hf,low)
            return tt if by_t is None or tt<=by_t else None
    return None
print('\nper opp fired% / median trigger t / losses fired >=150 s before the end %')
for lowk in (1,2):
  for cap in (None,2,3):
    for by_t in (None,300,360):
        s=[]
        for o in sorted(by):
            v=by[o];L=[r for r in v if r['score']<0.5]
            f=[(r,trig(r['steps'],lowk,cap,by_t)) for r in v];f=[(r,t) for r,t in f if t is not None]
            lead=sum(1 for r,t in f if r['score']<0.5 and r['t_end']-t>=150)
            s.append(f"{o}:{100*len(f)/len(v):.0f}%/{med([t for r,t in f])}/L{100*lead/max(1,len(L)):.0f}%")
        print(f'low>={lowk} cap{cap} by{by_t}'.ljust(22),'  '.join(s))
