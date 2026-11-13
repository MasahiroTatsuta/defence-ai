"""確定済みG1資源原票から期限内の探索専用票を生成。stdlibのみ、API/ML/POSTなし。"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NATIVE = ROOT / 'experiments/2026-11-13_g1-native-resource'
SOURCE = ROOT / 'experiments/2026-11-13_g1-source'
ORIGINAL = ROOT / 'experiments/2026-11-13_mission-switch-design'
MIB = 1024 ** 2


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name, data):
    (HERE / name).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def main():
    assert not (HERE / 'completion.json').exists(), '完了済み設計の原票を上書きしない'
    now = datetime.now(timezone.utc)
    completion = read(NATIVE / 'completion.json')
    deadline = datetime.fromisoformat(completion['original_deadline_utc'])
    assert completion['status'] == 'G1_native12_resource20_completed_verified_exported'
    assert completion['errors_in_accepted32'] == 0
    assert all(completion['support'][key] for key in (
        'actual_INTERCEPT', 'self_MWS_observed', 'guard_self_MWS_observed',
        'both_colors_actual_turn_changes', 'strict_performance_2MiB_case_cap_1_5x_supported'))
    pins = {}

    def pin(path):
        pins[str(path.relative_to(ROOT))] = dict(bytes=path.stat().st_size, sha256=sha(path))

    # 対戦結果は資源見積りだけに使用。得点でカード/seed/方式を選ばない。
    for name, digest in completion['verification_receipt_pins'].items():
        assert sha(NATIVE / name) == digest
        pin(NATIVE / name)
    originals = read(NATIVE / 'all_originals_sha256.json')
    assert sha(NATIVE / 'all_originals_sha256.json') == completion['all_originals_SHA256']
    for name, entry in originals.items():
        path = ROOT / name
        assert path.stat().st_size == entry['bytes'] and sha(path) == entry['sha256'], name
    for path in [NATIVE / 'completion.json', NATIVE / 'case_summary.json',
                 NATIVE / 'all_originals_sha256.json', NATIVE / 'source_manifest.json',
                 NATIVE / 'external_retention_additions.json', SOURCE / 'cards.json',
                 SOURCE / 'prepared_jobs.json', ORIGINAL / 'acceptance.json',
                 ORIGINAL / 'full_pipeline_budget.json']:
        pin(path)

    rows = read(NATIVE / 'case_summary.json')
    resource = [x for x in rows if x['card']['phase'] == 'resource'
                and x['card']['opponent'] in ('B26', 'A25')]
    expected = {(o, c, a) for o in ('B26', 'A25') for c in ('Red', 'Blue') for a in ('R0', 'G1')}
    assert len(resource) == 8
    assert {(x['card']['opponent'], x['card']['color'], x['card']['variant']) for x in resource} == expected
    conditions = []
    for row in resource:
        directory = ROOT / row['case_path']
        metric = read(directory / 'metrics.json')
        for name in ('card.json', 'timing.json', 'metrics.json'):
            pin(directory / name)
        conditions.append(dict(
            opponent=row['card']['opponent'], color=row['card']['color'], variant=row['card']['variant'],
            resource_card_id=row['card']['card_id'], source=row['source'],
            all_case_seconds=row['case_seconds'], worker_wall_seconds=metric['case_wall_seconds'],
            max_action_seconds=max(t for values in metric['team_action_seconds'].values() for t in values),
            max_creation_plus_first_action=max(metric['creation_plus_first_action'].values()),
            peak_rss_bytes=metric['peak_rss_bytes'],
            case_bytes=row['case_bytes']))

    overhead = []
    for path in sorted((NATIVE / 'accepted').glob('*.json')):
        report = read(path)
        # error jobから確定したprefixには、終了済みNotebookとしての固定費を推定しない。
        if not report.get('notebook_wall_seconds') or not report.get('case_seconds'):
            continue
        out = Path(report['output_root'])
        attempt = out.parents[3]
        execution = out.parents[2] / 'execution.json'
        started = datetime.fromisoformat(read(execution)['started_utc'])
        finished = datetime.fromisoformat(report['at'])
        total_bytes = sum(p.stat().st_size for p in attempt.rglob('*') if p.is_file())
        overhead.append(dict(
            job_id=report['job_id'], accepted_path=str(path.relative_to(ROOT)),
            execution_path=str(execution.relative_to(ROOT)),
            setup_seconds=report['notebook_wall_seconds'] - sum(report['case_seconds']),
            external_seconds=(finished - started).total_seconds() - report['notebook_wall_seconds'],
            fixed_all_host_and_API_bytes=total_bytes - sum(report['case_bytes'])))
        pin(path)
        pin(execution)
    assert len(overhead) == 9 and all(x['setup_seconds'] >= 0 for x in overhead)
    setup = max(x['setup_seconds'] for x in overhead)
    external = max(x['external_seconds'] for x in overhead)
    fixed = max(x['fixed_all_host_and_API_bytes'] for x in overhead)
    factor = 1.5
    case_sum = sum(x['all_case_seconds'] for x in conditions)
    notebook = factor * (case_sum + setup)
    service = factor * (case_sum + setup + external)
    noncase = factor * (setup + sum(x['all_case_seconds'] - x['worker_wall_seconds'] for x in conditions))
    byte_prediction = math.ceil(factor * (sum(x['case_bytes'] for x in conditions) + fixed))
    assert max(x['case_bytes'] for x in conditions) * factor <= 2 * MIB
    assert fixed * factor <= 2 * MIB and byte_prediction <= 18 * MIB
    assert max(x['all_case_seconds'] for x in conditions) * factor <= 1800
    assert max(x['max_action_seconds'] for x in conditions) * factor <= 3
    assert max(x['max_creation_plus_first_action'] for x in conditions) * factor <= 3
    assert max(x['peak_rss_bytes'] for x in conditions) * factor <= 7.5 * 1024 ** 3
    assert noncase <= 1800 and notebook + 60 <= 4800 and service <= 5400
    save('resource_projection.json', dict(
        status='verified_resource_only_no_strength_claim', factor=factor,
        conditions=conditions, successful_notebook_overhead=overhead,
        setup_max_seconds=setup, external_max_seconds=external, fixed_max_bytes=fixed,
        case_sum_seconds=case_sum, predicted_notebook_seconds=notebook,
        predicted_POST_through_host_audit_seconds=service,
        predicted_noncase_seconds=noncase, predicted_job_bytes=byte_prediction,
        predicted_max_case_bytes=math.ceil(factor * max(x['case_bytes'] for x in conditions)),
        predicted_max_action_seconds=factor * max(x['max_action_seconds'] for x in conditions),
        predicted_max_creation_plus_first_action=factor * max(x['max_creation_plus_first_action'] for x in conditions),
        predicted_max_rss_bytes=math.ceil(factor * max(x['peak_rss_bytes'] for x in conditions)),
        conservative_520_case_work_floor_seconds=factor * case_sum * 65 / 3,
        exploration_first_job_serial_then_three_lanes_waves=1 + math.ceil(19 / 3),
        exploration_projected_seconds=8 * service,
        confirmation_projected_seconds=15 * service,
        all_originals_rehashed=len(originals), all_original_bytes=sum(x['bytes'] for x in originals.values()),
        scores_used_for_planning=False, wall_time_is_service_guarantee=False))

    all_cards = read(SOURCE / 'cards.json')
    cards = [x for x in all_cards if x['phase'] == 'exploration']
    assert len(cards) == 160 and len({x['seed'] for x in cards}) == 20
    lookup = {x['card_id']: x for x in cards}
    jobs = []
    for old in read(SOURCE / 'prepared_jobs.json')['jobs']:
        if old['phase'] != 'exploration':
            continue
        jobs.append(dict(
            id=old['id'], phase='exploration', cards=old['cards'],
            requires=['G1_native_resource_completion_verified'] if not jobs else ['exploration_0'],
            session_seconds=4800, reserved_service_seconds=5400,
            all_raw_cap_bytes=18 * MIB, case_cap_bytes=2 * MIB,
            fixed_all_host_and_API_cap_bytes=2 * MIB,
            noncase_seconds_cap=1800, official_process_seconds_cap=1800,
            replay_seconds_each=600))
        assert all(name in lookup for name in old['cards'])
    assert len(jobs) == 20 and all(len(x['cards']) == 8 for x in jobs)
    save('cards.json', cards)
    save('jobs.json', jobs)
    # 旧採否条件を一字一句保存し、今回の探索だけで採用しない。
    (HERE / 'acceptance_original.json').write_bytes((ORIGINAL / 'acceptance.json').read_bytes())
    binding = read(NATIVE / 'seed_binding.json')
    save('seed_carry.json', dict(
        status='reuse_existing_G1_reservation_for_identical_cards_not_a_new_audit',
        parent_binding_path=str((NATIVE / 'seed_binding.json').relative_to(ROOT)),
        parent_binding_sha256=sha(NATIVE / 'seed_binding.json'),
        reserved_ranges=binding['reserved_ranges'], used_pilot_slots=13,
        exploration_slots=20, confirmation_slots=45, actual_G1_ZIP_slots=7,
        confirmation_and_G1_ZIP_remain_reserved_and_unreleased=True,
        new_seed_values=0, seed_closure_before_POST_required=True))

    prior = completion['global_reserved_bytes']
    active = prior + 8 * MIB
    save('analysis_budget.json', dict(
        status='active_design_only_8MiB', at=now.isoformat(),
        prior_global_reserved_bytes=prior, additional_bytes=8 * MIB,
        global_reserved_bytes=active, cap_bytes=16 * 1024 ** 3,
        new_GPU_seconds=0, new_matches=0, new_POST=0,
        previous_budgets_changed=False, performance_allocation_activated=False))
    allocations = dict(exploration_20_jobs=360, failure_recovery_only_no_retry=36,
                       metadata_seed_closure_and_runtime_evidence=20, final_review_and_R0_export=32)
    phases = dict(preparation_and_freeze=3600, exploration_eight_service_waves=43200,
                  shared_additional_admission_queue=7200, abnormal_full_recovery=1800,
                  final_independent_audit=3600, final_export=1800)
    total_seconds = sum(phases.values())
    projected_global = active + sum(allocations.values()) * MIB
    latest = deadline - timedelta(seconds=total_seconds)
    assert total_seconds == 17 * 3600 and projected_global <= 16 * 1024 ** 3
    save('full_pipeline_budget.json', dict(
        status='exploration_and_unchanged_R0_export_design_not_execution_release', designed_at=now.isoformat(),
        original_deadline_utc=deadline.isoformat(), latest_workflow_start_utc=latest.isoformat(),
        latest_first_POST_after_full_preparation_utc=(latest + timedelta(hours=1)).isoformat(),
        remaining_seconds_at_design=(deadline - now).total_seconds(),
        phase_wall_seconds=phases, total_wall_seconds=total_seconds, total_wall_hours=17,
        deadline_fit_at_design=now <= latest, remaining_slack_seconds=(latest - now).total_seconds(),
        current_active_global_bytes=active, proposed_allocations_MiB=allocations,
        proposed_new_bytes=sum(allocations.values()) * MIB,
        proposed_global_reserved_bytes=projected_global, cap_bytes=16 * 1024 ** 3,
        proposed_retention_margin_bytes=16 * 1024 ** 3 - projected_global,
        settlement_of_previous_allocations=False, performance_allocation_activated=False,
        original_full_67h_plan_activated=False,
        normal_new_matches=160, normal_new_POST_max=20, normal_new_Source_POST=0,
        Source_retry_jobs_used=1, Source_retry_jobs_remaining=0,
        CPU_retry_jobs_used=1, CPU_retry_jobs_remaining=0, new_retry_matches=0,
        no_response_300s_action='retain originals and lock; no budget for reupload; stop new launches and recover before R0 export',
        GPU_prior_seconds='73986.009', GPU_cap_seconds=79200, new_GPU_seconds=0, learning=0,
        CPU_service_cap=5, legacy_CPU_reservations=2, new_CPU_concurrency_max=3,
        official_action_seconds=3.0, official_memory_GiB=7.5, official_process_seconds=1800,
        max_notebook_session_seconds=4800, per_job_service_reservation_seconds=5400,
        first8_full_recovery_before_remaining=True, fixed_N_and_sampling_unchanged=True,
        branch_on_exploration_fail='unchanged_R0',
        branch_on_exploration_pass='promising_but_unconfirmed; unchanged_R0',
        branch_on_error_or_time_capacity_exhaustion='stop_launches_recover_and_export_unchanged_R0; incomplete_not_accepted',
        confirmation360_released=False, actual_G1_ZIP7_released=False, G1_adoption_released=False,
        existing_R0_ZIP7_can_only_be_inherited_after_same_bytes_and_original_audit=True,
        launch_ready=False, current_POST=0, current_new_matches=0,
        unresolved_before_launch=[
            'new frozen exploration Notebook/recorder/independent statistics/recovery controller binding',
            'seed changed-file closure and all exact cards/Source655/opponent hashes rechecked',
            'fresh live Input/wheel metadata and CPU slots/quota observations before each POST',
            'current remaining time and retention checked twice around preflight; first8 full recovery gate',
            'R0 previous actual ZIP7 raw and same bytes reaudited before final export'],
        not_a_service_admission_guarantee=True))
    save('evidence_pins.json', pins)
    print(json.dumps(dict(design_seconds=total_seconds, projected_global_bytes=projected_global,
                          latest_workflow_start_utc=latest.isoformat(), launch_ready=False)))


if __name__ == '__main__':
    main()
