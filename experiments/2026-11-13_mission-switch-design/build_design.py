"""全カード/資源/採否の設計票。原台帳・seed実予約・POSTを変更しない。"""
from datetime import datetime,timedelta,timezone
from decimal import Decimal
import hashlib,json,math
from pathlib import Path

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];MIB=1024**2
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,o):(HERE/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')


def main():
    assert not (HERE/'full_pipeline_budget.json').exists()
    now=datetime.now(timezone.utc);active=read(HERE/'analysis_budget.json');deadline=datetime.fromisoformat(active['original_deadline_utc'])
    ref=read(ROOT/'experiments/2026-11-12_next-strategy-budget/resource_reference.json');rmax=ref['per_condition_maximum']
    cards=[];jobs=[];seeds=set()
    jobs.append(dict(id='source',phase='source_contract',cards=[],requires=[],session_seconds=7200,retention_MiB=16))
    def card(phase,slot,op,col,arm,mode='normal'):
        seeds.add(slot);c=dict(card_id=f'{phase}_{slot}_{op}_{col}_{arm}_{mode}',phase=phase,seed_slot=slot,opponent=op,color=col,variant=arm,mode=mode)
        cards.append(c);return c
    for condition,(op,col) in enumerate([('B26','Red'),('A25','Blue'),('self','Red')]):
        for arm in ('R0','G1'):
            j=f'native_{condition}_{arm}';cs=[card('native',f'N{condition}',op,col,arm,m) for m in ('normal','measured')]
            requires=['source'] if j=='native_0_R0' else ['native_0_R0'] if j=='native_0_G1' else ['native_0_G1']
            jobs.append(dict(id=j,phase='native',cards=[c['card_id'] for c in cs],requires=requires,session_seconds=10800,retention_MiB=10))
    native_ids=[j['id'] for j in jobs if j['phase']=='native']
    # 10 opponent/color cells, two variants each; every pair has its own fresh slot.
    rc=[]
    conditions=[('B26','Red'),('A25','Blue'),('B26','Blue'),('A25','Red'),('H4','Red'),('H4','Blue'),('BenchMark','Red'),('BenchMark','Blue'),('C0','Red'),('C0','Blue')]
    for i,(op,col) in enumerate(conditions):rc.extend([card('resource',f'R{i}',op,col,a) for a in ('R0','G1')])
    for i,chunk in enumerate([rc[:4],rc[4:12],rc[12:]]):
        jobs.append(dict(id=f'resource_{i}',phase='resource',cards=[c['card_id'] for c in chunk],requires=native_ids if i==0 else ['resource_0'],session_seconds=16200,retention_MiB=len(chunk)*4+2))
    for phase,n,prefix in [('exploration',20,'E'),('confirmation',45,'C')]:
        for i in range(n):
            cs=[card(phase,f'{prefix}{i}',op,col,a) for op in ('B26','A25') for col in ('Red','Blue') for a in ('R0','G1')]
            requirements=[f'resource_{k}' for k in range(3)] if phase=='exploration' else [f'exploration_{k}' for k in range(20)]
            if i:requirements=[phase+'_0']
            jobs.append(dict(id=f'{phase}_{i}',phase=phase,cards=[c['card_id'] for c in cs],requires=requirements,session_seconds=16200,retention_MiB=18))
    z=[]
    for i,(op,col) in enumerate([('H4','Red'),('H4','Blue'),('C0','Red'),('C0','Blue'),('BenchMark','Red'),('BenchMark','Blue'),('self','Red')]):z.append(card('ZIP',f'Z{i}',op,col,'selected'))
    for i,cs in enumerate([z[:1],z[1:]]):jobs.append(dict(id=f'ZIP_{i}',phase='ZIP',cards=[c['card_id'] for c in cs],requires=[f'confirmation_{k}' for k in range(45)] if i==0 else ['ZIP_0'],session_seconds=16200,retention_MiB=len(cs)*2+2))
    assert len(cards)==559 and len(jobs)==77 and len(seeds)==85
    lookup={c['card_id']:c for c in cards};assert sum(len(j['cards']) for j in jobs)==559
    schedules={}
    for phase in ('exploration','confirmation'):
        durations=[]
        for j in [j for j in jobs if j['phase']==phase]:
            case_times=[]
            for name in j['cards']:
                c=lookup[name];base=rmax[f"{c['opponent']}/{c['color']}/R0"]['all_case_seconds']
                # Guard is unmeasured: prior slower arm is an empirical planning proxy only.
                if c['variant']=='G1':base=max(base,rmax[f"{c['opponent']}/{c['color']}/SwitchResidual"]['all_case_seconds'])
                case_times.append(base)
            seconds=1.5*(sum(case_times)+ref['setup_max_seconds']+ref['external_queue_recovery_max_seconds'])
            assert seconds<=16200;durations.append(seconds)
        # First complete 8-card seed block is serial, then at most3 lanes.
        lanes=[0.,0.,0.]
        for d in durations[1:]:i=min(range(3),key=lanes.__getitem__);lanes[i]+=d
        wall=durations[0]+max(lanes);schedules[phase]=dict(jobs=len(durations),projected_job_seconds=max(durations),projected_wall_seconds=wall,reserved_hours=math.ceil(wall/3600))
    wall=dict(implementation_Source_seed_freeze=2,Source_CPU_contract=1,native12=3,resource20=3,
              exploration160=schedules['exploration']['reserved_hours'],confirmation360=schedules['confirmation']['reserved_hours'],
              actual_selected_ZIP7=5,final_audit_export=2,additional_admission_queue=2,one_CPU_retry_with_queue_recovery=6,one_Source_retry=1)
    total=sum(wall.values())*3600
    allocations=dict(Source_CPU_contract=16,native12=60,resource20=86,exploration160=360,confirmation360=810,selected_ZIP7=18,
                     one_Source_retry=16,one_CPU_retry_max8cases=36,metadata_seed_audit=32,exports_review=32)
    assert sum(allocations.values())==1466
    inventory={};settlements=[]
    for name,old,keep in [('2026-11-13_d1-native-probe',512,96),('2026-11-12_residual-half',140,64)]:
        paths=[p for p in (ROOT/'experiments'/name).rglob('*') if p.is_file()]
        actual=0
        for p in paths:inventory[str(p.relative_to(ROOT))]=dict(bytes=p.stat().st_size,sha256=sha(p));actual+=p.stat().st_size
        assert actual<keep*MIB
        settlements.append(dict(study=name,old_reserved_MiB=old,proposed_keep_MiB=keep,release_bytes=(old-keep)*MIB,actual_files=len(paths),actual_bytes=actual))
    save('proposed_carry_inventory.json',inventory)
    released=sum(s['release_bytes'] for s in settlements);new=sum(allocations.values())*MIB;global_after=active['global_reserved_bytes']-released+new
    assert global_after<=16*1024**3
    pilot_wall=dict(implementation_Source_seed_freeze=2,Source_CPU_contract=1,native12=3,resource20=3,audit_export=1,admission_queue=1,one_CPU_retry_and_queue_recovery=6,one_Source_retry=1)
    pilot_seconds=sum(pilot_wall.values())*3600
    remaining=(deadline-now).total_seconds()
    common=dict(designed_at=now.isoformat(),original_deadline_utc=deadline.isoformat(),remaining_seconds_at_design=remaining,
                GPU_additional_seconds=0,GPU_prior_seconds='73986.009',GPU_cap_seconds=79200,CPU_service_cap=5,legacy_CPU_reservations=2,new_CPU_concurrency_max=3,
                official_action_seconds=3.0,official_memory_GiB=7.5,official_process_seconds=1800,maximum_job_seconds=16200,
                Source_retries_max=1,CPU_retries_max=1,seed_values_assigned=False,seed_slots=85,seed_full_audit_and_reservation_complete=False,
                source_frozen=False,live_Input_or_slots_checked=False,new_candidate_resource_gate_passed=False,
                deployed_candidate_implemented=False,launch_ready=False,new_POST=0,new_matches=0)
    save('cards.json',cards);save('jobs.json',jobs)
    save('full_pipeline_budget.json',dict(common,status='design_only_not_activated',normal_matches=559,retry_matches_max=8,upper_matches=567,normal_jobs=77,upper_jobs=79,
        allocations_MiB=allocations,proposed_new_reserved_bytes=new,current_active_global_bytes=active['global_reserved_bytes'],proposed_settlements=settlements,
        proposed_released_bytes=released,proposed_global_reserved_bytes=global_after,retention_cap_bytes=16*1024**3,retention_margin_bytes=16*1024**3-global_after,
        pilot_case_cap_bytes=4*MIB,performance_and_ZIP_case_cap_bytes=2*MIB,fixed_noncase_per_job_cap_bytes=2*MIB,
        fresh_resource_must_fit_performance_stricter_cap_1_5x=True,fresh_resource_cannot_truncate_or_drop_evidence=True,
        phase_wall_hours=wall,total_wall_hours=sum(wall.values()),total_wall_seconds=total,deadline_fit=total<=remaining,
        latest_start_utc=(deadline-timedelta(seconds=total)).isoformat(),hypothetical_completion_from_design=(now+timedelta(seconds=total)).isoformat(),
        empirical_resource_reference='experiments/2026-11-12_next-strategy-budget/resource_reference.json',schedules=schedules,
        G1_resource_unmeasured=True,wall_estimate_not_a_service_guarantee=True,pilot_replaces_part_of_full_allocation_not_added_twice=True,settlement_activated=False,
        selected_ZIP7_only_if_candidate_passes=True,R0_fallback_exact_existing_bytes=True,training=0))
    save('pilot_budget.json',dict(common,status='separate_future_pilot_design_only',normal_matches=32,upper_matches=40,normal_jobs=10,upper_jobs=12,
        allocations_MiB=dict(Source_CPU_contract=16,native12=60,resource20=86,Source_retry=16,CPU_retry=36,metadata=32,exports=32,margin=42),
        new_reserved_bytes=320*MIB,global_reserved_without_settlement=active['global_reserved_bytes']+320*MIB,phase_wall_hours=pilot_wall,
        total_wall_seconds=pilot_seconds,total_wall_hours=sum(pilot_wall.values()),deadline_fit=pilot_seconds<=remaining,
        performance_or_adoption_authorized=False,requires_entire_pilot_budget_before_POST=True,
        pilot_completion_does_not_release_exploration_or_confirmation=True,retention_fit=active['global_reserved_bytes']+320*MIB<=16*1024**3))
    save('acceptance.json',dict(status='frozen_design_rule',candidate_count=1,exploration_seed_blocks=20,confirmation_seed_blocks=45,
        opponents=['B26','A25'],colors=['Red','Blue'],baseline='fixed_R0',candidate='G1',statistical_unit='seed; average both colors before difference/SE',
        requirements=['both opponents mean_delta>0 and >=2SE and one-sided paired t p<=0.025 in exploration',
                      'no opponent/color negative2SE in exploration','all same conditions independently satisfied in confirmation',
                      'official limits/error0/full recovery/native gates/actual selected ZIP7'],
        alpha_sweeps_or_posthoc_threshold_selection=False,old_or_resource_or_pilot_samples_pooled=False,
        failed_missing_or_NaN_as_success=False,gate_failure_selects='unchanged_R0',early_success_or_partial_confirmation_adoption=False))
    print(json.dumps(dict(full_hours=sum(wall.values()),pilot_hours=sum(pilot_wall.values()),full_deadline_fit=total<=remaining,pilot_deadline_fit=pilot_seconds<=remaining,
                          retention_proposal=global_after,retention_margin=16*1024**3-global_after,jobs=len(jobs),matches=len(cards),seed_slots=len(seeds))))


if __name__=='__main__':main()
