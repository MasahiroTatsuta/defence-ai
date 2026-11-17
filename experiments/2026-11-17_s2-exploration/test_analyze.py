"""analyze.py の記録変換が judge.py の形式どおりで、欠損・不一致・重複を判定に通さないことを確かめる（合成の得点、Kaggle不要）。"""
import copy,random
import analyze,judge
from common import HERE,read

def fake_reports(plan,effect):
 rng=random.Random(7);reps={}
 for job in plan['jobs']:
  checks=[]
  for c in job['cards']:
   base=.5 if c['block']=='H' else .8
   x=min(1.,max(0.,base+effect.get(c['variant'],0)+rng.gauss(0,.15)))
   other='Blue' if c['color']=='Red' else 'Red'
   checks.append(dict(status='passed',card=c,scores={c['color']:x,other:1-x},end_reason='ELIMINATION'))
  reps[job['id']]=dict(status='all_raw_independently_verified',verified_matches=len(job['cards']),checks=checks,probes=[dict(status='passed',S2_rules={}) for _ in job['cards']])
 return reps

def raises(f):
 try:f()
 except (AssertionError,ValueError,KeyError):return True
 return False

def main():
 plan=read(HERE/'plan.json');assert plan['arms']==['S2a','S2b','S2c','S2d'] and plan['matches']==720
 reps=fake_reports(plan,{'S2b':.12})
 rec=analyze.records_from(plan,reps);assert len(rec)==720
 assert sum(r['block']=='G' for r in rec)==400 and sum(r['block']=='H' for r in rec)==320
 r=judge.judge_exploration(rec,arms=tuple(plan['arms']));assert r['verdict']=='A:S2b',r['verdict']
 null=judge.judge_exploration(analyze.records_from(plan,fake_reports(plan,{})),arms=tuple(plan['arms']));assert null['verdict']=='stop_S2',null['verdict']
 # 欠損・不一致・重複・失敗は判定へ通さない
 m=copy.deepcopy(reps);m['exploration_5']['checks'].pop();m['exploration_5']['probes'].pop();assert raises(lambda:analyze.records_from(plan,m))
 m=copy.deepcopy(reps);m['exploration_5']['checks'][3]['card']=dict(m['exploration_5']['checks'][3]['card'],seed=1);assert raises(lambda:analyze.records_from(plan,m))
 m=copy.deepcopy(reps);m['exploration_2']['checks'][0]['status']='failed';assert raises(lambda:analyze.records_from(plan,m))
 m=copy.deepcopy(reps);m['exploration_2']['probes'][0]['S2_rules']=None;assert raises(lambda:analyze.records_from(plan,m))
 m=copy.deepcopy(reps);m['exploration_9']['status']='failed_all_raw_recovered';assert raises(lambda:analyze.records_from(plan,m))
 m=copy.deepcopy(reps);del m['exploration_19'];assert raises(lambda:analyze.records_from(plan,m))
 # judge側：Hの1戦欠損・G1戦欠損で判定しない
 assert raises(lambda:judge.judge_exploration([x for i,x in enumerate(rec) if i!=700],arms=tuple(plan['arms'])))
 assert raises(lambda:judge.judge_exploration([x for i,x in enumerate(rec) if i!=3],arms=tuple(plan['arms'])))
 print('analyze test passed: 720 records in judge format; synthetic S2b effect -> A:S2b, null -> stop_S2; 8 mutations rejected')
if __name__=='__main__':main()
