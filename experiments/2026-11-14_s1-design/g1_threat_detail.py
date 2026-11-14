"""G1の80戦で、自軍護衛40km圏に観測された脅威が入った後の経過を色別に数える（自軍側の合法観測記録のみ、新対戦0）。"""
import json,lzma,math,glob,csv,statistics as st
from collections import defaultdict,Counter
from pathlib import Path
HERE=Path(__file__).parent;EXP=HERE.parent/'2026-11-15_g1-exploration'
base={r['card_id']:r for r in csv.DictReader(open(HERE/'g1_side_cases.csv'))}
def rule(p):return abs(p[0]-120000)<=8000 and abs(p[2]+10000)<=300 and abs(p[1])<=110000
def hd(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
rows=[];seen=set()
for d in sorted(glob.glob(str(EXP/'runs/*/job01/recovered/files/*/matches/*_G1_normal'))):
    cid=json.load(open(d+'/card.json'))['card_id']
    if cid in seen or cid not in base:continue
    seen.add(cid);b=base[cid]
    if not b['threat40_s']:continue
    t0=float(b['threat40_s']);fr=defaultdict(dict)
    for line in lzma.open(d+'/g1_legal.jsonl.xz','rt'):
        r=json.loads(line);fr[r['input']['t']][r['input']['own']]=r
    T=sorted(fr);guard=None;gm=Counter();mind=math.inf;galive_end=None;first_seen=None;first_seen_d=None;nth=[];gspeed=[];closing=[]
    for t in T:
        rs=fr[t];inp=next(iter(rs.values()))['input'];esc=inp['escort']['p'];F={f['name']:f for f in inp['friends']}
        for own,r in rs.items():
            guard=r['decision'].get('guard',guard)
        thr=[e for r in rs.values() for e in r['input']['enemies'] if not rule(e[0]) and hd(e[0],esc)<=100000]
        if thr and first_seen is None:first_seen=t;first_seen_d=min(hd(e[0],esc) for e in thr)/1000
        if t>=t0:
            if guard in rs:gm[rs[guard]['decision']['mode']]+=1
            near=[e for e in thr if hd(e[0],esc)<=60000];nth.append(len({tuple(round(x,-2) for x in e[0]) for e in near}))
            if guard in F and near:mind=min(mind,min(hd(F[guard]['p'],e[0]) for e in near))
    last=next(iter(fr[T[-1]].values()))['input'];galive_end=guard in {f['name'] for f in last['friends']}
    rows.append(dict(card_id=cid,color=b['color'],opponent=b['opponent'],result=b['result'],threat40_s=t0,t_end=T[-1],after_s=T[-1]-t0,
        first_threat_within100_s=first_seen,first_threat_dist_km=first_seen_d,guard_alive_end=galive_end,guard_ammo_end=next((f['ammo'] for f in last['friends'] if f['name']==guard),None),
        guard_modes_after=dict(gm),min_guard_threat_km=None if mind==math.inf else mind/1000,max_threats_within60=max(nth) if nth else 0))
json.dump(rows,open(HERE/'g1_threat_cases.json','w'),indent=1)
def med(v):
    v=[x for x in v if x is not None];return round(st.median(v),1) if v else None
for col in('Red','Blue'):
    for res in('W','L'):
        x=[r for r in rows if r['color']==col and r['result']==res]
        if not x:continue
        m=Counter()
        for r in x:m.update(r['guard_modes_after'])
        print(col,res,dict(n=len(x),after_s=med([r['after_s'] for r in x]),lead_100to40_s=med([r['threat40_s']-r['first_threat_within100_s'] for r in x]),first_dist_km=med([r['first_threat_dist_km'] for r in x]),
            guard_alive_end=sum(r['guard_alive_end'] for r in x),guard_ammo_end=med([r['guard_ammo_end'] for r in x]),min_guard_threat_km=med([r['min_guard_threat_km'] for r in x]),
            max_threats=Counter(r['max_threats_within60'] for r in x),modes=dict(m)))
