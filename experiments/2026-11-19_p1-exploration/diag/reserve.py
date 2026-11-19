"""突破役が残り弾2発以下で護衛以外へ撃った回数と、目標点40km到達前の弾切れ（交代）を数える。判定後の診断（弾温存案の見込み）。"""
import sys,math,json,statistics as st;sys.path.insert(0,'diag');sys.path.insert(0,'helpers')
from flip import IDX,rows
import s1_reference as s1
from collections import defaultdict
agg=defaultdict(lambda:defaultdict(int))
for key,(c,ch,p) in IDX.items():
    block,opp,color,seed,var,slot=key
    sc=ch['scores'][color];res='win' if sc>.5 else 'loss' if sc<.5 else 'draw'
    last={};reached=set();g=agg[(f"{block}/{opp}/{var}",res)];g['n']+=1;dry=False;low=0
    for r in rows(p):
        d=r['decision'];own=r['input']['own'];st_=d.get('strikers')
        me=next(f for f in r['input']['friends'] if f['name']==own)
        is_st=bool(st_) and own==st_[0]
        if own in last and last[own]['striker'] and me['ammo']<last[own]['ammo']:
            k=last[own]['target'];es=last[own]['enemies']
            esc=1<=k<=len(es) and s1.is_escort_track(*es[k-1])
            if last[own]['ammo']<=2 and not esc:low+=1
            if me['ammo']==0 and own not in reached:dry=True
        if is_st and d.get('target') and math.hypot(d['target'][0]-me['p'][0],d['target'][1]-me['p'][1])<40000:reached.add(own)
        last[own]=dict(ammo=me['ammo'],target=r['applied_action']['target'],enemies=r['input']['enemies'],striker=is_st)
    g['low_nonescort_shots']+=low;g['matches_with_low_nonescort']+=low>0;g['striker_dry_before_reach']+=dry
for k,g in sorted(agg.items()):print(k,dict(g))
