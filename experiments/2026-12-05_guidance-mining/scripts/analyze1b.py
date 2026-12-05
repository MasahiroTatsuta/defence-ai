import json,sys,collections,math
recs=json.load(open(sys.argv[1]))
def mid(seq):
    out=[]
    for s in seq:
        if s['mode']=='SELF':break
        out.append(s)
    return out
# 1) 中間（最初のSELFより前）の観測の誘導状態
c=collections.Counter();cc=collections.Counter()
for r in recs:
    for s in mid(r['seq']):
        c[s['mode']]+=1;cc[(s["mode"],min(s.get("ncov",0),2))]+=1
print('mid-course obs by mode',dict(c))
for k in (0,1,2):
    tot=sum(v for (m,n),v in cc.items() if n==k);mem=cc[('MEMORY',k)]
    print(f'  coverage {k}{"+" if k==2 else ""}: obs {tot}, MEMORY {mem} ({mem/max(tot,1):.3f})')
# 2) 1発ごと（消えた弾）の命中と、中間で MEMORY になったか・SELFに届いたか
g=[r for r in recs if r['gone']]
def stats(sel,label):
    n=len(sel);h=sum(r['hit'] for r in sel)
    se=math.sqrt(max(h/n*(1-h/n),1e-9)/n) if n else 0
    print(f'  {label}: n {n}, hit {h} ({h/max(n,1):.3f} ±{se:.3f})')
print('gone missiles',len(g),'alive at end',len(recs)-len(g))
stats(g,'all')
mem=[r for r in g if any(s['mode']=='MEMORY' for s in mid(r['seq']))]
nomem=[r for r in g if not any(s['mode']=='MEMORY' for s in mid(r['seq']))]
stats(mem,'MEMORY before SELF');stats(nomem,'no MEMORY before SELF')
selfr=[r for r in g if any(s['mode']=='SELF' for s in r['seq'])]
stats(selfr,'reached SELF');stats([r for r in g if r not in selfr],'never SELF')
# 3) 発射時の距離（最初の観測の dist）で層に分けて
def b(r):
    d=r['seq'][0]['dist']
    if d is None:return '>200k'
    for lim in (10000,20000,30000,40000,60000,80000):
        if d<lim:return f'<{lim//1000}k'
    return '>=80k'
print('by first-seen distance to est target:')
for k in ('<10k','<20k','<30k','<40k','<60k','<80k','>=80k','>200k'):
    a=[r for r in g if b(r)==k];m1=[r for r in a if r in mem];m0=[r for r in a if r not in mem]
    if not a:continue
    h1=sum(r['hit'] for r in m1);h0=sum(r['hit'] for r in m0)
    print(f'  {k}: n {len(a)}  MEMORY {len(m1)} hit {h1/max(len(m1),1):.3f} | noMEM {len(m0)} hit {h0/max(len(m0),1):.3f}')
