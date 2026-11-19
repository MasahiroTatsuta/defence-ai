"""突破役の交代直後、新しい突破役の目標点（相手護衛の予測位置）までの距離と、弾のある他の生存機の最短距離を比べる。"""
import sys,math,json,statistics as st;sys.path.insert(0,'diag')
from flip import IDX,rows
from collections import defaultdict
out=defaultdict(list)
for key,(c,ch,p) in IDX.items():
    block,opp,color,seed,var,slot=key
    sc=ch['scores'][color];res='win' if sc>.5 else 'loss' if sc<.5 else 'draw'
    prev=None;done=False
    for r in rows(p):
        st_=r['decision'].get('strikers')
        if st_ is None:continue
        st_=tuple(st_)
        if prev is not None and st_!=prev and st_ and not done:
            pending=(r['input']['t'],st_[0])
            done='wait'
        if done=='wait' and r['input']['own']==pending[1] and r['decision'].get('target') and r['decision']['mode']=='STRIKE':
            tg=r['decision']['target'];fr=[f for f in r['input']['friends'] if f['ammo']>0]
            d={f['name']:math.hypot(f['p'][0]-tg[0],f['p'][1]-tg[1]) for f in fr}
            out[(f"{block}/{opp}",res)].append((d[pending[1]]-min(d.values()),d[pending[1]],len(fr),r['input']['t']))
            done=True
        prev=st_
for k,v in sorted(out.items()):
    gap=[x[0] for x in v];print(k,len(v),'新突破役が最短でない',sum(g>1000 for g in gap),'差の中央値km',round(st.median(gap)/1000,1),'差>20km',sum(g>20000 for g in gap),'新突破役の距離中央値km',round(st.median(x[1] for x in v)/1000))
