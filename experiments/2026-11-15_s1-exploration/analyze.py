"""事前固定の判定（experiments/2026-11-14_s1-design/design.md 3章）。seed単位に同seed・同相手・同色のS1−R0を平均する。
Holm補正（2腕）：tの大きい腕 t>=2.433（片側p<=.0125、自由度19）、もう一方 t>=2.093（p<=.025）。先の腕が不合格なら両方不合格。
加えて各腕：B26差>=0、A25差>=0、Red差とBlue差がどちらも-2SEより上。通過が2腕なら平均差の大きい方を選ぶ。"""
import json,math,statistics as st
from collections import defaultdict
from common import HERE,read,save
T1,T2=2.433,2.093
def run():
 plan=read(HERE/'plan.json');diff={'S1a':defaultdict(dict),'S1b':defaultdict(dict)};rows=[]
 for job in plan['jobs']:
  rep=read(HERE/'accepted'/(job['id']+'.json'));assert rep['status']=='all_raw_independently_verified' and len(rep['checks'])==12
  score={c['card']['card_id']:c['scores'][c['card']['color']] for c in rep['checks']}
  for i in range(0,12,3):
   r0,a,b=job['cards'][i:i+3];assert [r0['variant'],a['variant'],b['variant']]==['R0','S1a','S1b']
   key=(r0['opponent'],r0['color'])
   for arm,c in (('S1a',a),('S1b',b)):diff[arm][r0['seed_slot']][key]=score[c['card_id']]-score[r0['card_id']]
   rows.append(dict(seed_slot=r0['seed_slot'],seed=r0['seed'],opponent=key[0],color=key[1],R0=score[r0['card_id']],S1a=score[a['card_id']],S1b=score[b['card_id']]))
 allk=[(o,c) for o in('B26','A25') for c in('Red','Blue')]
 def summ(d,keys):
  x=[st.mean(v[k] for k in keys) for v in d.values()];m=st.mean(x);se=st.stdev(x)/math.sqrt(len(x));return dict(n_seeds=len(x),mean_diff=m,se=se,t=m/se if se else None)
 out=dict(arms={})
 for arm,d in diff.items():
  assert len(d)==20 and all(len(v)==4 for v in d.values())
  s=dict(combined=summ(d,allk),B26=summ(d,[k for k in allk if k[0]=='B26']),A25=summ(d,[k for k in allk if k[0]=='A25']),
   Red=summ(d,[k for k in allk if k[1]=='Red']),Blue=summ(d,[k for k in allk if k[1]=='Blue']),mean=st.mean(r[arm] for r in rows),wins=sum(r[arm]>.5 for r in rows))
  s['side_conditions']=bool(s['B26']['mean_diff']>=0 and s['A25']['mean_diff']>=0 and all(s[c]['mean_diff']>-2*s[c]['se'] for c in('Red','Blue')))
  out['arms'][arm]=s
 order=sorted(out['arms'],key=lambda a:-out['arms'][a]['combined']['t'])
 first,second=order;t=lambda a:out['arms'][a]['combined']['t']
 holm={first:t(first)>=T1};holm[second]=holm[first] and t(second)>=T2
 passed=[a for a in order if holm[a] and out['arms'][a]['side_conditions']]
 out.update(mean_R0=st.mean(r['R0'] for r in rows),wins_R0=sum(r['R0']>.5 for r in rows),matches=len(rows)*3,holm_order=order,holm_pass=holm,
  passed_arms=passed,selected=max(passed,key=lambda a:out['arms'][a]['combined']['mean_diff']) if passed else None,
  criterion='design.md section 3 (fixed 2026-11-14): Holm t>=2.433/2.093 on combined, B26>=0, A25>=0, Red/Blue > -2SE',rows=rows)
 out['pass_to_confirmation']=out['selected'] is not None
 save(HERE/'analysis.json',out);return out
if __name__=='__main__':
 o=run();print(json.dumps({k:v for k,v in o.items() if k!='rows'},indent=1))
