"""保存原票からR0/R1疎通を独立検査。stdlibのみ、pickle/tensorは読み込まない。"""
import copy
import math
from pathlib import Path
from common import read, sha


def records(path):
    import json
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def inventory(root, name, excluded):
    entries = read(root / name)
    actual = {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p.name not in excluded}
    if actual != set(entries):
        raise ValueError('missing/extra inventory evidence')
    for relative, pin in entries.items():
        path = (root / relative).resolve()
        if not path.is_relative_to(root.resolve()) or path.stat().st_size != pin['bytes'] or sha(path) != pin['sha256']:
            raise ValueError('changed evidence: ' + relative)
    return entries


def audit(root, spec, allow_pending_summary=False):
    root = Path(root)
    if read(root / 'campaign.json') != spec:
        raise ValueError('native campaign changed')
    if sha(root / 'manifest.json') != spec['manifest_sha256']:
        raise ValueError('runtime manifest changed')
    manifest = read(root / 'manifest.json')
    if manifest['output_sha256'] != spec['prepared_files_sha256'] or manifest['order'] != ['R0','R1']:
        raise ValueError('runtime source/config binding changed')
    for name, digest in manifest['output_sha256'].items():
        if sha(root / name) != digest:
            raise ValueError('actual deployed source/config differs: ' + name)
    if not allow_pending_summary:
        summary = read(root / 'summary.json')
        if (summary['status'] != 'passed_pending_api_recovery' or summary['main_started'] is not False
                or summary['elapsed_seconds'] > spec['execution_budget_seconds']):
            raise ValueError('smoke incomplete/overbudget/main started')
        completion = read(root / 'completion.json')
        if completion['inventory_sha256'] != sha(root / 'evidence_inventory.json') or completion['status'] != summary['status']:
            raise ValueError('final inventory receipt changed')
        inventory(root, 'evidence_inventory.json', {'evidence_inventory.json','completion.json'})
    env = read(root / 'environment.json')
    expected = {'torch':'2.7.0','ray':'2.46.0','numpy':'1.26.4','pandas':'2.1.4','tensorflow':'2.13.0',
        'scikit-learn':'1.6.1','lightgbm':'4.5.0','timeout-decorator':'0.5.0','opencv-python-headless':'4.11.0.86'}
    if (env['status'] != 'passed' or env['finite_tensors'] != 315 or env['visible_gpu_count'] != 1
            or not env['FREE_VECTOR'] or not env['cuda_backward'] or 'T4' not in env['gpu_name']
            or any(env['versions'][k].split('+')[0] != value for k,value in expected.items())
            or env['initial_weight_sha256'] != spec['initial_weight_sha256']):
        raise ValueError('specified native/GPU environment differs')
    if sha(root / 'repo/C0/model.pth') != spec['initial_weight_sha256']:
        raise ValueError('initial C0 weight changed')
    binding = read(root / 'binding.json')
    for package, field in [('C0','c0_members'),('H4','h4_members')]:
        for name, pin in binding[field].items():
            if sha(root / 'repo' / package / name) != pin:
                raise ValueError('frozen package changed')
    verified = read(root / 'native_verification.json')
    smoke = read(root / 'smoke_result.json')
    if (verified['status'] != 'passed' or verified['main_started'] is not False or smoke['status'] != 'passed'
            or smoke['main_training_started'] is not False or smoke['smoke_matches'] != 8
            or verified['matched_initial_scenarios'] != [0,1,2,3]):
        raise ValueError('native pair check incomplete')
    normalized, pairs, results = [], {}, {}
    for arm, alpha in [('R0',1),('R1',0)]:
        folder = root / 'smoke' / arm
        cfg, ready, report, clock = [read(folder / name) for name in ('config.json','ready.json','arm_report.json','clock.json')]
        args = cfg['train_args']['Learner']
        if (cfg['pool']['arm'] != 'B' or cfg['pool']['seed'] != 26111000 or cfg['pool']['max_issued'] != 4
                or cfg['pool']['mode'] != 'smoke' or cfg['match_maker_args']['pool'] != cfg['pool']
                or args['actor_return_weight'] != alpha or args['r1_replay_seed'] != 26115001
                or args['r1_capture_smoke'] is not True):
            raise ValueError('frozen coefficient/opponent/scenario/RNG differs')
        normalized_cfg = copy.deepcopy(cfg)
        normalized_cfg.pop('save_dir')
        normalized_cfg['train_args']['Learner'].pop('actor_return_weight')
        normalized.append(normalized_cfg)
        if (not ready['initial_equal'] or not ready['optimizer_fresh'] or not ready['replay_fresh']
                or len(ready['workers']) != 2 or any(w['cuda'] or w['threads'] != 1 or w['tensors'] != 315
                or not w['initial_equal'] for w in ready['workers'])):
            raise ValueError('initial optimizer/replay/CPU actors not fresh')
        drain = read(folder / 'replay_drain.json')
        if drain != dict(status='passed',expected_records=16,records=16,feed_serialized=True,untrainable_records=0):
            raise ValueError('final feed/replay drain receipt differs')
        if (report['status'] != 'finished' or report['completed_matches'] != 4 or report['issued_matches'] != 4
                or report['optimizer_updates'] < 32 or report['replay']['records'] != 16
                or report['replay']['untrainable_records'] != 0 or not report['normal_shutdown']
                or not read(folder / 'process_end.json')['normal_shutdown']):
            raise ValueError('incomplete 4-match/32-update smoke')
        if clock['deadline'] - clock['t0'] != 1800 or report['elapsed_seconds'] > 2100:
            raise ValueError('changed barrier/drain limit')
        steps, requests = [records(folder / name) for name in ('optimizer_steps.jsonl','rollout_requests.jsonl')]
        if [r['step'] for r in steps] != list(range(1, report['optimizer_updates']+1)) or [r['index'] for r in requests] != [0,1,2,3]:
            raise ValueError('work audit gap')
        if any(not math.isfinite(r['started']) or not clock['t0'] <= r['started'] < clock['deadline'] for r in steps+requests):
            raise ValueError('work started outside barrier')
        issued = records(folder / 'issued.jsonl')
        if [r['index'] for r in issued] != [0,1,2,3]:
            raise ValueError('issued scenario gap')
        paired = []
        for idx, info in enumerate(issued):
            epfile = folder / 'episodes' / f'{idx:04d}' / 'episode.json'
            ep, context = read(epfile), read(folder / 'initial_contexts' / f'{idx:04d}.json')
            adapter = ep['adapter']
            if (ep['generation'] != info or info['seed'] != 26111000+idx or context['seed'] != info['seed']
                    or context['expected_seed'] != info['seed'] or info['arm'] != 'B'
                    or info['learner_color'] != ('Blue' if idx%2==0 else 'Red')
                    or info['opponent']['Policy'] != ('H4' if idx<2 else 'FrozenL50')
                    or ep['actor_cuda'] or ep['actor_torch_threads'] != 1 or ep['status'] != 'passed'
                    or ep['replay_auditor_sha256'] != binding['payload_sha256']['helpers/training_adapter.py']
                    or len(adapter['trainable_players']) != 4 or adapter['outer_model_inferences'] or adapter['outer_distribution_samples']):
                raise ValueError('actual episode/adapter condition differs')
            if idx >= 2 and (len(adapter['frozen_players']) != 4 or adapter['submitted_policy_calls'] <= 0):
                raise ValueError('fixed C0 policy not actually called')
            for block in ep['blocks']:
                path = epfile.parent / block['file']
                if not block['audit_passed'] or path.stat().st_size != block['bytes'] or sha(path) != block['sha256']:
                    raise ValueError('missing/changed replay witness')
            paired.append((info['seed'], info['learner_color'], info['scenario_sha256'], ep['initial_state_sha256']))
        pairs[arm] = paired
        weights = [r for p in (folder/'weight_loads').glob('*.jsonl') for r in records(p)]
        if not weights or any(r['outer_optimizer'] for r in weights):
            raise ValueError('missing/incorrect weight loading evidence')
        if list((folder/'numeric_diagnostics').rglob('failure.json')) or list((folder/'episodes').glob('*/failure.json')):
            raise ValueError('failure cannot count as success')
        test = read(folder / 'numeric_selftest/selftest.json')
        if (test['status'] != 'passed' or len(test['cases']) != 10 or any(c['status'] != 'passed' for c in test['cases'])
                or not test['healthy_update_equal'] or not test['masked_negative_inf_allowed']
                or test['valid_action_faults_rejected'] != 3 or test['real_torch_weight_cache_cases'] != 4):
            raise ValueError('CUDA fault/cache selftest incomplete')
        check = read(folder / 'fixed_batch_check.json')
        if (check['status'] != 'passed' or check['native'] is not True
                or check['constructor_model_config_sha256'] != binding['c0_members']['model_config.json']
                or check['batch_sha256'] != sha(folder / 'fixed_batch.pt')
                or check['source_sha256'] != dict(original=sha(root/'reference_train.py'),candidate=sha(root/'repo/handyrl/train.py'))
                or check['nonfinite_injections_rejected'] != 2
                or not all(check[k] is True for k in ('exact_original_alpha1','exact_critic_losses_and_gradients',
                    'exact_priority_and_targets','exact_rng_after','alpha0_policy_value_only'))):
            raise ValueError('fixed batch native equivalence failed')
        if any(not math.isfinite(value) for value in check['metrics'].values() if value is not None):
            raise ValueError('invalid gradient diagnostic')
        uuids = [env['gpu_uuid'], ready['gpu_uuid'], report['gpu_uuid'], check['gpu_uuid'], smoke['gpu_uuid'], verified['gpu_uuid']]
        if not uuids[0] or uuids[0] == 'None' or len(set(uuids)) != 1:
            raise ValueError('same T4 UUID not verified')
        result = verified['arms'][arm]
        if (not all(result[k] is True for k in ('strict_cpu_load','all_finite','changed','replay_learner_only','replay_witnesses_reexpanded'))
                or sha(root / result['checkpoint']) != result['checkpoint_sha256']):
            raise ValueError('CPU strict load/model witness failed')
        results[arm] = dict(completed_matches=4, optimizer_updates=report['optimizer_updates'], fixed_batch_sha256=check['batch_sha256'],
                            metrics=check['metrics'], strict_cpu_load=True)
    if normalized[0] != normalized[1] or pairs['R0'] != pairs['R1']:
        raise ValueError('R0/R1 config/initial physical scenarios differ')
    return dict(status='passed', verified_matches=8, arms=results, matched_initial_scenarios=4,
        same_gpu_uuid=env['gpu_uuid'], deployed_sources_checked=len(manifest['output_sha256']),
        local_native_or_model_loads=0, performance_samples_added=0, main_training_runs=0,
        limitation='固定seed4条件・各1batchの疎通。手法の強さ/再現性/全batchの勾配対立は未判定。')
