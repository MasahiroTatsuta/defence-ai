"""R0が相手護衛40km圏へ一度も入らずに負けた試合で、相手が自軍護衛40km圏へ入った時刻の自軍配置を見る。"""
import csv,json,lzma,math,statistics as st
from collections import defaultdict
from pathlib import Path
SRC=Path(__file__).resolve().parents[1]/'2026-11-13_mission-trace-diagnostic'
rows={r['card_id']:r for r in csv.DictReader(open('reach_cases.csv'))}
f=lambda v:None if v in ('','None') else float(v)
want={c:r for c,r in rows.items() if r['variant']=='R0' and r['result']=='Lose' and f(r['our_reach40_s']) is None}
fr=defaultdict(dict)
with lzma.open(SRC/'all_team_frames.jsonl.xz','rt') as fh:
    for line in fh:
        r=json.loads(line)
        if r['card_id'] in want:fr[(r['card_id'],r['t'])][r['module']]=r
h=lambda a,b:math.hypot(a[0]-b[0],a[1]-b[1])
out=[]
for c,r in want.items():
    t=int(f(r['their_reach40_s']));a=fr[(c,t)]['SubmissionAgent'];b=fr[(c,t)]['OpponentAgent']
    ee=b['escort_pos'];ee=(-ee[0],-ee[1]);oe=a['escort_pos']
    d_enemy=sorted(round(h(x['p'],ee)/1000) for x in a['fighters']);d_own=sorted(round(h(x['p'],oe)/1000) for x in a['fighters'])
    their=sorted(round(h((-x['p'][0],-x['p'][1]),oe)/1000) for x in b['fighters'])
    out.append(dict(card=c,t=t,our_alive=a['alive_fighters'],their_alive=b['alive_fighters'],our_to_enemy_escort_km=d_enemy,our_to_own_escort_km=d_own,their_to_our_escort_km=their,min_dist_ever_km=round(f(r['our_min_dist_to_enemy_escort_m'])/1000)))
for o in out:print(o)
print('median our nearest to enemy escort at their reach40:',st.median(o['our_to_enemy_escort_km'][0] for o in out if o['our_to_enemy_escort_km']))
print('median our nearest to own escort:',st.median(o['our_to_own_escort_km'][0] for o in out if o['our_to_own_escort_km']))
print('alive us/them:',st.mean(o['our_alive'] for o in out),st.mean(o['their_alive'] for o in out))
json.dump(out,open('only_them_losses.json','w'),indent=1)
