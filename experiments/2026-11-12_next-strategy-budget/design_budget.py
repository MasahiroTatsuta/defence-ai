"""全工程の新しい設計票。実予約・既存台帳変更・POSTは行わない。"""
import hashlib
import json
import math
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MIB = 1024**2


def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,obj): (HERE/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def sec(d): return Decimal(str(d.get('seconds',0)))+Decimal(str(d.get('nanos',0)))/10**9


def build():
    active = read(HERE/'analysis_budget.json');quota=read(HERE/'quota_observation.json')
    prior=ROOT/'experiments/2026-11-11_context-residual'
    initial=read(prior/'gpu_quota_initial.json')
    assert quota['quotaRefreshTime']==initial['quotaRefreshTime']
    used=Decimal(read(prior/'budget.json')['GPU_carried_seconds'])+sec(quota['gpuQuota']['timeUsed'])
    gpu_reserved=sec(quota['gpuQuota']['timeReserved']);assert used==Decimal('73986.009') and gpu_reserved==0
    deadline=datetime.fromisoformat(read(prior/'clock.json')['deadline_utc'])
    clock=HERE/'design_clock.json'
    if not clock.exists():save('design_clock.json',dict(at=datetime.now(timezone.utc).isoformat(),absolute_deadline_utc=deadline.isoformat()))
    now=datetime.fromisoformat(read(clock)['at']);remaining=Decimal(str((deadline-now).total_seconds()))
    reference=read(HERE/'resource_reference.json')
    assert all(p['lease16200_fit'] for p in reference['job_predictions'])
    # New 2 MiB case ceiling is stricter than the completed study's 3 MiB.
    # It does not delete records. Fresh native/resource gates may reject it.
    case_bytes=2*MIB
    assert max(x['case_bytes'] for x in reference['per_condition_maximum'].values())*1.5<=case_bytes
    allocation=dict(diagnostic_saved_replay=64,zero_Source_CPU_contract=16,zero_native12=30,
                    GPU_normal_smoke_and_main=128,GPU_verification_retry=64,CPU_real_loss_contract=8,
                    trained_Source_CPU_contract=16,trained_native12=30,resource20=44,
                    exploration160=341,confirmation360=766,actual_ZIP7=16,exports_review=32,
                    metadata_seed_audit=32,CPU_retry_one_largest_job=17)
    assert allocation['exploration160']==160*2+21 and allocation['confirmation360']==360*2+46
    assert allocation['resource20']==20*2+4 and allocation['actual_ZIP7']==7*2+2
    carry_specs=[('2026-11-12_half-performance',1787,192),('2026-11-12_residual-half',140,64)]
    carry_files={};realloc=[]
    for name,old_mib,keep_mib in carry_specs:
        folder=ROOT/'experiments'/name
        paths=[p for p in folder.rglob('*') if p.is_file()]
        if 'half-performance'==name.removeprefix('2026-11-12_'):
            paths.extend([ROOT/'submissions/learnerr0_v120_20261112_ready.zip',Path.home()/'Desktop/learnerr0_v120_20261112_ready.zip'])
        total=0
        for p in sorted(paths):
            label=str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)
            carry_files[label]=dict(bytes=p.stat().st_size,sha256=sha(p));total+=p.stat().st_size
        assert total<keep_mib*MIB
        realloc.append(dict(study=name,files=len(paths),actual_bytes=total,old_reserved_bytes=old_mib*MIB,
                            proposed_kept_bytes=keep_mib*MIB,proposed_released_bytes=(old_mib-keep_mib)*MIB))
    # Confirmation absence is proved by no attempt or POST lock, not by score alone.
    perf=ROOT/'experiments/2026-11-12_half-performance'
    assert not list((perf/'comparison_runs').glob('confirmation_*'))
    assert read(perf/'exploration_gate.json')['passed'] is False
    save('carry_inventory.json',carry_files)
    released=sum(x['proposed_released_bytes'] for x in realloc)
    new_bytes=sum(allocation.values())*MIB
    next_global=active['global_reserved_bytes']-released+new_bytes
    save('retention_reallocation_proposal.json',dict(status='proposal_only_not_activated',scopes=realloc,
        carry_inventory_sha256=sha(HERE/'carry_inventory.json'),released_bytes=released,new_reserved_bytes=new_bytes,
        proposed_global_reserved_bytes=next_global,cap_bytes=16*1024**3,fit=next_global<=16*1024**3,
        old_ledgers_rewritten=False,original_files_deleted=False,old_unused_seeds_released=False))
    wall=dict(saved_diagnostic_with_own_retry=6,implementation_Source_seed_freeze=2,
              zero_Source_CPU_contract=1,zero_native12=2,GPU_smoke_main_and_host_gates=4,
              CPU_real_loss_contract=1,trained_Source_CPU_contract=1,trained_native12=2,resource20=2,
              exploration160=reference['estimates']['exploration']['whole_hours_reserved'],
              confirmation360=reference['estimates']['confirmation']['whole_hours_reserved'],
              actual_ZIP7=5,final_audit_export=Decimal(8)/3,normal_queue=2,CPU_GPU_retry_queue=7)
    wall_seconds=sum(Decimal(str(v))*3600 for v in wall.values())
    new_gpu=14400;gpu_upper=used+gpu_reserved+new_gpu
    prospective_end=now+timedelta(seconds=float(wall_seconds))
    gates={
        'retention_after_proposed_settlement':next_global<=16*1024**3,
        'current_GPU_cap':gpu_upper<=79200,
        'current_absolute_deadline':wall_seconds<=remaining,
        'fresh_Source_and_Code_frozen':False,'complete_new_seed_audit_and_durable_reservation':False,
        'fresh_zero_and_trained_native_and_GPU_loss_checks':False,'fresh_resource20':False,
        'live_slots_and_Input_before_POST':False,'new_budget_activation':False}
    diagnostic=dict(status='design_fits_current_caps_not_execution_release',new_GPU_seconds=0,new_matches=0,
        normal_CPU_saved_replay_jobs=1,retry_CPU_saved_replay_jobs=1,CPU_lease_seconds=3600,
        additional_retention_bytes=64*MIB,global_retention_bytes=active['global_reserved_bytes']+64*MIB,
        total_wall_seconds=21600,latest_start_utc=(deadline-timedelta(hours=6)).isoformat(),
        deadline_fit=remaining>=21600,retention_fit=active['global_reserved_bytes']+64*MIB<=16*1024**3,
        deliverable='legal-observation command/mission timeline and explicit missing-data map; R0 unchanged',
        fresh_native_matches_or_training_allowed=False,
        source_and_input_fix_before_remote_replay_required=True,launch_ready=False)
    short_gpu=5100
    short_wall=wall_seconds-Decimal(3*3600)
    save('next_budget.json',dict(status='whole_pipeline_design_complete_not_activated',at=now.isoformat(),
        deadline_utc=deadline.isoformat(),remaining_seconds_at_design=str(remaining),
        active_local_analysis_global_reserved_bytes=active['global_reserved_bytes'],
        GPU_used_seconds=str(used),GPU_api_reserved_seconds=str(gpu_reserved),GPU_remaining_seconds=str(Decimal(79200)-used-gpu_reserved),
        quota_observation_sha256=sha(HERE/'quota_observation.json'),current_cap_GPU_seconds=79200,current_cap_bytes=16*1024**3,
        recommended_immediate_diagnostic=diagnostic,
        N1_single_residual_2h=dict(launch_ready=False,architecture='fresh 279->32->31 single residual + two 279->32->1 critics; base315 frozen',
            corrected_logit_bound=0.5,new_parameters=27969,new_tensors=12,total_tensors=327,
            CPU_jobs_normal=89,CPU_jobs_retry_max=2,CPU_normal_matches=571,CPU_retry_matches_max=8,
            GPU_jobs_normal=2,GPU_jobs_verification_retry_max=1,
            GPU_plan=dict(smoke_lease_seconds=2400,smoke_learning_cap_seconds=900,smoke_min_completed=8,smoke_min_updates=32,
                          main_lease_seconds=10200,main_learning_seconds=7200,main_min_completed=16,main_min_updates=1000,
                          verification_only_retry_seconds=1800,full_training_duplicate_reserved=False),
            GPU_additional_seconds=new_gpu,GPU_upper_seconds=str(gpu_upper),GPU_current_cap_shortfall_seconds=str(max(Decimal(0),gpu_upper-79200)),
            GPU_cap_change_proposal_seconds=90000,GPU_proposed_cap_margin_seconds=str(Decimal(90000)-gpu_upper),
            allocations_MiB=allocation,new_retention_bytes=new_bytes,global_retention_bytes=next_global,
            retention_margin_bytes=16*1024**3-next_global,
            phase_wall_hours={k:str(v) for k,v in wall.items()},total_wall_seconds=str(wall_seconds),
            total_wall_hours=str(wall_seconds/3600),latest_start_for_current_deadline=(deadline-timedelta(seconds=float(wall_seconds))).isoformat(),
            not_authorized_earliest_completion_if_started_at_design=prospective_end.isoformat(),
            deadline_shortfall_seconds=str(max(Decimal(0),wall_seconds-remaining)),gates=gates,
            maximum_new_case_bytes=case_bytes,maximum_CPU_session_seconds=16200,
            maximum_official_process_seconds=1800,maximum_nonmatch_seconds=1800,
            new_resource_must_check_full_1_5x_cases_jobs_nonmatch_stage_and_deadline=True,
            comparison='new paired 20 exploration seeds and independent 45 confirmation seeds, B26/A25, Red/Blue, vs R0',
            acceptance='both opponents mean>0 and >=2SE and one-sided p<=0.025; no negative2SE color; both phases; errors0',
            algorithm_causal_advantage_or_training_seed_generalization_proven_by_this_design=False,
            source_615_half_candidate_not_reused_as_trained_N1=True),
        rejected_short_training_reference=dict(new_GPU_seconds=short_gpu,GPU_upper_seconds=str(used+short_gpu),GPU_cap_fit=used+short_gpu<=79200,
            only_main_learning_seconds=1500,total_wall_seconds=str(short_wall),deadline_fit=short_wall<=remaining,
            why_not_recommended='25min learning is less than prior120min; full pipeline still misses original deadline; no evidence shorter learning fixes failure'),
        execution_released=False,old_clock_or_GPU_consumption_reset=False,reallocation_activated=False,
        CPU_service_cap=5,legacy_unknown_CPU_reserved=2,new_CPU_concurrency_max=3,GPU_execution_concurrency=1,parallel_models=False))
    save('seed_proposal.json',dict(status='proposed_only_not_audited_not_reserved',
        initialization=27948000,smoke=[27949000,27949007],main=[27950000,27952047],
        zero_native=[27953000,27953001],trained_native=[27953100,27953101],resource=[27953200,27953209],
        exploration=[27954000,27954019],confirmation=[27955000,27955044],actual_ZIP=[27956000,27956006],
        values=2143,no_reuse_of_old_unused_reserved_seeds=True))
    print(json.dumps(dict(diagnostic_fit=diagnostic['deadline_fit'] and diagnostic['retention_fit'],
        N1_hours=str(wall_seconds/3600),N1_GPU_upper=str(gpu_upper),N1_retention=next_global,
        N1_retention_margin=16*1024**3-next_global,gates=gates),indent=2))


if __name__=='__main__':build()
