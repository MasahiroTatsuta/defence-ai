"""最初の突破役の、中央線へ近づく時刻（x=-40km〜0）での横位置と、相手機の航跡との横方向の離れ、生存・到達・勝敗の関係（判定後の診断）。"""
import sys,math,json,statistics as st
from collections import defaultdict
sys.path.insert(0,'diag')
from load import matches,rows
fate={o['card']:o for o in json.load(open('diag/striker_fate.json'))}
res=[]
for card,ch,p in matches('W1'):
    o=fate[card['card_id']]
    if not o['fates']:continue
    first=o['fates'][0]['name'];snap=None
    for r in rows(p):
        s=r['input'];d=r['decision']
        if s['own']!=first or not d.get('strikers') or d['strikers'][0]!=first:continue
        me=next(f for f in s['friends'] if f['name']==first)
        if me['p'][0]>-40000:
            en=[e for e in s['enemies'] if not (105000<=e[0][0]<=155000 and abs(-e[0][2]-10000)<=500)]
            ahead=[e for e in en if e[0][0]>me['p'][0]-10000]
            lat=min((abs(e[0][1]-me['p'][1]) for e in ahead),default=None)
            dist=min((math.hypot(e[0][0]-me['p'][0],e[0][1]-me['p'][1]) for e in ahead),default=None)
            snap=dict(t=s['t'],y=me['p'][1],x=me['p'][0],lat=lat,dist=dist,n_ahead=len(ahead),alt=-me['p'][2],speed=math.hypot(*me['v'][:2]))
            break
    if snap:res.append(dict(snap,block=o['block'],outcome=o['outcome'],killed=o['fates'][0]['fate']=='killed',reached=o['fates'][0]['fate']=='reached'))
json.dump(res,open('diag/lateral.json','w'))
def show(name,sel):
    xs=[r for r in res if sel(r)]
    if not xs:return
    print(name,len(xs),'killed',round(sum(r['killed'] for r in xs)/len(xs),2),'reached',round(sum(r['reached'] for r in xs)/len(xs),2),'win',round(sum(r['outcome']=='win' for r in xs)/len(xs),2))
for lo,hi in ((0,10),(10,20),(20,40),(40,80),(80,1e9)):
    show(f'lateral sep to nearest enemy ahead {lo}-{hi}km',lambda r:r['lat'] is not None and lo*1000<=r['lat']<hi*1000)
show('no enemy track ahead',lambda r:r['lat'] is None)
for lo,hi in ((0,30),(30,60),(60,100),(100,1e9)):
    show(f'|y| {lo}-{hi}km',lambda r:lo*1000<=abs(r['y'])<hi*1000)
print('t median',st.median(r['t'] for r in res),'alt median',st.median(r['alt'] for r in res),'speed median',st.median(r['speed'] for r in res))
