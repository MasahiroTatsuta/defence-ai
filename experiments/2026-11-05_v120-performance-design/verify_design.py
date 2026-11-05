"""全カード/依存/各保持成分/最長通常スケジュールを独立に照合。外部実行なし。"""
import collections,hashlib,json,math
from pathlib import Path
from selection_gate import critical
HERE=Path(__file__).resolve().parent;MIB=1024**2
def read(name):return json.loads((HERE/name).read_bytes())
def save(name,value):(HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')

def simulate(jobs,phase):
 pending={j['id']:j for j in jobs if j['phase']==phase};all_ids=set(pending);finished={dep for j in pending.values() for dep in j['requires'] if dep not in all_ids}
 now=0.;running=[];schedule=[]
 while pending or running:
  ready=sorted((j for j in pending.values() if set(j['requires'])<=finished),key=lambda j:(not j['first_gate'],-j['normal_execution_seconds'],j['id']))
  for job in ready[:max(0,3-len(running))]:
   end=now+job['normal_execution_seconds'];running.append((end,job['id']));schedule.append(dict(job=job['id'],started_seconds=now,ended_seconds=end));del pending[job['id']]
  if not running:raise ValueError('dependency cycle')
  now=min(end for end,_ in running);done=[key for end,key in running if end<=now];finished.update(done);running=[(end,key) for end,key in running if key not in done]
 return now/3600,schedule

def verify():
 protocol=read('protocol.json');cards=read('cards.json');jobs=read('jobs.json');b=read('full_pipeline_budget.json');clock=read('time_budget.json')
 ids={c['card_id'] for c in cards};assert len(ids)==len(cards)==829
 assert collections.Counter(c['phase'] for c in cards)==protocol['counts'];assert len({j['id'] for j in jobs})==len(jobs)==99
 used=[c for j in jobs for c in j['cards']];assert len(used)==len(ids) and set(used)==ids
 byid={c['card_id']:c for c in cards};byjob={j['id']:j for j in jobs}
 for j in jobs:
  assert all(dep in byjob for dep in j['requires']) and j['requires_gates'] and j['release_required'] is True
  assert j['normal_execution_seconds']==1800*(len(j['cards'])+1)<=j['notebook_session_seconds']==21600
  assert j['all_raw_cap_bytes']==sum((8 if byid[c]['phase']=='neutrality' else 4)*MIB for c in j['cards'])+MIB
  if j['phase'] not in ('neutrality','final_zip'):
   blocks=collections.defaultdict(list)
   for c in j['cards']:blocks[byid[c]['block_id']].append(byid[c])
   for block in blocks.values():
    assert len(block)==3 and {c['variant'] for c in block}=={'R0','Ctrain','Pmix'} and {c['position'] for c in block}=={1,2,3}
    assert len({(c['seed'],c['opponent'],c['color']) for c in block})==1
 for phase,n in [('exploration',20),('confirmation',45)]:
  phasecards=[c for c in cards if c['phase']==phase];seeds={c['seed'] for c in phasecards};assert len(seeds)==n
  assert len(phasecards)==n*2*2*3
  for opponent in ['B26','A25']:
   block_positions=collections.Counter((c['variant'],c['position']) for c in phasecards if c['opponent']==opponent)
   assert max(block_positions.values())-min(block_positions.values())<=1
 assert not ({c['seed'] for c in cards if c['phase']=='exploration'}&{c['seed'] for c in cards if c['phase']=='confirmation'})
 assert sum(b['retained_components'].values())+sum(b['new_components'].values())==b['total_reserved_bytes']<=b['cap_bytes']==16*1024**3
 assert b['cap_bytes']-b['total_reserved_bytes']==b['headroom_bytes'] and b['all_active_failure_plus_largest_retry_fits']
 assert b['new_GPU_seconds']==0 and b['GPU_cap_seconds']==79200
 assert sum(clock['phase_base_hours'].values())+clock['retry_shared_hours']+clock['additional_shared_queue_recovery_hours']+clock['unassigned_overall_headroom_hours']==clock['overall_hours']==192
 phase_hours={};schedules={}
 for phase in protocol['counts']:
  hours,schedule=simulate(jobs,phase);assert hours<=clock['phase_base_hours'][phase];phase_hours[phase]=hours;schedules[phase]=schedule
  largest=max(j['normal_execution_seconds'] for j in jobs if j['phase']==phase)/3600
  assert hours+largest<=clock['phase_hard_max_hours'][phase]
 normal=2.+sum(phase_hours.values());queue=sum(clock['phase_base_hours'].values())-normal+clock['additional_shared_queue_recovery_hours'];assert normal+12+queue<=192
 sensitivity=[]
 for phase,n,alpha in [('exploration',20,.0125),('confirmation',45,.025)]:
  t=critical(n-1,alpha)
  for sd in [.15,.25,.35]:sensitivity.append(dict(phase=phase,n=n,contrast_SD_assumed=sd,Student_t_threshold=t,minimum_positive_mean_at_gate=max(2,t)*sd/math.sqrt(n),not_80_percent_power=True,not_derived_from_v110_scores=True))
 save('normal_schedule.json',dict(job_duration_caps_not_runtime_forecast=True,normal_critical_path_hours=normal,Source_normal_hours=2.,phase_hours=phase_hours,shared_retry_hours=12,additional_queue_or_recovery_buffer_hours=queue,total_with_retry_and_buffer=normal+12+queue,headroom_to_192_hours=192-normal-12-queue,each_stage_largest_single_retry_fits_hard_stage_cap=True,schedules=schedules))
 save('sensitivity.json',sensitivity)
 result=dict(status='design_arithmetic_and_dependencies_verified_not_runtime_validated',cards=829,jobs=99,normal_matches_by_phase=protocol['counts'],headroom_bytes=b['headroom_bytes'],normal_worst_cap_schedule_hours=normal,with_retry_and_extra_buffer_hours=normal+12+queue,new_service_POSTs=0,new_CPU_matches=0,new_GPU_seconds=0,launch_ready=False)
 save('verification.json',result);return result
if __name__=='__main__':print(json.dumps(verify(),ensure_ascii=False))
