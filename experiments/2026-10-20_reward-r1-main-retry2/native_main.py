"""Kaggleの指定CPU環境のみ。保存重みstrict loadと残存replay再展開。"""
import bz2
from pathlib import Path
import sys
from io_utils import read, save, sha
from contract import select, duration
from control_contract import verify_clock
from retention import check_episode_blocks, usage, CAP


def verify(out):
    if sys.platform != 'linux' or sys.version_info[:2] != (3, 10):
        raise RuntimeError('Kaggle Linux Python3.10 only; no local model load')
    import torch
    import cloudpickle
    from training_adapter import audit_moments
    from C0.R8ContestTorchNNSampleForHandyRL import R8ContestTorchNNSampleForHandyRL
    from ASRCAISim1.plugins.HandyRLUtility.distribution import getActionDistributionClass
    if torch.cuda.is_available():
        raise ValueError('CPU verification must hide CUDA')
    torch.set_num_threads(1)
    if usage(out) > CAP:
        raise ValueError('one-GiB output cap exceeded')
    cfg, binding, env = [read(out / n) for n in ('training_spec.json', 'binding.json', 'environment.json')]
    initial = torch.load(out / 'repo/C0/model.pth', map_location='cpu', weights_only=True)
    results, pairs, certificates = {}, {}, {}
    for arm in ('R0', 'R1'):
        folder = out / 'main' / arm
        report, ready, clock = [read(folder / n) for n in ('arm_report.json', 'ready.json', 'clock.json')]
        n = report['completed_matches']
        duration(clock, 10800)
        timing = verify_clock(folder, report, clock)
        if (not 16 <= n <= 2048 or report['issued_matches'] != n or report['optimizer_updates'] < 1000
                or report['epoch'] < 3 or report['elapsed_seconds'] < 10800 or report['replay']['records'] != 4*n
                or report['replay']['untrainable_records'] != 0 or not report['normal_shutdown']
                or not read(folder / 'process_end.json')['normal_shutdown']):
            raise ValueError('main completion/updates/replay/shutdown gate failed')
        if (report['gpu_uuid'] != env['gpu_uuid'] or not ready['initial_equal']
                or not ready['optimizer_fresh'] or not ready['replay_fresh']
                or len(ready['workers']) != 2 or any(w['cuda'] or w['threads'] != 1 or not w['initial_equal'] for w in ready['workers'])):
            raise ValueError('main not fresh or wrong GPU/CPU actors')
        if read(folder / 'replay_drain.json') != dict(status='passed', expected_records=4*n, records=4*n, feed_serialized=True, untrainable_records=0):
            raise ValueError('main final replay not drained')
        if list((folder / 'numeric_diagnostics').rglob('failure.json')) or list((folder / 'episodes').glob('*/failure.json')):
            raise ValueError('main failure evidence exists')
        files = sorted((folder / 'episodes').glob('*/episode.json'))
        if len(files) != n:
            raise ValueError('missing main episode')
        scenarios, retained, pruned = [], 0, 0
        for i, file in enumerate(files):
            ep = read(file)
            info = ep['generation']
            if (info['index'] != i or info['seed'] != 26120000+i
                    or info['learner_color'] != ('Blue' if i%2 == 0 else 'Red')
                    or info['opponent']['Policy'] != ('H4' if i%4 < 2 else 'FrozenL50')
                    or ep['status'] != 'passed' or ep['actor_cuda'] or ep['actor_torch_threads'] != 1
                    or ep['replay_auditor_sha256'] != binding['payload_sha256']['helpers/training_adapter.py']):
                raise ValueError('actual main episode differs')
            checked = check_episode_blocks(file, ep, audit_moments, lambda b: cloudpickle.loads(bz2.decompress(b)))
            if (i < 4 or i >= n-2) and checked['pruned_blocks']:
                raise ValueError('protected first4/last2 replay missing')
            retained += checked['retained_blocks']
            pruned += checked['pruned_blocks']
            scenarios.append((info['scenario_sha256'], ep['initial_state_sha256']))
        selected = select([read(p) for p in (folder / 'training/policies/checkpoints').glob('Learner-*.json')], clock)
        path = Path(selected['path'])
        if not path.resolve().is_relative_to(folder.resolve()) or sha(path) != selected['sha256']:
            raise ValueError('checkpoint binding differs')
        state = torch.load(path, map_location='cpu', weights_only=True)
        if (set(state) != set(initial) or any(state[k].dtype != v.dtype or state[k].shape != v.shape for k, v in initial.items())
                or not all(torch.isfinite(v).all().item() for v in state.values())
                or not any(not torch.equal(state[k], v) for k, v in initial.items())):
            raise ValueError('invalid/nonfinite/unchanged main checkpoint')
        if sha(folder / 'spaces.pkl') != ready['spaces_sha256']:
            raise ValueError('model spaces changed')
        obs, action, aux = cloudpickle.loads((folder / 'spaces.pkl').read_bytes())
        model = R8ContestTorchNNSampleForHandyRL(obs, action, getActionDistributionClass(action),
                    dict(cfg['model_config'], custom_classes={}, auxiliary_task_truth_space=aux))
        model.load_state_dict(state, strict=True)
        model.eval()
        certificates[arm] = dict(status='passed', arm=arm, initial_weight_sha256=binding['initial_weight_sha256'],
            model_config_sha256=binding['c0_members']['model_config.json'], agent_config_sha256=binding['c0_members']['agent_config.json'],
            selection='last_atomic_checkpoint_before_deadline', full_state_dict_checked=True, cpu_load=True,
            all_finite=True, changed_from_initial=True, normal_shutdown=True, bound_before_cpu_scores=True,
            elapsed_seconds=report['elapsed_seconds'], selected_elapsed_seconds=selected['elapsed_seconds'],
            optimizer_updates=selected['optimizer_updates'], epoch=selected['epoch'], completed_matches=n,
            checkpoint=str(path.relative_to(folder)), sha256=sha(path))
        results[arm] = dict(status='passed', completed_matches=n, optimizer_updates=report['optimizer_updates'],
            selected_optimizer_updates=selected['optimizer_updates'], selected_epoch=selected['epoch'],
            checkpoint_sha256=sha(path), strict_cpu_load=True, all_finite=True, changed=True,
            replay_witnesses_reexpanded=True, retained_blocks=retained, pruned_blocks=pruned, clock=timing)
        pairs[arm] = scenarios
    common = min(map(len, pairs.values()))
    if pairs['R0'][:common] != pairs['R1'][:common]:
        raise ValueError('same-seed main initial physical scenarios differ')
    result = dict(status='passed', mode='main', arms=results, matched_initial_scenarios=list(range(common)),
                  gpu_uuid=env['gpu_uuid'], main_started=True, performance_samples_added=0)
    # 両群の全検査後、CPU得点を見ず候補2本を一括bind。
    save(out / 'candidate_pair.json', dict(status='passed', selection_uses_scores=False, arms=certificates))
    for arm, certificate in certificates.items():
        save(out / 'main' / arm / 'candidate_certificate.json', certificate)
    save(out / 'main_verification.json', result)
    return result


if __name__ == '__main__':
    verify(Path(sys.argv[1]).resolve())
