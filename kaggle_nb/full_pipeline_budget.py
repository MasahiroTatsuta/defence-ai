"""O1の計測診断→対照学習→3者評価→ZIPまでを一括予約する純粋な資源計算。"""
import heapq
import math

GIB = 1024**3
MIB = 1024**2
ARMS = ("R0", "Ctrain", "O1")


def makespan(durations, parallel=5):
    """各段階の最初の完全な3者を全回収してから後続を最大5並列へ解放。"""
    if not durations:
        return 0.0
    slots = [0.0] * parallel
    heapq.heapify(slots)
    for value in durations[1:]:
        heapq.heappush(slots, heapq.heappop(slots) + value)
    return durations[0] + max(slots)


def plan_three_arm_jobs(old_jobs, bounds, fixed_bytes):
    """旧2者520性能カードの条件/件数を3者化する。旧seedは割り当てず番号slotにする。"""
    jobs = []
    for phase in ("exploration", "confirmation"):
        for stage in ("main", "guard"):
            groups = [g for j in old_jobs if j["phase"] == phase and j["stage"] == stage for g in j["groups"]]
            seed_values = sorted({g[0]["seed"] for g in groups})
            for g in groups:
                if len(g) != 2 or any(g[0][k] != g[1][k] for k in ("seed", "opponent", "color")):
                    raise ValueError("旧条件の完全な2者組が必要")
            templates = [dict(seed_slot=seed_values.index(g[0]["seed"]), opponent=g[0]["opponent"],
                              color=g[0]["color"], variants=list(ARMS)) for g in groups]
            batches = [templates[:1]] + [templates[i:i+4] for i in range(1, len(templates), 4)]
            for index, batch in enumerate(batches, 1):
                case_bytes = sum(3 * bounds[g["opponent"] + ":" + g["color"]]["case_bound_bytes"] for g in batch)
                seconds = 900 + sum(3 * bounds[g["opponent"] + ":" + g["color"]]["case_bound_seconds"] for g in batch)
                jobs.append(dict(id=f"{phase}_{stage}_{index:03d}", phase=phase, stage=stage, groups=batch,
                                 matches=3 * len(batch), case_bytes=case_bytes, fixed_bytes=fixed_bytes,
                                 all_raw_reserved_bytes=case_bytes + fixed_bytes, forecast_seconds=seconds))
    if sum(j["matches"] for j in jobs) != 780:
        raise ValueError("520性能条件の3者化780戦にならない")
    return jobs


def full_budget(baseline_bytes, jobs, *, free_bytes, own_metadata_cap=64*MIB,
                retention_cap_bytes=5*GIB, cap_approval=None):
    """COWの物理削減や未実測Input参照の削減分を差し引かない保守計算。"""
    if type(baseline_bytes) is not int or baseline_bytes < 0:
        raise ValueError("現存論理bytesが必要")
    if type(retention_cap_bytes) is not int or retention_cap_bytes <= 0:
        raise ValueError("保持上限は正の整数bytesが必要")
    cap_increase_approved = False
    if retention_cap_bytes > 5*GIB:
        if not isinstance(cap_approval, dict) or not (
            cap_approval.get("schema") == "o1-retention-cap-approval-v1"
            and cap_approval.get("scope") == "2026-10-27_o1-study"
            and cap_approval.get("approved") is True
            and type(cap_approval.get("cap_bytes")) is int
            and cap_approval["cap_bytes"] == retention_cap_bytes
        ):
            raise ValueError("5GiBを超える上限には対象O1研究の承認記録が必要")
        cap_increase_approved = True
    components = dict(
        existing_study_and_submission_logical_bytes=baseline_bytes,
        new_inventory_and_protocol_metadata=own_metadata_cap,
        native_measurement_and_resource_diagnostics=512*MIB,
        gpu_smoke_and_two_three_hour_training_arms=GIB,
        cpu_exploration_three_arms=sum(j["all_raw_reserved_bytes"] for j in jobs if j["phase"] == "exploration"),
        cpu_independent_confirmation_three_arms=sum(j["all_raw_reserved_bytes"] for j in jobs if j["phase"] == "confirmation"),
        two_candidate_input_zips=128*MIB,
        final_selected_zip_cpu_offline_seven=128*MIB,
        final_two_zip_copies=128*MIB,
        cpu_failure_and_nonresponse_retry_pool=128*MIB,
        gpu_failure_and_nonresponse_retry_pool=GIB,
    )
    total = sum(components.values())
    proposed = math.ceil(total/GIB) * GIB
    phases = {phase: sum(makespan([j["forecast_seconds"] for j in jobs if j["phase"] == phase and j["stage"] == stage])
                        for stage in ("main", "guard"))/3600 for phase in ("exploration", "confirmation")}
    new_bytes = total-baseline_bytes
    free_after = free_bytes-new_bytes
    return dict(
        status="full_plan_fits_current_cap" if total <= retention_cap_bytes else "full_plan_exceeds_current_cap",
        current_cap_bytes=retention_cap_bytes, total_reserved_bytes=total, total_reserved_gib=total/GIB,
        current_cap_excess_bytes=max(0, total-retention_cap_bytes), components=components,
        proposed_cap_bytes=proposed, proposed_cap_gib=proposed/GIB,
        proposed_cap_is_approved=cap_increase_approved and proposed <= retention_cap_bytes,
        proposed_margin_bytes=proposed-total,
        retained_logical_bytes_used=True, cow_saving_deducted=False, shared_input_saving_deducted=False,
        stages=phases, exploration_cap_hours=24, confirmation_cap_hours=48,
        stage_forecasts_fit=phases["exploration"] <= 24 and phases["confirmation"] <= 48,
        max_matches_per_cpu_job=max(j["matches"] for j in jobs), max_cpu_parallel=5,
        cpu_notebook_max_reserved_seconds=12*1800+2700+300+600,
        gpu_total_all_attempts_cap_seconds=8*3600, per_training_arm_seconds=10800,
        gpu_available_quota_live_checked=False,
        new_bytes_reserved=new_bytes, current_local_free_bytes=free_bytes,
        projected_local_free_bytes_after_all_new_data=free_after,
        local_free_reserve_bytes=10*GIB, local_recovery_scratch_reserved_bytes=2*GIB,
        local_free_and_recovery_space_fit=free_after >= 12*GIB,
        launch_ready=False, seeds_assigned=False,
    )
