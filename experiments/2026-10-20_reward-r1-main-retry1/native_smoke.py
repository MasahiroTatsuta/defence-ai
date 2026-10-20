"""Kaggle指定環境専用。全疎通replay再監査・保存重みstrict CPU load。"""
import bz2
import json
from pathlib import Path
import sys
from io_utils import read, save, sha
from control_contract import select_checkpoint, verify_clock
from retention import check_episode_blocks, usage, CAP


def verify(out):
    if sys.platform != 'linux' or sys.version_info[:2] != (3, 10):
        raise RuntimeError('Kaggle Linux Python3.10 only')
    import cloudpickle
    import torch
    from training_adapter import audit_moments
    from C0.R8ContestTorchNNSampleForHandyRL import R8ContestTorchNNSampleForHandyRL
    from ASRCAISim1.plugins.HandyRLUtility.distribution import getActionDistributionClass
    if torch.cuda.is_available():
        raise ValueError('strict CPU reload must hide CUDA')
    torch.set_num_threads(1)
    initial = torch.load(out / 'repo/C0/model.pth', map_location='cpu', weights_only=True)
    spec, binding, environment = [read(out / name) for name in ('training_spec.json', 'binding.json', 'environment.json')]
    if environment['status'] != 'passed' or usage(out) > CAP:
        raise ValueError('environment/storage failed')
    results, pairs = {}, {}
    for arm in ('R0', 'R1'):
        root = out / 'smoke' / arm
        report, ready, clock = [read(root / name) for name in ('arm_report.json', 'ready.json', 'clock.json')]
        drain = read(root / 'replay_drain.json')
        if drain != dict(status='passed',expected_records=16,records=16,feed_serialized=True,untrainable_records=0):
            raise ValueError('final feed/replay drain receipt differs')
        if (report['completed_matches'] != 4 or report['issued_matches'] != 4 or report['optimizer_updates'] < 32
                or report['replay']['records'] != 16 or report['replay']['untrainable_records'] != 0
                or not report['normal_shutdown'] or not read(root / 'process_end.json')['normal_shutdown']):
            raise ValueError('incomplete smoke/replay/shutdown')
        if (report['gpu_uuid'] != environment['gpu_uuid'] or not ready['initial_equal']
                or not ready['optimizer_fresh'] or not ready['replay_fresh'] or len(ready['workers']) != 2
                or any(not w['initial_equal'] or w['cuda'] or w['threads'] != 1 or w['tensors'] != 315 for w in ready['workers'])):
            raise ValueError('fresh C0/hardware mismatch')
        if list((root / 'numeric_diagnostics').rglob('failure.json')) or list((root / 'episodes').glob('*/failure.json')):
            raise ValueError('native failure evidence exists')
        timing = verify_clock(root, report, clock)
        scenarios = []
        files = sorted((root / 'episodes').glob('*/episode.json'))
        if len(files) != 4:
            raise ValueError('missing episodes')
        for idx, file in enumerate(files):
            ep = read(file)
            info = ep['generation']
            if (info['index'] != idx or info['seed'] != 26111000 + idx
                    or info['learner_color'] != ('Blue' if idx % 2 == 0 else 'Red')
                    or info['opponent']['Policy'] != ('H4' if idx < 2 else 'FrozenL50')
                    or ep['status'] != 'passed' or ep['actor_cuda'] or ep['actor_torch_threads'] != 1
                    or ep['replay_auditor_sha256'] != binding['payload_sha256']['helpers/training_adapter.py']):
                raise ValueError('episode/scenario/opponent/actor differs')
            checks = check_episode_blocks(file, ep, audit_moments, lambda blob: cloudpickle.loads(bz2.decompress(blob)))
            if checks['pruned_blocks'] or any(not (file.parent / b['file']).exists() for b in ep['blocks']):
                raise ValueError('all four smoke replay witnesses must be retained')
            scenarios.append((info['scenario_sha256'], ep['initial_state_sha256']))
        checkpoints = [read(p) for p in (root / 'training/policies/checkpoints').glob('Learner-*.json')]
        selected = select_checkpoint(checkpoints, 1800, 'smoke')
        path = Path(selected['path'])
        if not path.resolve().is_relative_to(root.resolve()) or sha(path) != selected['sha256']:
            raise ValueError('checkpoint binding differs')
        final = torch.load(path, map_location='cpu', weights_only=True)
        if (set(final) != set(initial) or any(final[k].dtype != v.dtype or final[k].shape != v.shape for k, v in initial.items())
                or not all(torch.isfinite(v).all().item() for v in final.values())
                or not any(not torch.equal(final[k], v) for k, v in initial.items())):
            raise ValueError('nonfinite/unchanged/incorrect checkpoint')
        if sha(root / 'spaces.pkl') != ready['spaces_sha256']:
            raise ValueError('spaces changed')
        obs, action, aux = cloudpickle.loads((root / 'spaces.pkl').read_bytes())
        config = dict(spec['model_config'], custom_classes={}, auxiliary_task_truth_space=aux)
        model = R8ContestTorchNNSampleForHandyRL(obs, action, getActionDistributionClass(action), config)
        model.load_state_dict(final, strict=True)
        model.eval()
        results[arm] = dict(status='passed', completed_matches=4, optimizer_updates=report['optimizer_updates'],
            strict_cpu_load=True, all_finite=True, changed=True, replay_learner_only=True,
            checkpoint=str(path.relative_to(out)), checkpoint_sha256=sha(path), clock=timing,
            replay_witnesses_reexpanded=True)
        pairs[arm] = scenarios
    if pairs['R0'] != pairs['R1']:
        raise ValueError('paired initial physical scenarios differ')
    result = dict(status='passed', mode='smoke', arms=results, matched_initial_scenarios=list(range(4)),
                  gpu_uuid=environment['gpu_uuid'], main_started=False, performance_samples_added=0)
    save(out / 'native_verification.json', result)
    return result


if __name__ == '__main__':
    verify(Path(sys.argv[1]).resolve())
