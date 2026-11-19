"""突破役の発射（弾数の減少）を、直前の行のtargetが相手護衛の航跡（S1と同じ合法識別）か戦闘機かで分け、勝敗と並べる。判定後の診断。"""
import sys,math,json,statistics as st;sys.path.insert(0,'diag');sys.path.insert(0,'helpers')
from flip import IDX,rows
import s1_reference as s1
from collections import defaultdict
agg=defaultdict(lambda:defaultdict(list))
for key,(c,ch,p) in IDX.items():
    block,opp,color,seed,var,slot=key
    sc=ch['scores'][color];res='win' if sc>.5 else 'loss' if sc<.5 else 'draw'
    last={};n_esc=n_fit=0;evade=0;first_striker=None;striker_rows=0;reach=None
    for r in rows(p):
        d=r['decision'];own=r['input']['own'];st_=d.get('strikers')
        me=next(f for f in r['input']['friends'] if f['name']==own)
        if own in last and st_ and own==st_[0]:
            prev_r=last[own]
            if me['ammo']<prev_r['ammo']:
                k=prev_r['target']
                es=prev_r['enemies']
                if 1<=k<=len(es) and s1.is_escort_track(*es[k-1]):n_esc+=1
                else:n_fit+=1
        if st_ and own==st_[0]:
            striker_rows+=1;evade+=d['mode']=='R0_EVADE'
            if d.get('target') and reach is None and math.hypot(d['target'][0]-me['p'][0],d['target'][1]-me['p'][1])<40000:reach=r['input']['t']
        last[own]=dict(ammo=me['ammo'],target=r['applied_action']['target'],enemies=r['input']['enemies'])
    g=agg[(f"{block}/{opp}/{var}",res)]
    g['esc'].append(n_esc);g['fit'].append(n_fit);g['evade_frac'].append(evade/max(1,striker_rows));g['reach'].append(reach)
for k,g in sorted(agg.items()):
    n=len(g['esc']);rr=[x for x in g['reach'] if x is not None]
    print(k,n,'護衛へ発射/戦',round(st.mean(g['esc']),2),'戦闘機へ/戦',round(st.mean(g['fit']),2),'回避行の割合',round(st.mean(g['evade_frac']),3),'40km到達',len(rr),'到達時刻中央値',st.median(rr) if rr else None)
