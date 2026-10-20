"""R0/R1本学習原票と候補選択の独立監査。stdlibのみ。"""
import copy
import math
from pathlib import Path, PurePosixPath
from common import HERE, ROOT, read, sha
from contract import duration
from audit_smoke import audit as smoke_audit, inventory, records

SMOKE = ROOT / 'experiments/2026-10-20_reward-r1-smoke-retry4'
PRIOR_INVENTORY = 'b976b3fb96ed219e708ccacac36504d1a7d23bab6b25d34cd0482a88d2e8d962'


def verify_prior_local():
    gate = read(SMOKE / 'job01/recovery_report.json')
    archived = SMOKE / 'job01/recovered'
    if (gate['status'] != 'api_and_all_files_verified' or gate['kernel_ref'] != 'masahirotatsuta/defence-ai291'
            or gate['version'] != 1 or gate['verified_matches'] != 8
            or gate['archive_inventory_sha256'] != PRIOR_INVENTORY
            or sha(archived / 'inventory.json') != PRIOR_INVENTORY
            or sha(SMOKE / 'job01/saved_version_audit.json') != gate['audit_sha256']):
        raise ValueError('prior saved-version recovery gate changed')
    inventory(archived, 'inventory.json', {'inventory.json'})
    prior = read(SMOKE / 'campaign.json')
    root = archived / 'files' / prior['run_prefix']
    result = smoke_audit(root, prior)
    if result['status'] != 'passed' or result['verified_matches'] != 8:
        raise ValueError('prior native/independent smoke failed')
    return dict(kernel_ref=gate['kernel_ref'], version=1, status=gate['status'],
                recovery_report_sha256=sha(SMOKE / 'job01/recovery_report.json'),
                archive_inventory_sha256=PRIOR_INVENTORY,
                native_inventory_sha256=sha(root / 'evidence_inventory.json'),
                native_completion_sha256=sha(root / 'completion.json'),
                gpu_image=prior['gpu_image'], main_started=False)


def checkpoint_path(root, spec, value):
    relative = PurePosixPath(value).relative_to(PurePosixPath(spec['runtime_root']))
    if '..' in relative.parts:
        raise ValueError('unsafe checkpoint path')
    path = root / str(relative)
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('checkpoint outside archived runtime')
    return path


def audit(root, spec):
    root = Path(root)
    summary = read(root / 'summary.json')
    if (summary['status'] != 'passed_pending_api_recovery' or summary['main_started'] is not True
            or not math.isfinite(summary['elapsed_seconds']) or summary['elapsed_seconds'] > spec['execution_budget_seconds']
            or summary['elapsed_seconds'] + spec['gpu_budget']['already_used_seconds'] > 28800):
        raise ValueError('main incomplete or cumulative eight-hour budget exceeded')
    completion = read(root / 'completion.json')
    if completion['inventory_sha256'] != sha(root / 'evidence_inventory.json') or completion['status'] != summary['status']:
        raise ValueError('final evidence receipt differs')
    inventory(root, 'evidence_inventory.json', {'evidence_inventory.json', 'completion.json'})
    if sum(p.stat().st_size for p in root.rglob('*') if p.is_file()) > 1024**3:
        raise ValueError('one-GiB output cap exceeded')
    if read(root / 'prior_gate.json') != spec['prior_gate'] or read(root / 'prior_input_check.json')['status'] != 'passed':
        raise ValueError('prior recovered smoke Input binding changed')
    # 実ソース/環境/初期C0と、新Notebook内8疎通の独立検査も保持。
    smoke = smoke_audit(root, spec, allow_pending_summary=True)
    if read(root / 'gpu_budget.json') != spec['gpu_budget']:
        raise ValueError('runtime budget changed')
    if sha(root / 'storage_policy.json') != spec['storage_policy_sha256']:
        raise ValueError('storage policy bytes changed')
    binding = read(root / 'binding.json')
    native = read(root / 'main_verification.json')
    pair = read(root / 'candidate_pair.json')
    processes = read(root / 'main_processes.json')
    if (processes['status'] != 'passed' or processes['order'] != ['R0', 'R1'] or processes['main_training_runs'] != 2
            or processes['fresh_initial_weights_only'] is not True or processes['selection_uses_scores'] is not False
            or processes['gpu_uuid'] != smoke['same_gpu_uuid'] or not math.isfinite(processes['elapsed_seconds'])
            or processes['elapsed_seconds'] < 21600):
        raise ValueError('main pair process provenance/elapsed time differs')
    if native['status'] != 'passed' or native['main_started'] is not True or native['gpu_uuid'] != smoke['same_gpu_uuid'] or pair['status'] != 'passed' or pair['selection_uses_scores'] is not False:
        raise ValueError('native candidate pair incomplete or selected using scores')
    results, paired, normalized = {}, {}, []
    for arm, alpha in [('R0', 1), ('R1', 0)]:
        folder = root / 'main' / arm
        cfg, report, ready, clock = [read(folder / n) for n in ('config.json', 'arm_report.json', 'ready.json', 'clock.json')]
        args = cfg['train_args']['Learner']
        if (cfg['pool']['arm'] != 'B' or cfg['pool']['mode'] != 'main' or cfg['pool']['seed'] != 26120000
                or cfg['pool']['max_issued'] != 2048 or cfg['match_maker_args']['pool'] != cfg['pool']
                or cfg['pool']['seconds'] != 10800 or args['actor_return_weight'] != alpha
                or args['r1_replay_seed'] != 26124001 or args['r1_capture_smoke'] is not False):
            raise ValueError('main frozen scenario/coefficient/config changed')
        common = copy.deepcopy(cfg)
        common.pop('save_dir')
        common['train_args']['Learner'].pop('actor_return_weight')
        normalized.append(common)
        n = report['completed_matches']
        span = duration(clock, 10800)
        if (report['status'] != 'finished' or not 16 <= n <= 2048 or n != report['issued_matches']
                or report['optimizer_updates'] < 1000 or report['epoch'] < 3
                or not 10800 <= report['elapsed_seconds'] <= span + 300
                or report['replay']['records'] != 4*n or report['replay']['untrainable_records'] != 0
                or not report['normal_shutdown'] or not read(folder / 'process_end.json')['normal_shutdown']):
            raise ValueError('main incomplete/drain/updates/replay below fixed gate')
        process_elapsed = read(folder / 'process_end.json')['elapsed_seconds']
        if not math.isfinite(process_elapsed) or process_elapsed > span + 300:
            raise ValueError('actual process shutdown exceeded drain')
        if read(folder / 'replay_drain.json') != dict(status='passed', expected_records=4*n, records=4*n,
                                                    feed_serialized=True, untrainable_records=0):
            raise ValueError('final main replay drain not complete')
        if (not ready['initial_equal'] or not ready['optimizer_fresh'] or not ready['replay_fresh']
                or ready['gpu_uuid'] != smoke['same_gpu_uuid'] or report['gpu_uuid'] != smoke['same_gpu_uuid']
                or len(ready['workers']) != 2 or any(w['cuda'] or w['threads'] != 1 or w['tensors'] != 315 or not w['initial_equal'] for w in ready['workers'])):
            raise ValueError('main not fresh C0 or GPU/CPU actor mismatch')
        steps, requested = [records(folder / name) for name in ('optimizer_steps.jsonl', 'rollout_requests.jsonl')]
        if [s['step'] for s in steps] != list(range(1, report['optimizer_updates']+1)) or [r['index'] for r in requested] != list(range(n)):
            raise ValueError('step/rollout audit gap')
        if any(not math.isfinite(r['started']) or not clock['t0'] <= r['started'] < clock['deadline'] for r in steps + requested):
            raise ValueError('work started outside 3h barrier')
        issued = records(folder / 'issued.jsonl')
        if [x['index'] for x in issued] != list(range(n)):
            raise ValueError('issued order/generation gap')
        cases, pairs = set(), []
        if len(list((folder / 'episodes').glob('*/episode.json'))) != n:
            raise ValueError('missing/extra episode records')
        for i, info in enumerate(issued):
            file = folder / 'episodes' / f'{i:04d}' / 'episode.json'
            ep, context = read(file), read(folder / 'initial_contexts' / f'{i:04d}.json')
            expected = 'H4' if i % 4 < 2 else 'FrozenL50'
            color = 'Blue' if i % 2 == 0 else 'Red'
            adapter = ep['adapter']
            if (ep['generation'] != info or info['seed'] != 26120000+i or info['learner_color'] != color
                    or info['opponent']['Policy'] != expected or info['arm'] != 'B' or ep['status'] != 'passed'
                    or context['seed'] != info['seed'] or context['expected_seed'] != info['seed']
                    or ep['actor_cuda'] or ep['actor_torch_threads'] != 1
                    or ep['replay_auditor_sha256'] != spec['prepared_files_sha256']['helpers/training_adapter.py']
                    or len(adapter['trainable_players']) != 4 or adapter['outer_model_inferences'] or adapter['outer_distribution_samples']):
                raise ValueError('actual main opponent/color/seed/actor differs')
            if expected == 'FrozenL50' and (len(adapter['frozen_players']) != 4 or adapter['submitted_policy_calls'] <= 0):
                raise ValueError('frozen submitted Policy was not called')
            receipt = read(file.parent / 'retention.json') if (file.parent / 'retention.json').exists() else None
            if receipt and (receipt['episode_sha256'] != sha(file) or receipt['blocks'] != ep['blocks']
                            or receipt['status'] != 'audited_tensor_cache_pruned'):
                raise ValueError('invalid rollout pruning receipt')
            for block in ep['blocks']:
                blob = file.parent / block['file']
                if not block['audit_passed'] or block['steps'] < 1:
                    raise ValueError('missing original generation audit')
                if blob.exists():
                    if sha(blob) != block['sha256'] or blob.stat().st_size != block['bytes']:
                        raise ValueError('retained replay block changed')
                elif receipt is None or i < 4 or i >= n-2:
                    raise ValueError('missing protected/unreceipted replay witness')
            if sum(b['steps'] for b in ep['blocks']) != ep['steps']:
                raise ValueError('replay steps missing')
            cases.add((expected, color))
            pairs.append((info['seed'], color, info['scenario_sha256'], ep['initial_state_sha256']))
        if cases != {(a, c) for a in ('H4', 'FrozenL50') for c in ('Blue', 'Red')}:
            raise ValueError('main coverage incomplete')
        if list((folder / 'numeric_diagnostics').rglob('failure.json')) or list((folder / 'episodes').glob('*/failure.json')):
            raise ValueError('native main failure evidence exists')
        if list(folder.glob('fixed_batch.pt')):
            raise ValueError('smoke batch capture was enabled during main')
        weights = [r for path in (folder / 'weight_loads').glob('*.jsonl') for r in records(path)]
        if not weights or any(r['outer_optimizer'] for r in weights):
            raise ValueError('weight provenance missing/optimizer copied')
        entries = [read(f) for f in (folder / 'training/policies/checkpoints').glob('Learner-*.json')]
        pruned = records(folder / 'checkpoint_retention.jsonl') if (folder / 'checkpoint_retention.jsonl').exists() else []
        for entry in entries:
            artifact = checkpoint_path(root, spec, entry['path'])
            if artifact.exists():
                if sha(artifact) != entry['sha256']:
                    raise ValueError('retained checkpoint differs from ledger')
            elif not any(r['sha256'] == entry['sha256'] and r['epoch'] == entry['epoch']
                         and r['optimizer_updates'] == entry['optimizer_updates'] and r['path'] == entry['path']
                         and r['reason'] == 'keep_initial_final_last3_and_last_eligible' for r in pruned):
                raise ValueError('checkpoint missing without pruning receipt')
        # Nativeのselect()を呼ばず、スコアを見ずに期限内最大更新を別計算。
        eligible = [r for r in entries if math.isfinite(r['elapsed_seconds']) and 0 <= r['elapsed_seconds'] <= span]
        if not eligible:
            raise ValueError('no eligible checkpoint in raw ledger')
        chosen = sorted(eligible, key=lambda r: (r['optimizer_updates'], r['epoch']))[-1]
        artifact = checkpoint_path(root, spec, chosen['path'])
        certificate = read(folder / 'candidate_certificate.json')
        if (chosen['eligible'] is not True or chosen['optimizer_updates'] < 1000 or chosen['epoch'] < 3
                or chosen['optimizer_updates'] > report['optimizer_updates'] or chosen['epoch'] > report['epoch']
                or sha(artifact) != chosen['sha256'] or artifact.suffix != '.pth'
                or certificate['status'] != 'passed' or certificate['arm'] != arm
                or certificate['initial_weight_sha256'] != spec['initial_weight_sha256']
                or certificate['model_config_sha256'] != binding['c0_members']['model_config.json']
                or certificate['agent_config_sha256'] != binding['c0_members']['agent_config.json']
                or certificate['completed_matches'] != n or certificate['elapsed_seconds'] != report['elapsed_seconds']
                or certificate['selected_elapsed_seconds'] != chosen['elapsed_seconds']
                or certificate != pair['arms'][arm] or certificate['sha256'] != chosen['sha256']
                or certificate['optimizer_updates'] != chosen['optimizer_updates'] or certificate['epoch'] != chosen['epoch']
                or certificate['checkpoint'] != str(artifact.relative_to(folder))
                or not all(certificate[k] is True for k in ('full_state_dict_checked', 'cpu_load', 'all_finite', 'changed_from_initial', 'normal_shutdown', 'bound_before_cpu_scores'))):
            raise ValueError('candidate binding/independent checkpoint selection differs')
        native_arm = native['arms'][arm]
        if (native_arm['checkpoint_sha256'] != chosen['sha256'] or native_arm['selected_optimizer_updates'] != chosen['optimizer_updates']
                or native_arm['selected_epoch'] != chosen['epoch'] or native_arm['completed_matches'] != n
                or native_arm['strict_cpu_load'] is not True or native_arm['replay_witnesses_reexpanded'] is not True):
            raise ValueError('native CPU/replay verification missing')
        results[arm] = dict(completed_matches=n, optimizer_updates=report['optimizer_updates'],
                            selected_optimizer_updates=chosen['optimizer_updates'], selected_epoch=chosen['epoch'],
                            checkpoint_sha256=chosen['sha256'], strict_cpu_load=True)
        paired[arm] = pairs
    if normalized[0] != normalized[1]:
        raise ValueError('extra R0/R1 main config difference')
    common = min(len(paired['R0']), len(paired['R1']))
    if paired['R0'][:common] != paired['R1'][:common] or native['matched_initial_scenarios'] != list(range(common)):
        raise ValueError('main initial physical/scenario pairing differs')
    return dict(status='passed', arms=results, same_gpu_uuid=smoke['same_gpu_uuid'],
                matched_initial_scenarios=common, verified_matches=8 + sum(x['completed_matches'] for x in results.values()),
                main_training_runs=2, performance_samples_added=0, local_model_loads=0,
                deployed_sources_checked=len(spec['prepared_files_sha256']))
