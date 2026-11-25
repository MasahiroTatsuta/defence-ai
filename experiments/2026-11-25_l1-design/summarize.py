"""offense.json.xz・threat_geometry.json.xz から設計書の数値を出す（summary.json と標準出力）。"""
import json,lzma,statistics as st
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
off=json.load(lzma.open(HERE/'offense.json.xz','rt'));geo=json.load(lzma.open(HERE/'threat_geometry.json.xz','rt'))
q=lambda a:[round(x,1) for x in st.quantiles(a,n=4)] if len(a)>=4 else None
B=lambda T:'<300' if T<300 else '300-600' if T<600 else '600-900' if T<900 else '>=900'
S={}
# 1. 試合の終わりの時刻
c=Counter((x['block'],x['res'],B(x['T'])) for x in off)
S['end_time']={f'{b}_{r}':[c[(b,r,k)] for k in ('<300','300-600','600-900','>=900')] for b in 'GH' for r in ('win','loss','draw')}
# 2. 勝ちの決め手（最後の120秒に相手護衛の航跡へ撃った弾の撃ち手）
W=[x for x in off if x['res']=='win'];k=Counter();kb=Counter();kg=Counter()
for x in W:
    late=[s for s in x['shots'] if s[0]>=x['T']-120 and s[3]]
    key=('striker' if any(s[2]=='striker' for s in late) else '')+('+support' if any(s[2]=='support' for s in late) else '')
    key=key or 'none';k[key]+=1
    if key=='+support':
        kb[(x['block'],B(x['T']))]+=1
        if any(s[5] for s in late if s[2]=='support'):kg['support_only_by_nearest_to_S40']+=1
S['win_decider']=dict(wins=len(W),**k,**kg,support_only_by_block_time={f'{a}_{b}':v for (a,b),v in kb.items()})
# 3. 相手護衛への発射距離（撃ち手の役割別）
sh=[s for x in off for s in x['shots']]
S['escort_shot_range_km']={r:dict(n=len(a),q=q(a)) for r in ('striker','support') for a in [[s[4]/1e3 for s in sh if s[2]==r and s[3] and s[4] is not None]]}
S['shots']={f'{a}_{"escort" if b else "other" if b is False else "none"}':v for (a,b),v in Counter((s[2],s[3]) for s in sh).items()}
# 4. 脅威の方位（自軍護衛からの距離帯ごと、最後の300秒）
S['threat_bearing']={}
for res in ('loss','win'):
    G=[x for x in geo if x['res']==res];row={}
    for lo,hi in ((100,150),(60,100),(30,60),(0,30)):
        b=[abs(th[4]) for x in G for th in x['threats'] if lo*1e3<=th[3]<hi*1e3]
        cc=Counter('front_le30' if a<=30 else 'oblique_30_60' if a<=60 else 'side_60_120' if a<=120 else 'rear' for a in b)
        row[f'{lo}-{hi}km']=dict(frames=len(b),**{kk:round(v/len(b),3) for kk,v in cc.items()})
    seen=sum(1 for x in G if x['threats'])
    row['games']=len(G);row['games_threat_seen_last300s']=seen
    row['games_threat_within_31km_of_escort']=sum(1 for x in G if any(th[3]<=31000 for th in x['threats']))
    for i,D in enumerate((20,40,60)):row[f'games_threat_within_50km_of_S{D}']=sum(1 for x in G if any(th[5][i]<=50000 for th in x['threats']))
    for tt in (300,600,900):
        a=[g[1]/1e3 for x in G for g in x['gdist'] if g[0]==tt and g[1] is not None];row[f'nearest_armed_support_to_S40_t{tt}_km']=dict(n=len(a),q=q(a))
    a=[min((g[1] for g in x['gdist'] if g[0]>=x['T']-120 and g[1] is not None),default=None) for x in G]
    row['last120s_no_armed_support']=sum(v is None for v in a)
    a=[v/1e3 for v in a if v is not None];row['last120s_min_nearest_armed_support_to_S40_km']=dict(n=len(a),q=q(a))
    S['threat_bearing'][res]=row
(HERE/'summary.json').write_text(json.dumps(S,indent=1,ensure_ascii=False)+'\n')
print(json.dumps(S,indent=1,ensure_ascii=False))
