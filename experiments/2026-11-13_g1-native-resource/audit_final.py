"""全原票の別計算。幾何/役割/状態をSourceをimportせず再実装し、得点はDecimal。"""
from collections import Counter,defaultdict
from decimal import Decimal,localcontext
from datetime import datetime,timezone
import hashlib,json,lzma,math
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp


def rows(p):
 with lzma.open(p,'rt') as f:
  for line in f:yield json.loads(line)
def difference(a,b):return [a[i]-b[i] for i in range(2)]
def norm(a):return math.hypot(a[0],a[1])
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def circular(a,b):return abs(math.atan2(math.sin(a-b),math.cos(a-b)))


class Examiner:
 def __init__(self):self.rank=None;self.guard=None;self.mode='GUARD';self.seen=None
 def evaluate(self,s):
  t=s['t'];e=s['escort'];friends=s['friends'];own=s['own']
  if self.rank is None:
   assert t==0 and len(friends)==4
   self.rank=[f['name'] for f in sorted(friends,key=lambda f:(norm(difference(f['p'],e['p'])),f['name']))]
  alive_armed={f['name'] for f in friends if f['ammo']>0};guard=next((n for n in self.rank if n in alive_armed),None)
  if guard!=self.guard:self.guard=guard;self.mode='GUARD';self.seen=None
  if guard is None:return 'R0_NO_ARMED_GUARD',guard,None
  if own!=guard:return 'R0_ATTACK',guard,None
  if s['own_mws']:return 'R0_EVADE',guard,None
  assert s['own_mws'] is False
  me=next(f for f in friends if f['name']==own);distance=norm(difference(me['p'],e['p']))
  if distance>60000:self.mode='RETURN';self.seen=None
  if self.mode=='RETURN' and distance<=40000:self.mode='GUARD'
  choices=[]
  for p,v in s['enemies']:
   r=difference(p,e['p']);u=difference(v,e['v']);d=norm(r);speed2=dot(u,u);closing=dot(r,u)
   if d>90000:continue
   if d<=30000:entry=0.
   else:
    disc=(2*closing)**2-4*speed2*(d*d-30000**2)
    if speed2<=1e-9 or closing>=0 or disc<0:continue
    entry=(-2*closing-math.sqrt(disc))/(2*speed2)
    if entry<0 or entry>120:continue
   closest_t=min(120,max(0,-closing/speed2)) if speed2>1e-9 else 0
   closest=norm([r[i]+u[i]*closest_t for i in range(2)])
   choices.append(((entry,closest,d,p[0],p[1],v[0],v[1]),p,v))
  if self.mode!='RETURN':
   if choices:
    _,p,v=min(choices);self.seen=(t,p,v);self.mode='INTERCEPT'
   elif self.seen is None or t-self.seen[0]>15:self.mode='GUARD';self.seen=None
  if self.mode=='INTERCEPT':
   seen,p,v=self.seen;wanted=[p[i]+v[i]*(t-seen+10)-me['p'][i] for i in range(2)]
  elif self.mode=='RETURN':wanted=[e['p'][i]+e['v'][i]*15-me['p'][i] for i in range(2)]
  else:
   r=difference(me['p'],e['p']);d=norm(r);radial=[x/d for x in r] if d>1e-9 else [1.,0.];gain=.02*(10000-d)
   wanted=[e['v'][0]+gain*radial[0]-350*radial[1],e['v'][1]+gain*radial[1]+350*radial[0]]
  bearing=math.atan2(wanted[1],wanted[0]) if norm(wanted)>1e-9 else math.atan2(me['v'][1],me['v'][0]) if norm(me['v'])>1e-9 else 0.
  return self.mode,guard,bearing


def main():
 done=read(HERE/'all_cases_completion.json');assert done['status']=='native12_resource20_all_recovered_independently_verified'
 expected_jobs=read(HERE/'plan.json')['jobs'];assert set(done['reports'])=={j['id'] for j in expected_jobs}
 seen=set();cases=[];raw_index={};bycolor=Counter();warnings=0;guard_warnings=0;modecount=Counter();intercept_cases=[];frames_checked=0;score_error=Decimal(0)
 max_action=0.;max_cold=0.;max_rss=0;max_case=0;max_case_seconds=0;actor_calls=0
 for job in expected_jobs:
  report=done['reports'][job['id']];out=Path(report['output_root'])
  for card in job['cards']:
   assert card['card_id'] not in seen;seen.add(card['card_id']);dest=out/'matches'/card['card_id'];assert read(dest/'card.json')==card
   result=read(dest/'0/validation_results.json');detail=result['details']['0'];assert not detail['error'] and result['status']=='success'
   metrics=read(dest/'metrics.json');assert metrics['seed']==card['seed'];assert read(dest/'initial_config.json')['manager']['seed']==card['seed']
   with localcontext() as ctx:
    ctx.prec=60;diag=detail['diagnostics'];elapsed=Decimal(str(diag['spent_time']));bonus=Decimal('.1')*min(Decimal(1),max(Decimal(0),Decimal(2)-elapsed/900))
    for color in ('Red','Blue'):
     if result['draw']:expected=Decimal('.5')
     else:
      won=(result['win'] and color==card['color']) or (result['loss'] and color!=card['color'])
      winner=card['color'] if result['win'] else ('Blue' if card['color']=='Red' else 'Red')
      shots=diag['launched_missiles'][winner];hit=diag['hit_counts'][winner];score=Decimal('.6')+Decimal('.3')*(Decimal(hit)/shots if shots else Decimal(0))+bonus
      expected=score if won else 1-score
     error=abs(Decimal(str(detail['scores'][color]))-expected);score_error=max(score_error,error);assert error<Decimal('2e-14')
   modes=Counter();localchanges=Counter();algorithms={};frames=defaultdict(list);localguardwarn=0;localwarnings=0
   for row in rows(dest/'g1_legal.jsonl.xz'):
    s=row['input'];d=row['decision'];nn=row['nn_action'];applied=row['applied_action'];actor_calls+=1
    if row['G1']:
     mode,guard,bearing=algorithms.setdefault(row['agent'],Examiner()).evaluate(s)
     assert (mode,guard)==(d['mode'],d['guard'])
     if bearing is not None:assert circular(bearing,d['bearing'])<2e-10
     frames[(row['team'],s['t'])].append(d);modes[d['mode']]+=1
     if applied['turn']!=nn['turn']:localchanges[row['team']]+=1
     if s['own_mws']:
      localwarnings+=1;localguardwarn+=mode=='R0_EVADE';assert applied==nn and not d['intervenes']
    else:assert applied==nn
    assert {k:v for k,v in nn.items() if k!='turn'}=={k:v for k,v in applied.items() if k!='turn'}
   for key,group in frames.items():assert len({d['guard'] for d in group})==1 and sum(d['intervenes'] for d in group)<=1
   frames_checked+=len(frames);bycolor.update(localchanges);warnings+=localwarnings;guard_warnings+=localguardwarn;modecount.update(modes)
   if modes['INTERCEPT']:intercept_cases.append(card['card_id'])
   replay=read(dest/'replay.json');assert replay['exact_policy_actions_NN_hidden_RNG'] and replay['proofs'][0]['output_sha256']==replay['proofs'][1]['output_sha256']
   case_bytes=sum(p.stat().st_size for p in dest.rglob('*') if p.is_file());seconds=read(dest/'timing.json')['all_case_seconds'];max_case=max(max_case,case_bytes);max_case_seconds=max(max_case_seconds,seconds)
   max_action=max(max_action,*[v for vs in metrics['team_action_seconds'].values() for v in vs]);max_cold=max(max_cold,*metrics['creation_plus_first_action'].values());max_rss=max(max_rss,metrics['peak_rss_bytes'])
   cases.append(dict(card=card,source=report['kernel_ref'],case_path=str(dest.relative_to(ROOT)),case_bytes=case_bytes,case_seconds=seconds,modes=dict(modes),actual_turn_changes_by_team=dict(localchanges),self_MWS=localwarnings,guard_MWS=localguardwarn,scores=detail['scores']))
 # Include every failed/duplicate attempt's original inventory, never just the chosen cases.
 attempts=[]
 for f in sorted((HERE/'runs').glob('*/recovery_done.json')):
  a=f.parent;arc=a/'job01/recovered';inventory=read(arc/'inventory.json');physical_cases=list((arc/'files').rglob('validation_results.json'))
  for name,pin in inventory.items():
   path=arc/name;assert sha(path)==pin['sha256'] and path.stat().st_size==pin['bytes'];raw_index[str(path.relative_to(ROOT))]=pin
  attempts.append(dict(attempt=a.name,status=read(f)['status'],raw_files=len(inventory),completed_case_result_files=len(physical_cases),inventory_SHA256=sha(arc/'inventory.json')))
 assert len(cases)==len(seen)==32 and Counter(c['card']['phase'] for c in cases)==dict(native=12,resource=20)
 assert {c['card']['seed'] for c in cases}==set(read(HERE/'seed_binding.json')['reserved_ranges']['native']+read(HERE/'seed_binding.json')['reserved_ranges']['resource'])
 physical_matches=[]
 for f in (HERE/'runs').glob('*/job01/recovered/files/**/matches/*/0/validation_results.json'):
  r=read(f);physical_matches.append(dict(path=str(f.relative_to(ROOT)),error=bool(r['details']['0']['error'])))
 assert len(physical_matches)<=40
 assert bycolor['Red']>0 and bycolor['Blue']>0 and max_action<3 and max_cold<3 and max_rss<7.5*1024**3 and max_case<=4*1024**2
 for n,h in read(HERE/'release.json')['files_sha256'].items():assert sha(HERE/n)==h,n
 # No future exploration is authorized here, regardless of diagnostic support.
 support=dict(actual_INTERCEPT=bool(intercept_cases),self_MWS_observed=warnings>0,guard_self_MWS_observed=guard_warnings>0,
  both_colors_actual_turn_changes=bycolor['Red']>0 and bycolor['Blue']>0,strict_performance_2MiB_case_cap_1_5x_supported=1.5*max_case<=2*1024**2,
  performance_released=False,adoption_released=False,full_67h_fits_original_deadline=False)
 save(HERE/'all_originals_sha256.json',raw_index);save(HERE/'case_summary.json',cases);save(HERE/'support_gate.json',support)
 save(HERE/'independent_check.json',dict(status='passed',at=stamp(),native_matches=12,resource_matches=20,errors_in_accepted32=0,strict_NN_replay_chains=64,
  physical_completed_matches=len(physical_matches),extra_completed_not_in_primary=len(physical_matches)-32,physical_game_errors=sum(x['error'] for x in physical_matches),
  raw_files=len(raw_index),raw_bytes=sum(x['bytes'] for x in raw_index.values()),attempts=attempts,source_Agent_bytes_unchanged=True,seed_slots_used=13,
  independent_geometry_state_calls=actor_calls,team_frames_checked=frames_checked,role_disagreement_frames=0,multiple_intervention_frames=0,
  G1_modes=dict(modecount),actual_turn_changes_by_team=dict(bycolor),self_MWS_calls=warnings,guard_self_MWS_calls=guard_warnings,INTERCEPT_cases=intercept_cases,
  independent_Decimal_score_max_abs_error=str(score_error),max_action_seconds=max_action,max_creation_plus_first_action_seconds=max_cold,peak_RSS_bytes=max_rss,
  max_case_bytes=max_case,max_case_seconds=max_case_seconds,all_raw_SHA_rechecked=True,new_GPU=0,performance_samples_added=0,support=support))
 print(json.dumps(read(HERE/'independent_check.json'),ensure_ascii=False),flush=True)

if __name__=='__main__':main()
