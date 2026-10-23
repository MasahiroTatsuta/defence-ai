"""14診断の実量でR520将来予測を保守更新。採否/実行解放はしない。"""
import heapq
import math
from pathlib import Path
from common import HERE,ROOT,read,save,sha


def makespan(values):
    if not values:return 0.
    lanes=[0.]*5;heapq.heapify(lanes)
    for value in values[1:]:heapq.heappush(lanes,heapq.heappop(lanes)+value)
    return values[0]+max(lanes)  # 各段階の初回全回収後だけ後続5本。


def output_artifact_bytes(root):
    """API原本に加えPOST/SSE/preflight/保存Notebook等。作業用source/Git/cacheを除く。"""
    root=Path(root)
    return sum(p.stat().st_size for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts
               and p.relative_to(root).parts[0]!='implementation' and not (p.parent==root and p.suffix=='.py'))


def main():
    done=read(HERE/'completion.json');assert done['total_verified_matches']==14
    design=ROOT/'experiments/2026-10-23_range-position-design'
    old=read(design/'measured_resources.json');probe=read(design/'lossless_compression_probe.json')
    old_case={r['condition']:r['lossless_recompressed_match_bytes'] for r in probe['conditions']}
    first=read(ROOT/'experiments/2026-10-23_rcap-first-cpu/resources.json')
    cases=first['cases']+done['cases'];normal=[r for r in cases if r['card']['measurement']=='baseline']
    observed={};wall={}
    for case in normal:
        card=case['card'];key=card['opponent']+':'+card['color']
        observed[key]=max(observed.get(key,0),case['case_files_bytes'])
        if case.get('parent_process_wall_seconds') is not None:wall[key]=max(wall.get(key,0),case['parent_process_wall_seconds'])
    # 新runnerではAPI/実装/設定関数証明/親wallも容量へ含める。
    fixed=[];fixed_api=[]
    for attempt in done['attempts']:
        if not attempt['canonical']:continue
        owned=[r for r in done['cases'] if r['card']['job_id']==attempt['job_id']]
        case_bytes=sum(r['case_files_bytes'] for r in owned)
        fixed_api.append(attempt['raw_bytes']-case_bytes)
        fixed.append(output_artifact_bytes(HERE/attempt['attempt'])-case_bytes)
    shared=max([old['max_job_fixed_and_api_bytes']]+fixed)
    fixed_bound=math.ceil(shared*1.5)+2*1024**2
    bounds={}
    for op in ('B26','H4','C0','A25','BenchMark'):
        for color in ('Red','Blue'):
            key=op+':'+color
            old_bytes=max(old_case[a+':'+key] for a in ('C0','R0'))
            old_seconds=max(old['condition_metrics'][a+':'+key]['max_seconds'] for a in ('C0','R0'))
            bounds[key]=dict(case_bound_bytes=math.ceil(max(old_bytes,observed.get(key,0))*1.5),
                case_bound_seconds=max(old_seconds,wall.get(key,0))*1.5,old_sample_max_bytes=old_bytes,new_native_case_max_bytes=observed.get(key),
                old_max_parent_seconds=old_seconds,new_native_max_parent_seconds=wall.get(key),Rcap_native_measured=key in observed)
    stages=[];jobs=read(design/'jobs.json')
    for phase in ('exploration','confirmation'):
        for stage in ('main','guard'):
            rows=[]
            for job in [j for j in jobs if (j['route'],j['phase'],j['stage'])==('R',phase,stage)]:
                cards=[c for group in job['groups'] for c in group]
                rows.append(dict(job_id=job['id'],cards=len(cards),all_raw_bound_bytes=fixed_bound+sum(bounds[c['opponent']+':'+c['color']]['case_bound_bytes'] for c in cards),
                    forecast_seconds=900+sum(bounds[c['opponent']+':'+c['color']]['case_bound_seconds'] for c in cards)))
            stages.append(dict(phase=phase,stage=stage,jobs=rows,forecast_bytes=sum(r['all_raw_bound_bytes'] for r in rows),forecast_hours=makespan([r['forecast_seconds'] for r in rows])/3600))
    performance=sum(s['forecast_bytes'] for s in stages)
    assert sum(len(s['jobs']) for s in stages)==49 and sum(j['cards'] for s in stages for j in s['jobs'])==520
    original=read(design/'budget_report.json')['recommended_scenarios']['R'];assert performance>=original['performance_raw_bytes']
    new_outputs=output_artifact_bytes(HERE)
    protocol_extra=max(0,new_outputs-done['new_retained_with_inventories_bytes'])
    first_root=ROOT/'experiments/2026-10-23_rcap-first-cpu'
    first_done=read(first_root/'completion.json')
    first_protocol_extra=max(0,output_artifact_bytes(first_root)-first_done['retained_with_inventories_bytes'])
    # この後に作る資源票/結果/最終受渡し票の保守余白。既存データは削除しない。
    derived_allowance=2*1024**2
    retained_with_protocol=done['all_retained_bytes']+protocol_extra+first_protocol_extra+derived_allowance
    total=retained_with_protocol+performance+2*128*1024**2
    exploration=sum(s['forecast_hours'] for s in stages if s['phase']=='exploration');confirmation=sum(s['forecast_hours'] for s in stages if s['phase']=='confirmation')
    capacity=total<=done['cap_bytes'];time_fits=exploration<=24 and confirmation<=48
    save(HERE/'resource_gate_final.json',dict(status='capacity_time_forecast_passed_guard_pilots_pending' if capacity and time_fits else 'full_520_forecast_gate_failed',completion_sha256=sha(HERE/'completion.json'),
        original_performance_forecast_bytes=original['performance_raw_bytes'],updated_performance_forecast_bytes=performance,old_forecast_never_lowered=True,
        retained_actual_bytes=done['all_retained_bytes'],new_stage_output_artifacts_bytes=new_outputs,new_stage_protocol_extra_bytes=protocol_extra,
        initial_stage_protocol_extra_bytes=first_protocol_extra,derived_receipts_allowance_bytes=derived_allowance,retained_with_protocol_and_allowance_bytes=retained_with_protocol,
        retention_scope='prior agreed API originals/inventories/ZIP baseline plus initial/current stage POST/SSE/preflight/saved-code provenance; working source/Git excluded',
        final_zip_reserved_bytes=128*1024**2,retry_reserved_bytes=128*1024**2,total_with_updated_future_bytes=total,
        cap_bytes=done['cap_bytes'],fits_capacity=capacity,exploration_forecast_hours=exploration,confirmation_forecast_hours=confirmation,fits_stage_time_forecasts=time_fits,
        prior_fixed_and_api_max_bytes=old['max_job_fixed_and_api_bytes'],new_fixed_and_api_max_bytes=max(fixed_api),new_fixed_with_protocol_max_bytes=max(fixed),fixed_per_job_bound_bytes=fixed_bound,
        all_bounds_multiplier=1.5,case_bounds=bounds,stages=stages,performance_card_count=sum(j['cards'] for s in stages for j in s['jobs']),
        unknown_Rcap_guard_conditions=[k for k,v in bounds.items() if not v['Rcap_native_measured']],
        normal_measurements_used_for_forecast=len(normal),detailed_measurement_excluded=True,full_520_released=False,performance_started=False,
        required_next='fixed-card guard pilots and exact source/output leases with all-raw first recovery gates before full performance release',
        queue_and_retries_not_bounded_by_time_forecast=True,diagnostic_scores_used_for_resource_or_adoption_gate=False))
    print(dict(performance_bytes=performance,total_retained_forecast_bytes=total,fits_capacity=capacity,exploration_hours=exploration,confirmation_hours=confirmation,full_520_released=False))


if __name__=='__main__':main()
