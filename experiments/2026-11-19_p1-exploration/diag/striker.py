import sys,math;sys.path.insert(0,'diag')
from flip import *
def track(o,v):
    out=[]
    for r in o[v]['rows']:
        d=r['decision'];own=r['input']['own']
        if d.get('strikers') and own==d['strikers'][0]:
            me=next(f for f in r['input']['friends'] if f['name']==own)
            dist=math.hypot(d['target'][0]-me['p'][0],d['target'][1]-me['p'][1]) if d.get('target') else None
            out.append((r['input']['t'],own.split('/')[1],d['mode'],None if dist is None else round(dist/1000),me['ammo'],me['p'][0]//1000))
    return out
for s in map(int,sys.argv[1:]):
    o=summary(('G','A25','Blue',s))
    for v in ('S1a','P1'):
        tr=track(o,v);print(s,v,'end',o[v]['end'])
        print('  ',[x for x in tr if x[0]%60==0 or x[2]=='R0_EVADE'][:40])
