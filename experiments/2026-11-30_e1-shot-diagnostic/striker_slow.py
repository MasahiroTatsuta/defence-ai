"""補助：突破役が護衛でない航跡へ、接近300m/s未満（離れていく航跡を含む）で撃った発射の状況（E1の陣営のみ、判定に使わない）。
撃った時刻・撃つ前の残弾・自機MWS・その陣営試合の得点・その後に突破役が相手護衛へ撃ったか。"""
import json
from collections import Counter
from pathlib import Path
import numpy as np
from shots_e1 import matches,shots
rows=[];teams=[]
for m in matches():
    for t in shots(m):
        if t['variant']!='E1':continue
        ss=t['shots'];slow=[s for s in ss if s['striker'] and 'range' in s and not s['escort'] and s['closing']<300]
        esc=[s for s in ss if s['striker'] and s.get('escort')]
        teams.append(dict(score=t['score'],slow=len(slow),striker_escort_shots=len(esc),win=(t['score'] or 0)>0.5))
        for s in slow:rows.append(dict(t=s['t'],ammo=s['ammo_before'],mws=s['mws'],opening=s['closing']<0,range=s['range'],score=t['score'],
                                      later_escort=any(e['t']>s['t'] for e in esc)))
n=len(teams);ws=[t for t in teams if t['win']];ls=[t for t in teams if not t['win']]
out=dict(e1_team_matches=n,slow_shots=len(rows),per_match=len(rows)/n,
         ammo_before=dict(sorted(Counter(r['ammo'] for r in rows).items())),
         t_quantiles=[float(x) for x in np.percentile([r['t'] for r in rows],[10,25,50,75,90])],
         under_mws=sum(r['mws'] for r in rows),opening=sum(r['opening'] for r in rows),
         range_km_quantiles=[round(float(x)/1e3,1) for x in np.percentile([r['range'] for r in rows],[10,50,90])],
         share_matches_with_slow=sum(t['slow']>0 for t in teams)/n,
         win_rate_with_slow=float(np.mean([t['win'] for t in teams if t['slow']>0])),win_rate_without=float(np.mean([t['win'] for t in teams if t['slow']==0])),
         slow_per_match_win=float(np.mean([t['slow'] for t in ws])),slow_per_match_loss=float(np.mean([t['slow'] for t in ls])),
         later_escort_shot=sum(r['later_escort'] for r in rows))
(Path(__file__).parent/'striker_slow.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n');print(json.dumps(out,ensure_ascii=False,indent=1))
