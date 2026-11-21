"""最初の突破役が中央線の手前（x≥-20km）に来た時刻で、支援機が突破役より前（相手側）にいるか、その前後差と生存の関係（判定後の診断）。"""
import sys,math,json
sys.path.insert(0,'diag')
from load import matches,rows
fate={o['card']:o for o in json.load(open('diag/striker_fate.json'))}
res=[]
for card,ch,p in matches('W1'):
    o=fate[card['card_id']]
    if not o['fates']:continue
    first=o['fates'][0]['name']
    for r in rows(p):
        s=r['input'];d=r['decision']
        if s['own']!=first or not d.get('strikers') or d['strikers'][0]!=first:continue
        me=next(f for f in s['friends'] if f['name']==first)
        if me['p'][0]>=-20000:
            sup=[f for f in s['friends'] if f['name']!=first]
            lead=max((f['p'][0]-me['p'][0] for f in sup),default=None)
            close_ahead=sum(1 for f in sup if f['p'][0]-me['p'][0]>0 and math.hypot(f['p'][0]-me['p'][0],f['p'][1]-me['p'][1])<30000)
            res.append(dict(t=s['t'],lead=lead,close_ahead=close_ahead,n_sup=len(sup),killed=o['fates'][0]['fate']=='killed',win=o['outcome']=='win',block=o['block']))
            break
json.dump(res,open('diag/screen.json','w'))
def show(name,xs):
    if xs:print(name,len(xs),'killed',round(sum(r['killed'] for r in xs)/len(xs),3),'win',round(sum(r['win'] for r in xs)/len(xs),3))
for lo,hi in ((-1e9,-20),(-20,-5),(-5,5),(5,20),(20,1e9)):
    show(f'most forward support minus striker x {lo}..{hi} km',[r for r in res if r['lead'] is not None and lo*1000<=r['lead']<hi*1000])
for k in (0,1,2,3):show(f'supports ahead within 30km = {k}',[r for r in res if r['close_ahead']==k])
import statistics as st;print('t median',st.median(r['t'] for r in res))
