"""Read-only post-qualification proposal; one future retry, same adoption gates."""
from datetime import datetime,timedelta,timezone
from decimal import Decimal
from common import HERE,ROOT,read,save,sha,stamp

def main():
 deadline=datetime.fromisoformat(read(HERE/'budget.json')['global_deadline_utc']);now=datetime.now(timezone.utc)
 alloc=dict(resource20=64,exploration160=501,confirmation360=1126,actual_ZIP7=23,final_exports=32,metadata=16,one_CPU_retry=25)
 wall=dict(resource20=Decimal(2),exploration160=Decimal(9),confirmation360=Decimal(18),actual_ZIP7=Decimal(5),audit_export=Decimal(8)/3,normal_queue=Decimal(2),one_retry_with_queue_recovery=Decimal(6))
 hours=sum(wall.values());old=read(ROOT/'experiments/2026-11-11_context-residual/budget.json')
 assert read(ROOT/'experiments/2026-11-11_context-compact/final_delivery_manifest.json')['training_export_actual_upper_bytes']==136578046
 # Completed exploration keeps its full 116,972,247 bytes inside a separate 128 MiB reservation.
 old_explore_kept=128*1024**2;released_explore=old['new_components_bytes']['exploration_160']-old_explore_kept
 upper=read(HERE/'budget.json')['total_reserved_bytes']-released_explore+sum(alloc.values())*1024**2
 assert upper<=16*1024**3
 latest=deadline-timedelta(seconds=float(hours*3600))
 result=dict(status='post_native_future_budget_proposal_not_released',at=stamp(),global_deadline_utc=deadline.isoformat(),
  native_completion_present=(HERE/'completion.json').exists(),CPU_jobs_normal=73,CPU_retry_jobs_max=1,CPU_matches_normal=547,CPU_matches_upper=555,
  allocations_MiB=alloc,new_future_reserved_bytes=sum(alloc.values())*1024**2,global_reserved_upper_bytes=upper,cap_bytes=16*1024**3,
  prior_exploration_keep_bytes=old_explore_kept,prior_exploration_actual_bytes=116972247,old_ledgers_unchanged=True,
  wall_hours={k:str(v) for k,v in wall.items()},total_future_hours=str(hours),latest_future_start_utc=latest.isoformat(),latest_future_start_JST=latest.astimezone(timezone(timedelta(hours=9))).isoformat(),
  deadline_fit_now=now<=latest,new_GPU=0,performance_launch_ready=False,resource_launch_ready=False,
  changes_from_prior_proposal=['future CPU retry maximum 2 -> 1; all future job leases capped16200s (old maximum21000); new1.5x resource forecast must fit; reserve4.5h lease+1.5h queue/recovery','Source/implementation/native already completed are not reserved a second time; full stage140MiB still retained'],
  blockers=['native12 all raw independent audit','future runner and 73 fixed jobs must be frozen and checked','resource20 must newly pass 1.5x time/byte/session/nonmatch/remaining-deadline gates','live slots/Input/quota and seed reservation binding must be rechecked before POST'],
  adoption_unchanged='both B26/A25 positive2SE and one-sidedp<=.025; no color negative2SE; separate20/45 seed stages; no old/resource pooling')
 save(HERE/'next_budget_recheck.json',result)
 print({k:result[k] for k in ('total_future_hours','latest_future_start_JST','deadline_fit_now','global_reserved_upper_bytes','performance_launch_ready')})

if __name__=='__main__':main()
