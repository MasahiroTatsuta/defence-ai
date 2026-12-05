"""公開の掲載明細（experiments/2026-12-04_public-local-calibration/public_details.json、12/04 までの1,390件）から、
勝った側の命中率を得点の式（src/fight.py：勝者＝.6＋.3×命中/発射＋.1×時間の項）で戻し、自分が勝った試合の自分の命中率と、
相手が勝った試合の相手の命中率を提出ごとに平均する（診断のみ）。"""
import json,statistics as st,collections
from pathlib import Path
D=Path(__file__).resolve().parents[2]/'2026-12-04_public-local-calibration/public_details.json'
d=json.load(open(D))
def bonus(t):return .1*(1 if t<900 else max(0,2-t/900))
out=collections.defaultdict(lambda:dict(win=[],loss=[]))
for x in d:
    if x['error'] or x['result'] not in ('Win','Lose') or x['seconds'] is None or x['end'] not in ('ELIMINATION','PENALTY','TIMEUP'):continue
    b=bonus(x['seconds'])
    if x['result']=='Win':hr=(x['score']-.6-b)/.3;out[x['cand']]['win'].append(hr);out['ALL']['win'].append(hr)
    else:hr=((1-x['score'])-.6-b)/.3;out[x['cand']]['loss'].append(hr);out['ALL']['loss'].append(hr)
res={k:dict(our_wins=len(v['win']),our_hit_rate_in_our_wins=st.mean(v['win']) if v['win'] else None,their_wins=len(v['loss']),
            their_hit_rate_in_their_wins=st.mean(v['loss']) if v['loss'] else None) for k,v in out.items() if len(v['win'])+len(v['loss'])>=20}
json.dump(res,open(Path(__file__).with_suffix('.json'),'w'),indent=1,ensure_ascii=False)
for k in ('ALL','q1','l2','s1a','r0','e1','w1','w2'):print(k,res[k])
