"""New research reservation, preserving every old ledger and original. No API/POST."""
from datetime import datetime, timezone
from decimal import Decimal
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MIB = 1024 ** 2
DEADLINE = '2026-11-14T02:57:41.860551+00:00'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(MIB), b''):
            h.update(block)
    return h.hexdigest()


def save(name, value):
    dest = HERE / name
    assert not dest.exists(), 'immutable preparation exists: ' + name
    dest.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def main():
    now = datetime.now(timezone.utc)
    assert now < datetime.fromisoformat(DEADLINE)
    old = ROOT / 'experiments/2026-11-06_v120-resource-performance'
    design = ROOT / 'experiments/2026-11-05_v120-performance-design'
    budget_path = design / 'full_pipeline_budget.json'
    parent = json.loads(budget_path.read_bytes())
    assert json.loads((old / 'selection_freeze.json').read_bytes())['status'] == 'keep_R0'
    attempts = [r for r in (old / 'runs').iterdir() if r.is_dir() and (r / 'job.json').exists()
                and json.loads((r / 'job.json').read_bytes())['phase'] == 'exploration']
    assert len(attempts) == 28 and all((r / 'completion.json').exists() for r in attempts)
    inventory = {str(p.relative_to(ROOT)): {'bytes': p.stat().st_size, 'sha256': sha(p)}
                 for run in attempts for p in run.rglob('*') if p.is_file()}
    retained = sum(p['bytes'] for p in inventory.values())
    assert retained == 439076236 and retained < 448 * MIB
    record = HERE / 'prior_exploration_inventory.json.gz'
    assert not record.exists()
    record.write_bytes(gzip.compress(json.dumps(inventory, sort_keys=True).encode(), mtime=0))
    allocation = dict(native_12=102, resource_20=84, exploration_160=668, confirmation_360=1502,
                      training_all_raw=256, private_source_all_raw=16, metadata=32, additional_retry=102)
    assert sum(allocation.values()) == 2762
    total = parent['total_reserved_bytes'] - 988 * MIB - 2222 * MIB + 448 * MIB + sum(allocation.values()) * MIB
    assert total == 17152643825 and total <= 16 * 1024 ** 3
    gpu = dict(smoke_lease_seconds=2400, main_lease_seconds=10200,
               main_actual_training_seconds=7200, verification_retry_seconds=1800)
    reserved_gpu = gpu['smoke_lease_seconds'] + gpu['main_lease_seconds'] + gpu['verification_retry_seconds']
    carried = Decimal('64219.225')
    assert carried + reserved_gpu <= 79200
    save('budget.json', dict(status='allocated_within_existing_caps_not_launch_permission', at=now.isoformat(),
        parent_budget_sha256=sha(budget_path), prior_selection_sha256=sha(old/'selection_freeze.json'),
        prior_exploration_actual_bytes=retained, prior_exploration_files=len(inventory),
        prior_exploration_inventory_sha256=sha(record), prior_exploration_new_reserved_bytes=448*MIB,
        prior_exploration_headroom_bytes=448*MIB-retained,
        reallocated_old_unstarted_confirmation_bytes=2222*MIB,
        new_components_bytes={k:v*MIB for k,v in allocation.items()},
        total_reserved_bytes=total, cap_bytes=16*1024**3, old_originals_and_ledgers_unchanged=True,
        existing_ZIP7_reserved_bytes=30*MIB, existing_two_ZIP_copies_reserved_bytes=16*MIB,
        existing_retry_pool_bytes=128*MIB, existing_retry_consumed_bytes=34905516,
        gpu=gpu, GPU_carried_seconds=str(carried), GPU_new_reserved_seconds=reserved_gpu,
        GPU_total_reserved_seconds=str(carried+reserved_gpu), GPU_cap_seconds=79200,
        GPU_remaining_unreserved_seconds=str(Decimal(79200)-carried-reserved_gpu),
        duplicate_main_retry_reserved=False, performance_launch_requires_new_resource_reforecast=True,
        cpu_service_max=5, cpu_legacy_reserved=2, cpu_new_max=3, gpu_service_max=2))
    save('clock.json', dict(deadline_utc=DEADLINE, prepared_utc=now.isoformat(),
                           inherited_192h_not_reset=True, remaining_at_prepare_seconds=(datetime.fromisoformat(DEADLINE)-now).total_seconds()))
    save('authorization.json', dict(status='authorized_research_subject_to_gates',
        user_request='状況切り替えの最適化アルゴリズムの同定・学習・残り数日で成果物まで',
        scope=['private Source', 'CPU native qualification', 'GPU smoke and main',
               'resource20', 'fixed candidate exploration160', 'gated independent confirmation360', 'selected actual ZIP7', 'research artifacts'],
        competition_submission=False, model_parallelism=False, quota_wait_at_remaining_percent=20,
        existing_GPU_22h_retention_16GiB_deadline_preserved=True, launch_ready=False))
    ranges = dict(adapter_initialization=[27909000], training_smoke=list(range(27910000,27910008)),
                  native=[27911000,27911001], resource=list(range(27911100,27911110)),
                  training_main=list(range(27912000,27914048)), exploration=list(range(27915000,27915020)),
                  confirmation=list(range(27916000,27916045)), selected_ZIP=list(range(27917000,27917007)))
    assert len({s for values in ranges.values() for s in values}) == sum(map(len,ranges.values()))
    save('seed_candidates.json', dict(status='proposed_not_yet_audited_or_reserved', ranges=ranges))
    save('protocol.json', dict(status='frozen_design_native_and_source_pending', candidate_count=1,
        base='R0', base_model_sha256='c4bf2f5d791814fd50f697bad49e3bee3588fcfd690ae33cfa547533d6de6b14',
        method='frozen_R0_context_gated_bounded_logit_residual', experts=3, width=32, logit_delta_bound=0.5,
        modified_actions=['turn','pitch','shotInterval','shotThreshold'], target_unchanged=True,
        learning_rate=0.0001, teacher='unchanged_Ctrain_win_loss_and_dense_return',
        training_opponent_schedule='Pmix_25percent_H4_25percent_C0_50percent_B26',
        training_seconds=7200, checkpoint='last_complete_checkpoint_at_normal_training_shutdown',
        minimum_main_completed_matches=16, minimum_main_updates=1000,
        exploration_seed_units_each_opponent=20, confirmation_seed_units_each_opponent=45,
        opponents=['B26','A25'], arms=['R0','SwitchResidual'], colors=['Red','Blue'],
        gate=dict(unit='same_seed_Red_Blue_mean', all_opponents_required=True,
                  min_improvement_SE=2, one_sided_student_p_max=0.025,
                  reject_any_color_negative_at_least_2SE=True),
        independently_confirm_same_candidate=True, no_pooling_old_or_cross_phase=True,
        failed_candidate_fallback='R0', old_240_is_diagnostic_only=True,
        untested_model_classes=['all_global_optima','other_training_seeds','unseen_opponent_population']))
    print(json.dumps({'status':'prepared_not_launch_ready','reserved_bytes':total,
                      'new_GPU_reserved_seconds':reserved_gpu,'retained_old_files':len(inventory)}))


if __name__ == '__main__':
    main()
