"""G1探索160戦（2026-11-15_g1-exploration）の自軍側の合法観測記録 g1_legal.jsonl.xz だけを読み、
色別に「攻めの進み」と「守りの成否」を数える（新対戦0）。相手側の真値は使わない。
相手護衛の航跡は公開ルールの位置規則（|x-120km|<=8km、高度10000±300m）で識別する。"""
import json,lzma,math,glob,csv,statistics as st
from collections import defaultdict,Counter
from pathlib import Path
HERE=Path(__file__).parent;EXP=HERE.parent/'2026-11-15_g1-exploration'
score={}
for f in glob.glob(str(EXP/'accepted/*.json')):
    for ch in json.load(open(f))['checks']:score[ch['card']['card_id']]=(ch['scores'][ch['card']['color']],ch['end_reason'])
def rule(p):return abs(p[0]-120000)<=8000 and abs(p[2]+10000)<=300 and abs(p[1])<=110000
def hd(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
rows=[]
for d in sorted(glob.glob(str(EXP/'runs/*/job01/recovered/files/*/matches/*'))):
    card=json.load(open(d+'/card.json'));cid=card['card_id']
    if cid not in score or any(r['card_id']==cid for r in rows):continue
    fr=defaultdict(dict)
    for line in lzma.open(d+'/g1_legal.jsonl.xz','rt'):
        r=json.loads(line);fr[r['input']['t']][r['input']['own']]=r
    T=sorted(fr);o=dict(card_id=cid,seed_slot=card['seed_slot'],opponent=card['opponent'],color=card['color'],variant=card['variant'],
        score=score[cid][0],end=score[cid][1],result='W' if score[cid][0]>.5 else 'L' if score[cid][0]<.5 else 'D',t_end=T[-1])
    e0=next(iter(fr[T[0]].values()))['input']['escort'];o['escort_speed']=math.hypot(*e0['v'][:2])
    # 周回方向：軌道中心(x=-120km)まわりの角運動量の符号
    o['escort_dir']='ccw' if ((e0['p'][0]+120000)*e0['v'][1]-e0['p'][1]*0)>0 else 'cw'
    guard=None;first_esc=None;reach=None;threat40=None;threat_guard_d=None;minesc=math.inf;x_at={};modes=Counter();minthreat=math.inf
    for t in T:
        any_r=next(iter(fr[t].values()));inp=any_r['input'];esc=inp['escort']['p']
        F={f['name']:f for f in inp['friends']}
        for own,r in fr[t].items():
            modes[r['decision']['mode']]+=1;guard=r['decision'].get('guard',guard)
        en=[e for own,r in fr[t].items() for e in r['input']['enemies']]
        et=[e[0] for e in en if rule(e[0])];ft=[e[0] for e in en if not rule(e[0])]
        if et and first_esc is None:first_esc=t
        if et and F:
            dmin=min(hd(f['p'],p) for f in F.values() for p in et);minesc=min(minesc,dmin)
            if dmin<=40000 and reach is None:reach=t
        if ft:
            dth=min(hd(p,esc) for p in ft);minthreat=min(minthreat,dth)
            if dth<=40000 and threat40 is None:
                threat40=t;threat_guard_d=hd(F[guard]['p'],esc) if guard in F else None
        for k in (300,450,600):
            if t==k:x_at[k]=sorted((f['p'][0] for f in F.values()),reverse=True)
    last=next(iter(fr[T[-1]].values()))['input']
    o.update(first_escort_track_s=first_esc,own_reach40_s=reach,min_dist_escort_track_km=None if minesc==math.inf else minesc/1000,
        threat40_s=threat40,guard_dist_at_threat40_km=None if threat_guard_d is None else threat_guard_d/1000,min_threat_km=None if minthreat==math.inf else minthreat/1000,
        alive_end=len(last['friends']),lead_x_300_km=x_at.get(300,[None])[0] and x_at[300][0]/1000,second_x_300_km=(x_at[300][1]/1000 if len(x_at.get(300,[]))>1 else None),
        lead_x_450_km=x_at.get(450,[None])[0] and x_at[450][0]/1000,third_x_450_km=(x_at[450][2]/1000 if len(x_at.get(450,[]))>2 else None),
        intercept_calls=modes['INTERCEPT'],guard_calls=modes['GUARD'])
    rows.append(o)
assert len(rows)==160,len(rows)
with open(HERE/'g1_side_cases.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def med(v):
    v=[x for x in v if x is not None];return round(st.median(v),1) if v else None
out={}
for col in('Red','Blue'):
    for var in('R0','G1'):
        s=[r for r in rows if r['color']==col and r['variant']==var]
        for res in('W','L'):
            x=[r for r in s if r['result']==res]
            out[f'{col}_{var}_{res}']=dict(n=len(x),t_end=med([r['t_end'] for r in x]),own_reach40_n=sum(r['own_reach40_s'] is not None for r in x),own_reach40_s=med([r['own_reach40_s'] for r in x]),
                min_dist_escort_km=med([r['min_dist_escort_track_km'] for r in x]),threat40_n=sum(r['threat40_s'] is not None for r in x),threat40_s=med([r['threat40_s'] for r in x]),
                guard_dist_at_threat40_km=med([r['guard_dist_at_threat40_km'] for r in x]),alive_end=med([r['alive_end'] for r in x]),
                lead_x_300=med([r['lead_x_300_km'] for r in x]),lead_x_450=med([r['lead_x_450_km'] for r in x]),third_x_450=med([r['third_x_450_km'] for r in x]),
                intercept_calls=med([r['intercept_calls'] for r in x]))
        out[f'{col}_{var}_dir']={k:dict(n=len(v),wins=sum(r['result']=='W' for r in v),mean=round(st.mean(r['score'] for r in v),3)) for k in('cw','ccw') for v in [[r for r in s if r['escort_dir']==k]]}
json.dump(out,open(HERE/'g1_side_summary.json','w'),indent=1);print(json.dumps(out,indent=1))
