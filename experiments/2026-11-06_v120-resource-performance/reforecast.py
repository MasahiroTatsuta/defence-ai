"""30件全回収後だけ時間・容量最大×1.5を予測。採否得点を参照しない。"""
import math
from datetime import datetime,timezone
from common import HERE,ROOT,read,save,sha,stamp
from prepare import PARENT,DESIGN

def list_schedule(jobs,durations,lanes=3):
 pending={j['id']:j for j in jobs};ends={};free=[0.]*lanes
 while pending:
  ready=[j for j in pending.values() if all(dep in ends or not any(x['id']==dep for x in jobs) for dep in j['requires'])]
  if not ready:raise ValueError('job dependency cycle')
  options=[]
  for j in ready:
   dep=max([ends.get(n,0.) for n in j['requires']]+[0.])
   lane=min(range(lanes),key=lambda i:max(free[i],dep))
   options.append((max(free[lane],dep),j['id'],lane,j))
  start,_,lane,j=min(options,key=lambda v:(v[0],v[1]));end=start+durations[j['id']];free[lane]=end;ends[j['id']]=end;pending.pop(j['id'])
 return max(ends.values(),default=0.)

def forecast():
 jobs=[j for j in read(HERE/'plan.json')['jobs'] if j['phase']=='resource'];reports=[read(HERE/(j['id']+'_completion.json')) for j in jobs]
 assert sum(r['verified_matches'] for r in reports)==30 and all(r['status']=='all_raw_independently_verified' for r in reports)
 observed={};notebook_fixed=[];queue_recovery=[];fixed=[]
 for r in reports:
  timing={v['card_id']:v for v in r['times']}
  for s in r['sizes']:
   key=(s['opponent'],s['color'],s['variant']);assert key not in observed
   t=timing[s['card_id']];observed[key]=dict(case_bytes=s['case_bytes'],case_seconds=t['all_case_seconds'],official_seconds=t['official_process_seconds'],case_nonmatch_seconds=t['all_case_seconds']-t['official_process_seconds'])
  case_total=sum(t['all_case_seconds'] for t in r['times'])
  notebook_fixed.append(max(0.,r['notebook_wall_seconds']-case_total))
  queue_recovery.append(max(0.,r['full_POST_to_host_audit_seconds']-r['notebook_wall_seconds']))
  fixed.append(r['fixed_all_host_API_bytes'])
 assert len(observed)==30
 factor=1.5;fixed_bytes=math.ceil(max(fixed)*factor)
 fixed_notebook_seconds=max(notebook_fixed)*factor;fixed_queue_seconds=max(queue_recovery)*factor
 fixed_seconds=fixed_notebook_seconds+fixed_queue_seconds
 designjobs=read(DESIGN/'jobs.json');cards={c['card_id']:c for c in read(DESIGN/'cards.json')};durations={};bytes_by_phase={};phase_seconds={};normal_ok=True;job_nonmatch_ok=True;details=[]
 for phase in ('exploration','confirmation'):
  selected=[j for j in designjobs if j['phase']==phase];phase_bytes=0
  for j in selected:
   rows=[cards[n] for n in j['cards']];prediction=[]
   for c in rows:
    o=observed[c['opponent'],c['color'],c['variant']]
    item=dict(card_id=c['card_id'],bytes=math.ceil(o['case_bytes']*factor),seconds=o['case_seconds']*factor,official_seconds=o['official_seconds']*factor,nonmatch_seconds=o['case_nonmatch_seconds']*factor)
    prediction.append(item)
    normal_ok=normal_ok and item['bytes']<=4*1024**2 and item['official_seconds']<=1800
   duration=fixed_seconds+sum(x['seconds'] for x in prediction);total_bytes=fixed_bytes+sum(x['bytes'] for x in prediction)
   overhead=fixed_notebook_seconds+sum(x['nonmatch_seconds'] for x in prediction)
   job_nonmatch_ok=job_nonmatch_ok and overhead<=1800
   normal_ok=normal_ok and total_bytes<=j['all_raw_cap_bytes'] and duration<=j['normal_execution_seconds']
   durations[j['id']]=duration;phase_bytes+=total_bytes;details.append(dict(job_id=j['id'],bytes=total_bytes,seconds=duration,nonmatch_upper_seconds=overhead))
  bytes_by_phase[phase]=phase_bytes;phase_seconds[phase]=list_schedule(selected,durations)
 budget=read(DESIGN/'full_pipeline_budget.json');clock=read(HERE/'clock.json');remaining=(datetime.fromisoformat(clock['deadline_utc'])-datetime.now(timezone.utc)).total_seconds()
 # 追試・ZIP7の予約も残し、再試行12h/待機2h/未配分160分を残余時刻へ拘束。
 future_reserve_seconds=phase_seconds['exploration']+phase_seconds['confirmation']+5*3600+12*3600+2*3600+160*60
 storage_ok=all(bytes_by_phase[p]<=budget['new_components'][p+'240' if p=='exploration' else p+'540'] for p in bytes_by_phase)
 phase_ok=phase_seconds['exploration']<=48*3600 and phase_seconds['confirmation']<=104*3600
 # Notebook外のqueue/API回収を1800秒へ重ねず、別の全工程queue8hへ保守拘束する。
 # 旧Source/nativeは全経過をqueueと仮定する上界（実computeまで含む）を使用。
 prior_queue_upper=max(0.,(datetime.fromisoformat(read(PARENT/'completion.json')['at'])-datetime.fromisoformat(clock['started_utc'])).total_seconds())
 future_jobs=sum(j['phase'] in ('exploration','confirmation','final_zip') for j in designjobs)
 queue_total_upper=prior_queue_upper+sum(queue_recovery)+future_jobs*fixed_queue_seconds
 gates=dict(all30_complete=True,case_and_job_caps=normal_ok,whole_job_nonmatch1800=job_nonmatch_ok,whole_pipeline_queue8h=queue_total_upper<=8*3600,fixed_API_host_one_MiB=fixed_bytes<=1024**2,phase_and_global_time=phase_ok and future_reserve_seconds<=remaining,whole_future_retention=storage_ok and budget['total_reserved_bytes']<=budget['cap_bytes'])
 passed=all(gates.values())
 result=dict(status='passed' if passed else 'failed',performance_launch_ready=passed,at=stamp(),factor=factor,gates=gates,resource_results_sha256={j['id']:sha(HERE/(j['id']+'_completion.json')) for j in jobs},
  native_completion_sha256=sha(PARENT/'completion.json'),plan_sha256=sha(HERE/'plan.json'),fixed_API_host_bytes_upper=fixed_bytes,fixed_queue_setup_recovery_seconds_upper=fixed_seconds,
  fixed_Notebook_setup_seconds_upper=fixed_notebook_seconds,fixed_external_queue_recovery_seconds_upper=fixed_queue_seconds,
  queue8h_proof=dict(prior_Source_native_full_elapsed_upper_seconds=prior_queue_upper,resource_external_queue_recovery_actual_seconds=sum(queue_recovery),all_future_job_count=future_jobs,all_future_queue_recovery_sum_upper_seconds=future_jobs*fixed_queue_seconds,total_upper_seconds=queue_total_upper,cap_seconds=28800),
  predicted_bytes=bytes_by_phase,predicted_wall_seconds=phase_seconds,future_time_with_retry_queue_ZIP_seconds=future_reserve_seconds,overall_remaining_seconds=remaining,observed_conditions=[dict(opponent=k[0],color=k[1],variant=k[2],**v) for k,v in observed.items()],jobs=details,
  scores_not_used=True,one_resource_seed_per_condition_uncertainty=True,all_unstarted_stage_reservations_retained=True,new_GPU_seconds=0)
 save(HERE/'resource_reforecast.json',result);return result
