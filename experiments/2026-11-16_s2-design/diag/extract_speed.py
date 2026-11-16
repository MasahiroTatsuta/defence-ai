import json,lzma,glob,sys,math
ROOT='/Users/masahiro/dev/defence-ai/experiments'
dirs=sorted(glob.glob(ROOT+'/2026-11-15_s1-confirmation/runs/*/job01/recovered/files/*/matches/*'))+sorted(glob.glob(ROOT+'/2026-11-15_s1-exploration/runs/*/job01/recovered/files/*/matches/*'))
pairs=[];alt_t={}
for d in dirs:
    card=json.load(open(d+'/card.json'))
    per={}
    with lzma.open(d+'/s1_legal.jsonl.xz','rt') as f:
        for l in f:
            r=json.loads(l);inp=r['input'];t=inp['t'];me=next(x for x in inp['friends'] if x['name']==inp['own'])
            alt=-me['p'][2];sp=math.hypot(me['v'][0],me['v'][1]);vz=-me['v'][2]
            per.setdefault(inp['own'],[]).append((t,alt,sp,vz,r['applied_action']['pitch'],int(bool(inp['own_mws']))))
            if t in (0,30,60,90,120,150,180):alt_t.setdefault(int(t),[]).append(round(alt))
    for n,s in per.items():
        hi=[x[2] for x in s if x[1]>=7000 and abs(x[3])<15 and x[0]>=60]
        lo=sorted(x[2] for x in s if x[1]<3000 and abs(x[3])<15 and x[0]>=180)
        if len(hi)>=3 and len(lo)>=20:
            pairs.append((max(hi),sorted(hi)[len(hi)//2],lo[int(.9*(len(lo)-1))],lo[len(lo)//2],lo[-1]))
json.dump(dict(pairs=pairs,alt_t=alt_t),open(sys.argv[1],'w'));print(len(pairs))
