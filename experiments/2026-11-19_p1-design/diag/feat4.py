import lzma,json,sys,math,collections
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
def d2(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def inc(p,v,E):
    dx,dy=E[0]-p[0],E[1]-p[1];dd=math.hypot(dx,dy);return p[0]<0 and (v[0]*dx+v[1]*dy)/dd>150,dd
def one(args):
    card,root=args;m=Path(root)/'matches'/card['card_id']
    vr=json.load(open(m/'0/validation_results.json'))['details']['0'];own=card['color'];s=vr['scores'][own]
    res='W' if s>.5 else ('D' if s==.5 else 'L')
    rows=collections.defaultdict(list)
    for l in lzma.open(m/'s1_legal.jsonl.xz','rt'):
        r=json.loads(l)
        if r['kind']=='deploy':rows[r['fighter']].append(r)
    c=collections.Counter()
    for f,rs in rows.items():
        for a,b in zip(rs,rs[1:]):
            I=a['input'];E=I['escort']['p'] if I.get('escort') else None
            if E is None:continue
            me=next(x for x in I['friends'] if x['name']==f)
            incs=[(k,p) for k,(p,v) in enumerate(I['enemies']) if inc(p,v,E)[0]]
            if not incs:continue
            near=min(d2(me['p'],p) for _,p in incs)
            band='<30' if near<30000 else ('<50' if near<50000 else '>50')
            c['rows_'+band]+=1
            striker=f in (a['decision'].get('strikers') or [])
            tgt=a['applied_action']['target']-1
            on=any(k==tgt for k,_ in incs)
            c[f'target_inc_{band}']+=on
            c[f'nn_target_any_{band}']+= a['nn_action']['target']>0
            ba=next((x['ammo'] for x in b['input']['friends'] if x['name']==f),None)
            if ba is not None and ba<me['ammo']:
                c['shot_'+band]+=1;c['shot_at_inc_'+band]+=on
            c['striker_rows_'+band]+=striker
            c['mws_'+band]+=bool(I.get('own_mws'))
    return dict(card=card,res=res,c=dict(c))
if __name__=='__main__':
    ex=Path(sys.argv[1]);plan=json.load(open(ex/'plan.json'));tasks=[]
    for job in plan['jobs']:
        rep=json.load(open(ex/'accepted'/(job['id']+'.json')))
        for c in job['cards']:tasks.append((c,rep['output_root']))
    with ProcessPoolExecutor(4) as e:out=list(e.map(one,tasks,chunksize=4))
    json.dump(out,open(sys.argv[2],'w'));print(len(out))
