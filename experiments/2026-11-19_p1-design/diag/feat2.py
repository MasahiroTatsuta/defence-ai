import lzma,json,sys,math,collections
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
def d2(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def one(args):
    card,root=args;m=Path(root)/'matches'/card['card_id']
    vr=json.load(open(m/'0/validation_results.json'))['details']['0'];own=card['color'];s=vr['scores'][own]
    res='W' if s>.5 else ('D' if s==.5 else 'L')
    by=collections.defaultdict(dict)
    for l in lzma.open(m/'s1_legal.jsonl.xz','rt'):
        r=json.loads(l)
        if r['kind']=='deploy':by[r['input']['t']][r['fighter']]=r
    ts=sorted(by);prev_ammo={};shots=[];first={}
    deaths={};alive_prev=None;strikers_seen=collections.Counter()
    for t in ts:
        rs=by[t];r=next(iter(rs.values()));I=r['input'];fr={x['name']:x for x in I['friends']}
        names=set(fr)
        if alive_prev is not None:
            for n in alive_prev-names:deaths[n]=t
        alive_prev=names
        ee=[p for p,_ in I['enemies'] if p[0]>=90000]
        st=r['decision'].get('strikers') or []
        for n in st:strikers_seen[n]+=1
        for n,x in fr.items():
            de=min((d2(x['p'],p) for p in ee),default=None)
            for R in (80,60,40,20):
                if de is not None and de<R*1000 and (n,R) not in first:first[(n,R)]=t
            if n in prev_ammo and x['ammo']<prev_ammo[n]:
                shots.append(dict(t=t,f=n,striker=n in st,de=de,alt=-x['p'][2],spd=math.hypot(*x['v'][:2]),x=x['p'][0]))
            prev_ammo[n]=x['ammo']
    team_first={R:min([v for (n,RR),v in first.items() if RR==R],default=None) for R in (80,60,40,20)}
    return dict(card=card,res=res,score=s,T=vr['diagnostics']['spent_time'],end=vr['endReason'],alive=vr['numAlives'],
                hits=vr['diagnostics']['hit_counts'],launched=vr['diagnostics']['launched_missiles'],
                reach=team_first,deaths=deaths,shots=shots,strikers=dict(strikers_seen))
if __name__=='__main__':
    ex=Path(sys.argv[1]);plan=json.load(open(ex/'plan.json'));tasks=[]
    for job in plan['jobs']:
        rep=json.load(open(ex/'accepted'/(job['id']+'.json')))
        for c in job['cards']:tasks.append((c,rep['output_root']))
    with ProcessPoolExecutor(4) as e:out=list(e.map(one,tasks,chunksize=4))
    json.dump(out,open(sys.argv[2],'w'));print(len(out))
