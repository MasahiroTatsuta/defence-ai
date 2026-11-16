"""S1a/R0 全試合から試合単位の要約を抽出（stdlibのみ、読取り専用）。"""
import json,lzma,glob,os,sys,math
ROOT='/Users/masahiro/dev/defence-ai/experiments'
OUT=sys.argv[1]
sys.path.insert(0,ROOT+'/2026-11-14_s1-source/helpers')
def h(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def is_escort(p,v):
    sp=math.hypot(v[0],v[1]);return 105000<=p[0]<=155000 and abs(-p[2]-10000)<=500 and 180<=sp<=330
rows_out=[]
dirs=sorted(glob.glob(ROOT+'/2026-11-15_s1-confirmation/runs/*/job01/recovered/files/*/matches/*'))+sorted(glob.glob(ROOT+'/2026-11-15_s1-exploration/runs/*/job01/recovered/files/*/matches/*'))
for d in dirs:
    card=json.load(open(d+'/card.json'))
    vr=json.load(open(d+'/0/validation_results.json'));det=vr['details']['0'];own=vr['own']
    opp='Blue' if own=='Red' else 'Red'
    rec=dict(card=card['card_id'],phase=card['phase'],seed=card['seed'],opp=card['opponent'],color=card['color'],variant=card['variant'],
             S=det['scores'][own],steps=det['step_count'],end=det['endReason'],alive_own=det['numAlives'][own],alive_opp=det['numAlives'][opp],err=det['error'])
    with lzma.open(d+'/s1_legal.jsonl.xz','rt') as f:
        rows=[json.loads(l) for l in f]
    # team frames
    frames={}
    for r in rows:
        frames.setdefault(r['input']['t'],[]).append(r)
    ts=sorted(frames);rec['t_end']=ts[-1]
    rank=None;esc_seen=None;first_track=None
    ammo_prev={};shots=[]  # (t,name,dist_to_escort_track or None, alt, speed)
    reach={k:None for k in (100,60,40,20)}
    alive_hist=[];mind=None;series=[]
    last_esc=None
    for t in ts:
        fr=frames[t];inp=fr[0]['input']
        friends={f['name']:f for f in inp['friends']}
        if rank is None:
            rank=[f['name'] for f in sorted(inp['friends'],key=lambda f:(-f['p'][0],f['name']))]
        # union of enemy tracks over the 4 callers (same team picture normally)
        esc=[e for r in fr for e in r['input']['enemies'] if is_escort(e[0],e[1])]
        if esc:
            last_esc=(t,esc[0][0],esc[0][1])
            if first_track is None:first_track=t
        # distance of each fighter to the last known escort position (stale allowed up to 30 s -> use capsule-free approx)
        dists={}
        if last_esc is not None and t-last_esc[0]<=30:
            ep=(last_esc[1][0]+last_esc[2][0]*(t-last_esc[0]),last_esc[1][1]+last_esc[2][1]*(t-last_esc[0]))
            for n,f in friends.items():dists[n]=h(f['p'],ep)
            dm=min(dists.values())
            mind=dm if mind is None else min(mind,dm)
            for k in reach:
                if reach[k] is None and dm<=k*1000:reach[k]=t
        for n,f in friends.items():
            if n in ammo_prev and f['ammo']<ammo_prev[n]:
                shots.append((t,n,dists.get(n),-f['p'][2],math.hypot(f['v'][0],f['v'][1])))
            ammo_prev[n]=f['ammo']
        alive_hist.append((t,len(friends)))
        series.append((t,{n:(f['p'][0],f['p'][1],-f['p'][2],math.hypot(f['v'][0],f['v'][1]),f['ammo'],dists.get(n)) for n,f in friends.items()}))
    rec.update(rank=rank,first_track=first_track,reach=reach,min_dist=mind,n_shots=len(shots),
               shots=[(s[0],rank.index(s[1]),None if s[2] is None else round(s[2]),round(s[3]),round(s[4])) for s in shots],
               alive_end=alive_hist[-1][1])
    # rank-0 (striker) life
    r0=rank[0];death=None
    for t,s in series:
        if r0 not in s:death=t;break
    rec['rank0_death']=death
    # per-rank last state
    last=series[-1][1]
    rec['last']={rank.index(n):[round(x) if x is not None else None for x in v] for n,v in last.items()}
    # striker(current) distance at end & tau
    lastfr=frames[ts[-1]]
    st=[r for r in lastfr if r['decision'].get('mode') in('STRIKE','SEARCH','R0_EVADE','R0_UNKNOWN_MWS')]
    rec['end_striker_mode']=[r['decision']['mode'] for r in st]
    rec['end_tau']=[r['decision'].get('tau') for r in st]
    # altitude/speed profile of rank0 at t=60,120,180,240,300,360
    prof={}
    for t,s in series:
        if t in (60,120,180,240,300,360,420,480) and r0 in s:prof[int(t)]=[round(s[r0][0]),round(s[r0][2]),round(s[r0][3])]
    rec['rank0_prof']=prof
    # all-fighter mean altitude/speed at 120..300
    rows_out.append(rec)
json.dump(rows_out,open(OUT,'w'))
print(len(rows_out))
