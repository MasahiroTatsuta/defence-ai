"""事前固定の判定（design.md 2章、2026-11-15に初回POST前に固定）。seed単位に同seed・同相手・同色のS1a−R0を平均する（n=45、自由度44）。
経路A（S1aを両色で次工程へ）：合算 t>=2.016（片側p<=.025）かつ B26差>=0・A25差>=0・Red差>=0・Blue差>=0。
経路B（Aが不成立で、Blue差<0のときだけ評価）：Red差 t>=2.321（片側p<=.0125）かつ Red内のB26差>=0・A25差>=0 → 「赤のときだけS1a」版を次の候補にする（別途、同一行動の再生検査とnativeが必要）。
どちらも不成立ならS1打ち切り。探索の標本は判定に合算しない。"""
import json,math,statistics as st
from collections import defaultdict
from common import HERE,read,save
TA,TB,N=2.016,2.321,45
def summ(d,keys):
 x=[st.mean(v[k] for k in keys) for v in d.values()];m=st.mean(x);se=st.stdev(x)/math.sqrt(len(x));return dict(n_seeds=len(x),mean_diff=m,se=se,t=m/se if se else None)
def judge(diff,rows):
 allk=[(o,c) for o in('B26','A25') for c in('Red','Blue')]
 assert len(diff)==N and all(set(v)==set(allk) for v in diff.values())
 s=dict(combined=summ(diff,allk),B26=summ(diff,[k for k in allk if k[0]=='B26']),A25=summ(diff,[k for k in allk if k[0]=='A25']),
  Red=summ(diff,[k for k in allk if k[1]=='Red']),Blue=summ(diff,[k for k in allk if k[1]=='Blue']),
  Red_B26=summ(diff,[('B26','Red')]),Red_A25=summ(diff,[('A25','Red')]),Blue_B26=summ(diff,[('B26','Blue')]),Blue_A25=summ(diff,[('A25','Blue')]))
 t=lambda k:s[k]['t'] if s[k]['t'] is not None else float('-inf')
 primary=t('combined')>=TA;nonneg={k:bool(s[k]['mean_diff']>=0) for k in('B26','A25','Red','Blue')}
 route_a=bool(primary and all(nonneg.values()))
 route_b=bool(not route_a and s['Blue']['mean_diff']<0 and t('Red')>=TB and s['Red_B26']['mean_diff']>=0 and s['Red_A25']['mean_diff']>=0)
 verdict='A_S1a_both_colors_to_real_ZIP7' if route_a else 'B_red_only_variant_is_next_candidate' if route_b else 'stop_S1_keep_R0'
 return dict(summary=s,primary_t_pass=bool(primary),nonnegative=nonneg,route_A=route_a,route_B=route_b,verdict=verdict,
  mean_R0=st.mean(r['R0'] for r in rows),mean_S1a=st.mean(r['S1a'] for r in rows),wins_R0=sum(r['R0']>.5 for r in rows),wins_S1a=sum(r['S1a']>.5 for r in rows),
  matches=len(rows)*2,criterion='design.md section 2 (fixed 2026-11-15 before first POST): A combined t>=2.016 & B26/A25/Red/Blue>=0; B (only if A fails and Blue<0) Red t>=2.321 & Red-B26/Red-A25>=0',
  submission='R0 until real ZIP 7 and public side-by-side comparison',rows=rows)
def run():
 plan=read(HERE/'plan.json');diff=defaultdict(dict);rows=[]
 for job in plan['jobs']:
  rep=read(HERE/'accepted'/(job['id']+'.json'));assert rep['status']=='all_raw_independently_verified' and len(rep['checks'])==8
  score={c['card']['card_id']:c['scores'][c['card']['color']] for c in rep['checks']}
  for i in range(0,8,2):
   r0,a=job['cards'][i:i+2];assert [r0['variant'],a['variant']]==['R0','S1a'] and (r0['seed'],r0['opponent'],r0['color'])==(a['seed'],a['opponent'],a['color'])
   key=(r0['opponent'],r0['color']);diff[r0['seed_slot']][key]=score[a['card_id']]-score[r0['card_id']]
   rows.append(dict(seed_slot=r0['seed_slot'],seed=r0['seed'],opponent=key[0],color=key[1],R0=score[r0['card_id']],S1a=score[a['card_id']]))
 out=judge(diff,rows);save(HERE/'analysis.json',out);return out
if __name__=='__main__':
 o=run();print(json.dumps({k:v for k,v in o.items() if k!='rows'},indent=1))
