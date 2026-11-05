"""設計を合成行で検証する統計ゲート。native監査/実行許可の代替ではない。"""
import math,statistics
from student_math import student_upper

ARMS=('R0','Ctrain','Pmix');CANDIDATES=('Ctrain','Pmix');OPS=('B26','A25');COLORS=('Red','Blue')
def estimate(values):
 if len(values)<2 or any(not math.isfinite(v) for v in values):raise ValueError('finite independent seed differences required')
 mean=statistics.mean(values);se=statistics.stdev(values)/math.sqrt(len(values))
 return dict(n=len(values),mean=mean,se=se,p=student_upper(mean/se,len(values)-1) if se>0 else 1.)

def holm(pvalues,alpha=.025):
 ordered=sorted(pvalues,key=lambda k:(pvalues[k],k));accepted={k:False for k in ordered};path=[]
 for i,key in enumerate(ordered):
  p=pvalues[key];threshold=alpha/(len(ordered)-i)
  if not math.isfinite(p) or not 0<=p<=1:raise ValueError('invalid p')
  rejected=p<=threshold;path.append(dict(candidate=key,p=p,threshold=threshold,rejected=rejected))
  if not rejected:break
  accepted[key]=True
 return accepted,path

def evaluate_phase(rows,cards,phase,selected=None):
 if phase not in ('exploration','confirmation'):raise ValueError('statistics for fixed performance phases only')
 if phase=='confirmation' and selected not in CANDIDATES:raise ValueError('one prelocked candidate required')
 expected={c['card_id']:c for c in cards if c['phase']==phase};n=20 if phase=='exploration' else 45
 if len(expected)!=n*12:raise ValueError('planned full two-opponent phase required')
 seeds=sorted({c['seed'] for c in expected.values()})
 if len(seeds)!=n:raise ValueError('fixed number of seed units differs')
 required={(s,o,c,a) for s in seeds for o in OPS for c in COLORS for a in ARMS}
 if {(c['seed'],c['opponent'],c['color'],c['variant']) for c in expected.values()}!=required:raise ValueError('plan is not complete balanced factorial')
 scores={};seen=set()
 for r in rows:
  identity=r.get('card_id')
  if identity not in expected or identity in seen:raise ValueError('unplanned or duplicate row')
  c=expected[identity]
  for field in ('phase','seed','opponent','color','variant','block_id','position','mode'):
   if r.get(field)!=c[field]:raise ValueError('row differs from frozen card')
  if r.get('verified') is not True or r.get('error') is not None or r.get('score_contract')!='official_v120_raw_S_no_clipping':raise ValueError('unverified/error/raw contract differs')
  score=r.get('score');pin=r.get('raw_result_sha256','')
  if isinstance(score,bool) or not isinstance(score,(float,int)) or not math.isfinite(score):raise ValueError('nonfinite score')
  if len(pin)!=64 or any(x not in '0123456789abcdef' for x in pin):raise ValueError('raw SHA required')
  seen.add(identity);scores[c['seed'],c['opponent'],c['color'],c['variant']]=score
 if seen!=set(expected):raise ValueError('missing row; no score imputation')
 reports={}
 for candidate in (CANDIDATES if phase=='exploration' else (selected,)):
  contrasts={};safety={}
  for control in [a for a in ARMS if a!=candidate]:
   for op in OPS:
    key=candidate+'-'+control+'/'+op
    contrasts[key]=estimate([statistics.mean(scores[s,op,color,candidate]-scores[s,op,color,control] for color in COLORS) for s in seeds])
    for color in COLORS:
     x=estimate([scores[s,op,color,candidate]-scores[s,op,color,control] for s in seeds])
     safety[key+'/'+color]=dict(**x,negative_2SE=x['mean']<0 and x['mean']<=-2*x['se'])
  reports[candidate]=dict(contrasts=contrasts,color_safety=safety,route_p=max(x['p'] for x in contrasts.values()),all_positive_2SE=all(x['mean']>0 and x['se']>0 and x['mean']>=2*x['se'] for x in contrasts.values()),no_color_negative_2SE=not any(x['negative_2SE'] for x in safety.values()))
 if phase=='exploration':
  rejects,path=holm({k:r['route_p'] for k,r in reports.items()});winners=[k for k,r in reports.items() if rejects[k] and r['all_positive_2SE'] and r['no_color_negative_2SE']]
  if len(winners)>1:raise ValueError('opposite candidate contrasts cannot both pass')
  choice=winners[0] if winners else None
  return dict(phase=phase,rows=len(rows),seed_units=n,route_reports=reports,Holm_path=path,selected_for_independent_confirmation=choice,decision='confirm_one_locked_candidate' if choice else 'keep_R0',native_audit_required=True)
 r=reports[selected];passed=r['route_p']<=.025 and r['all_positive_2SE'] and r['no_color_negative_2SE']
 return dict(phase=phase,rows=len(rows),seed_units=n,selected_prelocked=selected,route_reports=reports,decision='candidate_pending_actual_ZIP7' if passed else 'keep_R0',native_audit_required=True)

def critical(df,alpha):
 lo,hi=0.,100.
 for _ in range(100):
  mid=(lo+hi)/2
  if student_upper(mid,df)>alpha:lo=mid
  else:hi=mid
 return (lo+hi)/2
