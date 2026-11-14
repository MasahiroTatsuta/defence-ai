"""事前固定の判定。seedを単位に、同seed・同相手・同色のG1−R0を平均する。得点はHost検査済みreportから読む。"""
import json,math,statistics as st
from collections import defaultdict
from common import HERE,read,save
def run():
 plan=read(HERE/'plan.json');diff=defaultdict(dict);rows=[];errors=0
 for job in plan['jobs']:
  rep=read(HERE/'accepted'/(job['id']+'.json'));assert rep['status']=='all_raw_independently_verified' and len(rep['checks'])==8
  score={c['card']['card_id']:c['scores'][c['card']['color']] for c in rep['checks']}
  for a,b in zip(job['cards'][::2],job['cards'][1::2]):
   d=score[b['card_id']]-score[a['card_id']];diff[a['seed_slot']][(a['opponent'],a['color'])]=d
   rows.append(dict(seed_slot=a['seed_slot'],seed=a['seed'],opponent=a['opponent'],color=a['color'],R0=score[a['card_id']],G1=score[b['card_id']],diff=d))
 assert len(diff)==20 and all(len(v)==4 for v in diff.values())
 def summ(keys):
  x=[st.mean(v[k] for k in keys) for v in diff.values()];m=st.mean(x);se=st.stdev(x)/math.sqrt(len(x))
  return dict(n_seeds=len(x),mean_diff=m,se=se,t=m/se if se else None)
 allk=[(o,c) for o in('B26','A25') for c in('Red','Blue')]
 out=dict(combined=summ(allk),B26=summ([k for k in allk if k[0]=='B26']),A25=summ([k for k in allk if k[0]=='A25']),
  Red=summ([k for k in allk if k[1]=='Red']),Blue=summ([k for k in allk if k[1]=='Blue']),
  mean_R0=st.mean(r['R0'] for r in rows),mean_G1=st.mean(r['G1'] for r in rows),
  wins_R0=sum(r['R0']>.5 for r in rows),wins_G1=sum(r['G1']>.5 for r in rows),matches=2*len(rows),errors=errors,rows=rows)
 c=out['combined'];out['criterion']='combined mean_diff >= 2*se AND B26 mean_diff >= 0 AND A25 mean_diff >= 0 (fixed 2026-11-14 plan.md)'
 out['pass_to_confirmation']=bool(c['mean_diff']>=2*c['se'] and out['B26']['mean_diff']>=0 and out['A25']['mean_diff']>=0)
 save(HERE/'analysis.json',out);return out
if __name__=='__main__':
 o=run();print(json.dumps({k:v for k,v in o.items() if k!='rows'},indent=1))
