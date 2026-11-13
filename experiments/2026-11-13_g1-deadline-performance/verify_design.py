"""生成器をimportせず、原票・Decimal式・固定カード・予算・期限を別計算で照合。"""
import ast
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MIB = 1024 ** 2


def read(path):
    return json.loads(path.read_bytes())


def dec(value):
    return Decimal(str(value))


def main():
    b = read(HERE / 'full_pipeline_budget.json')
    p = read(HERE / 'resource_projection.json')
    pins = read(HERE / 'evidence_pins.json')
    for name, entry in pins.items():
        path = ROOT / name
        assert path.stat().st_size == entry['bytes']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry['sha256'], name
    # 元summaryをraw timing/card/実ディレクトリサイズに戻って照合する。
    native = ROOT / 'experiments/2026-11-13_g1-native-resource'
    resource = [x for x in read(native / 'case_summary.json') if x['card']['phase'] == 'resource'
                and x['card']['opponent'] in ('B26', 'A25')]
    for row in resource:
        directory = ROOT / row['case_path']
        assert read(directory / 'card.json') == row['card']
        assert read(directory / 'timing.json')['all_case_seconds'] == row['case_seconds']
        assert sum(x.stat().st_size for x in directory.rglob('*') if x.is_file()) == row['case_bytes']
    total_case = sum((dec(x['case_seconds']) for x in resource), Decimal(0))
    setup = max(dec(x['setup_seconds']) for x in p['successful_notebook_overhead'])
    external = max(dec(x['external_seconds']) for x in p['successful_notebook_overhead'])
    one_job = Decimal('1.5') * (total_case + setup + external)
    assert abs(one_job - dec(p['predicted_POST_through_host_audit_seconds'])) < Decimal('1e-9')
    assert one_job <= 5400 and (total_case + setup) * Decimal('1.5') + 60 <= 4800
    assert p['predicted_max_action_seconds'] <= 3 and p['predicted_max_creation_plus_first_action'] <= 3
    assert p['predicted_max_rss_bytes'] <= 7.5 * 1024 ** 3
    lower_projection = total_case * Decimal('1.5') * 65 / 3
    at = datetime.fromisoformat(b['designed_at'])
    end = datetime.fromisoformat(b['original_deadline_utc'])
    assert lower_projection > dec((end - at).total_seconds())
    # 再試行消費は完了票の実行一覧と資源retry確定票へbindする。
    assert read(native / 'accepted/resource_tail_retry.json')['verified_matches'] == 4
    assert b['CPU_retry_jobs_used'] == b['Source_retry_jobs_used'] == 1
    assert b['CPU_retry_jobs_remaining'] == b['Source_retry_jobs_remaining'] == b['new_retry_matches'] == 0
    cards = read(HERE / 'cards.json')
    jobs = read(HERE / 'jobs.json')
    parent = ROOT / 'experiments/2026-11-13_g1-source/cards.json'
    assert cards == [x for x in read(parent) if x['phase'] == 'exploration']
    assert len(cards) == 160 and len(jobs) == 20
    assert Counter(n for j in jobs for n in j['cards']) == Counter(x['card_id'] for x in cards)
    expected = {(o, c, a) for o in ('B26', 'A25') for c in ('Red', 'Blue') for a in ('R0', 'G1')}
    seeds = {x['seed'] for x in cards}
    assert len(seeds) == 20
    for seed in seeds:
        assert {(x['opponent'], x['color'], x['variant']) for x in cards if x['seed'] == seed} == expected
    assert all(j['requires'] == ['exploration_0'] for j in jobs[1:])
    assert jobs[0]['requires'] == ['G1_native_resource_completion_verified']
    assert all(j['session_seconds'] == 4800 and j['all_raw_cap_bytes'] == 18 * MIB for j in jobs)
    carry = read(HERE / 'seed_carry.json')
    binding = read(ROOT / carry['parent_binding_path'])
    assert carry['reserved_ranges'] == binding['reserved_ranges']
    assert seeds == set(carry['reserved_ranges']['exploration'])
    assert not seeds & set(carry['reserved_ranges']['confirmation'])
    original_acceptance = ROOT / 'experiments/2026-11-13_mission-switch-design/acceptance.json'
    assert (HERE / 'acceptance_original.json').read_bytes() == original_acceptance.read_bytes()
    a = read(HERE / 'analysis_budget.json')
    assert a['global_reserved_bytes'] == a['prior_global_reserved_bytes'] + 8 * MIB == 16479458033
    assert sum(b['proposed_allocations_MiB'].values()) == 448
    assert b['proposed_global_reserved_bytes'] == a['global_reserved_bytes'] + 448 * MIB == 16949220081
    assert b['cap_bytes'] - b['proposed_global_reserved_bytes'] == b['proposed_retention_margin_bytes'] == 230649103
    assert sum(j['all_raw_cap_bytes'] for j in jobs) == 360 * MIB
    assert sum(b['phase_wall_seconds'].values()) == 61200 == b['total_wall_seconds']
    assert b['phase_wall_seconds']['exploration_eight_service_waves'] == (1 + (19 + 2) // 3) * 5400
    assert end - timedelta(seconds=61200) == datetime.fromisoformat(b['latest_workflow_start_utc'])
    assert b['official_action_seconds'] == 3 and b['official_memory_GiB'] == 7.5
    assert b['new_GPU_seconds'] == b['learning'] == b['current_POST'] == 0
    assert not any(b[k] for k in ('launch_ready', 'performance_allocation_activated', 'G1_adoption_released',
                                 'confirmation360_released', 'actual_G1_ZIP7_released'))
    assert b['CPU_service_cap'] == b['legacy_CPU_reservations'] + b['new_CPU_concurrency_max'] == 5
    for path in HERE.glob('*.py'):
        ast.parse(path.read_text(), filename=str(path), feature_version=(3, 10))
    result = dict(status='passed', checked_utc=datetime.now(timezone.utc).isoformat(),
                  evidence_files_rehashed=len(pins), cards=160, jobs=20, seed_blocks=20,
                  old_acceptance_exact_bytes=True, additional_retries=0,
                  all_originals_rechecked_in_build=p['all_originals_rehashed'],
                  resource_raw_timing_sizes_rechecked=8, full_adoption_projection_exceeds_deadline=True,
                  redesigned_hours=17, proposed_retention_margin_bytes=230649103,
                  launch_released=False, new_POST=0, local_ML_or_native_imports=0)
    (HERE / 'independent_check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
