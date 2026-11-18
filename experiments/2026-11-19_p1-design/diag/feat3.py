import lzma,json,sys,math,collections
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
def d2(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def one(args):
    card,root=args;m=Path(root)/'matches'/card['card_id']
    vr=json.load(open(m/'0/validation_results.json'))['details']['0'];own=card['color'];s=vr['scores'][own]
    res='W' if s>.5 else ('D' if s==.5 else 'L')
    by={}
    for l in lzma.open(m/'s1_legal.jsonl.xz','rt'):
        r=json.loads(l)
        if r['kind']=='deploy':by.setdefault(r['input']['t'],r)
    ts=sorted(by);out=dict(card=card,res=res,T=vr['diagnostics']['spent_time'])
    # incoming: enemy track in our half (x<0) moving toward own escort (closing speed>150 m/s)
    first=None;minE=None;seen=[];esc_last=None
    for t in ts:
        I=by[t]['input'];E=I['escort']['p'] if I.get('escort') else None
        if E is None:continue
        esc_last=(t,E)
        for p,v in I['enemies']:
            if p[0]<0:
                dx,dy=E[0]-p[0],E[1]-p[1];dd=math.hypot(dx,dy);close=(v[0]*dx+v[1]*dy)/dd
                nf=min(d2(x['p'],p) for x in I['friends'])
                seen.append((t,round(p[0]/1000),round(dd/1000),round(close),round(nf/1000),-round(p[2])))
                if close>150 and first is None:first=t
    out['incoming_first']=first;out['n_ourhalf']=len(seen);out['seen']=seen[:3]+seen[-3:]
    out['first_ourhalf']=seen[0][0] if seen else None
    out['minfriend']=min((x[4] for x in seen),default=None)
    out['esc_last']=esc_last
    return out
if __name__=='__main__':
    ex=Path(sys.argv[1]);plan=json.load(open(ex/'plan.json'));tasks=[]
    for job in plan['jobs']:
        rep=json.load(open(ex/'accepted'/(job['id']+'.json')))
        for c in job['cards']:tasks.append((c,rep['output_root']))
    with ProcessPoolExecutor(4) as e:out=list(e.map(one,tasks,chunksize=4))
    json.dump(out,open(sys.argv[2],'w'));print(len(out))
