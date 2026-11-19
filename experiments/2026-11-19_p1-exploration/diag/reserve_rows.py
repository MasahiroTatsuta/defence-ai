"""弾温存案の差し替え見込み：突破役が残り弾2発以下（または1発以下）で、NNのtargetが護衛と識別できない航跡を指している行の数（1試合あたり）。"""
import sys,math,statistics as st;sys.path.insert(0,'diag');sys.path.insert(0,'helpers')
from flip import IDX,rows
import s1_reference as s1
from collections import defaultdict
agg=defaultdict(lambda:defaultdict(list))
for key,(c,ch,p) in IDX.items():
    block,opp,color,seed,var,slot=key
    for R in (1,2):
        n=0;mws=0
        for r in rows(p):
            d=r['decision'];own=r['input']['own'];st_=d.get('strikers')
            if not st_ or own not in st_:continue
            me=next(f for f in r['input']['friends'] if f['name']==own);k=r['nn_action']['target'];es=r['input']['enemies']
            if me['ammo']<=R and 1<=k<=min(len(es),5) and not s1.is_escort_track(*es[k-1]):n+=1;mws+=bool(r['input']['own_mws'])
        agg[(f"{block}/{opp}/{var}",R)]['rows'].append(n);agg[(f"{block}/{opp}/{var}",R)]['mws'].append(mws)
for k,g in sorted(agg.items()):print(k,'行/戦',round(st.mean(g['rows']),1),'中央値',st.median(g['rows']),'0行の試合',sum(x==0 for x in g['rows']),'/',len(g['rows']),'うちMWS中',round(st.mean(g['mws']),1))
