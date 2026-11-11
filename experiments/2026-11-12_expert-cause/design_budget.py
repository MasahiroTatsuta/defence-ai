"""Reproducible next-study proposals; no POST, seed reservation or ledger mutation."""
from datetime import datetime,timedelta,timezone
from decimal import Decimal
from pathlib import Path
import json
from common import HERE,ROOT,read,save,sha,stamp

MIB=1024**2

def total(path):return sum(f.stat().st_size for f in path.rglob('*') if f.is_file())

def build():
    parent=ROOT/'experiments/2026-11-11_context-compact';original=ROOT/'experiments/2026-11-11_context-residual'
    b=read(original/'budget.json');quota=read(HERE/'quota_design_observation.json')
    assert quota['quotaRefreshTime']=='2026-11-14T00:00:00Z'
    def seconds(r):return Decimal(r.get('seconds',0))+Decimal(r.get('nanos',0))/10**9
    used=Decimal(b['GPU_carried_seconds'])+seconds(quota['gpuQuota']['timeUsed'])
    reserved=seconds(quota['gpuQuota']['timeReserved']);remaining=Decimal(79200)-used-reserved
    retained=sum(total(p) for p in (parent/'comparison_runs').glob('exploration_*'))
    retained+=sum(p.stat().st_size for p in (parent/'comparison_accepted').glob('exploration_*.json'))
    retained+=sum((parent/n).stat().st_size for n in ('exploration_rows.json','exploration_completion.json','exploration_gate.json','independent_raw_statistics.json'))
    carry=128*MIB;assert retained<=carry
    for scope in (parent,original):assert not list((scope/'comparison_runs').glob('confirmation_*/job01/post_once.lock'))
    released_confirm=b['new_components_bytes']['confirmation_360']
    released_explore=b['new_components_bytes']['exploration_160']-carry
    current_training=read(parent/'final_delivery_manifest.json')['training_export_actual_upper_bytes']+read(HERE/'diagnostic_budget.json')['total_new_reserved_bytes']
    training_headroom=b['new_components_bytes']['training_all_raw']-current_training;assert training_headroom>0
    components=dict(source_and_CPU_contract=16,native12=42,resource20=64,exploration160=501,confirmation360=1126,actual_ZIP7=23,final_exports_review=32,metadata=16,CPU_retry_two_largest_jobs=50)
    # 3 MiB/case + 1 MiB/job; same official CPU/time/memory limits.
    assert components['exploration160']==160*3+21 and components['confirmation360']==360*3+46
    wall=dict(implementation_and_freeze=2,source_and_CPU_contract=1,native12=2,resource20=2,exploration160=9,confirmation360=18,actual_ZIP7=5,final_audit_and_export=Decimal(8)/3,normal_queue=2,all_retries=12)
    deadline=datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc']);now=datetime.now(timezone.utc)
    estimates=read(parent/'comparison_reforecast.json');assert estimates['performance_launch_ready']
    assert estimates['predicted_wall_seconds']['exploration']<9*3600 and estimates['predicted_wall_seconds']['confirmation']<18*3600
    proposals={}
    for name,gpu in [('A_frozen_residual_half',False),('B_single_residual_short_training',True)]:
        alloc=dict(components);time=dict(wall)
        if gpu:alloc['GPU_all_raw_normal_and_retry']=128;time['GPU_smoke_main_and_host_gates']=Decimal('1.5')
        new_bytes=sum(alloc.values())*MIB
        freed=released_confirm+released_explore+(training_headroom if gpu else 0)
        global_reserved=b['total_reserved_bytes']-freed+new_bytes
        gpu_plan=dict(smoke_lease_seconds=1500,smoke_learning_cap_seconds=600,main_lease_seconds=2700,main_learning_seconds=1500,verification_retry_seconds=900) if gpu else dict(new_GPU_seconds=0)
        new_seconds=5100 if gpu else 0
        hours=sum(Decimal(str(x)) for x in time.values());wall_seconds=hours*3600
        last=deadline-timedelta(seconds=float(wall_seconds))
        proposals[name]=dict(launch_ready=False,new_training=gpu,CPU_jobs_normal=80,CPU_jobs_retry=2,CPU_matches_planned=559,CPU_matches_upper_including_two_retries=575,GPU_jobs_normal=2 if gpu else 0,GPU_jobs_verification_retry=1 if gpu else 0,
          allocations_MiB=alloc,new_reserved_bytes=new_bytes,global_reserved_bytes=global_reserved,retention_fit=global_reserved<=16*1024**3,
          GPU_plan=gpu_plan,GPU_total_new_reserved_seconds=new_seconds,GPU_upper_seconds=str(used+reserved+new_seconds),GPU_fit=Decimal(new_seconds)<=remaining,GPU_remaining_after_reservations_seconds=str(remaining-new_seconds),
          phase_wall_hours={k:str(v) for k,v in time.items()},total_wall_hours=str(hours),total_wall_seconds=str(wall_seconds),
          latest_work_start_UTC=last.isoformat(),latest_work_start_JST=last.astimezone(timezone(timedelta(hours=9))).isoformat(),deadline_fit_at_design=now<=last,
          blockers=['new code/Source and CPU/native qualification pending','new seed complete audit and durable reservation pending','fresh live slots/Input SHA/quota pre-POST checks pending','new resource20 reforecast must pass all 1.5x byte/time/deadline gates'])
        if gpu:proposals[name]['additional_constraints']=['smoke8 completed/32 updates and all-output independent host recovery before main','main>=16 completed and>=1000 updates; last atomic checkpoint within1500s; no gate relaxation','900s is verification-only retry; a full smoke/main duplicate requires new actual-spend reconciliation and may not fit','new GPU image fixed to verified T4 image; one GPU at a time']
    # Same per-case reservation and concurrency for 3 arms; not a physical runtime lower bound.
    third_arm_hours=sum(Decimal(str(x)) for x in wall.values())+Decimal('1.5')+Decimal('13.5')
    result=dict(status='complete_budget_design_not_execution_release',at=stamp(),deadline_utc=deadline.isoformat(),quota_observation_sha256=sha(HERE/'quota_design_observation.json'),GPU_current_conservative_seconds=str(used),GPU_current_reserved_seconds=str(reserved),GPU_remaining_seconds=str(remaining),
      prior_global_reservation_bytes=b['total_reserved_bytes'],prior_budget_sha256=sha(original/'budget.json'),completed_exploration_actual_bytes=retained,completed_exploration_kept_upper_bytes=carry,
      reallocated_unstarted_confirmation_bytes=released_confirm,reallocated_completed_exploration_headroom_bytes=released_explore,current_training_and_diagnostic_reservations_bytes=current_training,settled_training_headroom_bytes=training_headroom,
      proposals=proposals,three_arm_reference_wall_hours=str(third_arm_hours),three_arm_estimate_deadline_fit=now+timedelta(hours=float(third_arm_hours))<=deadline,
      maximum_new_case_raw_bytes=3*MIB,one_case_factor=1.5,old_raw_originals_deleted=False,old_ledger_rewritten=False,model_parallelism=False,
      proposed_seeds_not_audited_or_reserved=dict(initializer=27919000,smoke=[27920000,27920007],main=[27921000,27923047],native=[27924000,27924001],resource=[27924100,27924109],exploration=[27925000,27925019],confirmation=[27926000,27926044],actual_ZIP=[27927000,27927006]))
    assert all(v['retention_fit'] and v['GPU_fit'] for v in proposals.values())
    save(HERE/'next_budget.json',result);return result

if __name__=='__main__':
    result=build()
    print(json.dumps({k:{n:v[n] for n in ('global_reserved_bytes','GPU_upper_seconds','total_wall_hours','latest_work_start_JST','launch_ready')} for k,v in result['proposals'].items()},indent=2))
