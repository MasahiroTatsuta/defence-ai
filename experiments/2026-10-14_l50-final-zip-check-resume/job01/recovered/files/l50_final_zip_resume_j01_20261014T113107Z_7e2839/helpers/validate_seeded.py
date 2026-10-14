"""Kaggle専用。環境と全乱数seedを固定し、初回ロード込みで制限を測る。"""
import json
import os
from pathlib import Path
import random
import resource
import runpy
import sys
import time


def main():
    assert sys.version_info[:2] == (3, 10)
    metrics_path, seed = Path(sys.argv[1]), int(sys.argv[2])
    sys.argv = ['validate.py'] + sys.argv[3:]
    os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:4])
    import numpy as np
    import torch
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    import src.fight as fight
    import src.validator as validator
    original_info = validator.make_match_info
    def fixed_info(*args, **kwargs):
        result = original_info(*args, **kwargs)
        result['seed'] = seed
        return result
    validator.make_match_info = fixed_info
    original = fight.wrap_get_action_from_obs
    times = {'Red': [], 'Blue': []}
    scopes = {}
    policy_packages = {"Red": {}, "Blue": {}}
    run_root = metrics_path.parents[2]
    def measured(args, time_out):
        assert time_out == 3.0
        start = time.perf_counter()
        try:
            return original(args, time_out)
        finally:
            times[args[-1]].append(time.perf_counter() - start)
            for full_name in args[8]:
                if args[-1] not in full_name.split('_')[0]:
                    continue
                policy_key = args[7](full_name)
                if policy_key not in args[0]:
                    continue
                policy = args[0][policy_key]
                cls = type(policy)
                module = sys.modules.get(cls.__module__)
                source = Path(getattr(module, '__file__', ''))
                if source.is_file() and source.is_relative_to(run_root):
                    policy_packages[args[-1]][full_name] = dict(
                        **{'class': cls.__module__+'.'+cls.__qualname__},
                        module_file=str(source.relative_to(run_root)),
                        module_sha256=__import__('hashlib').sha256(source.read_bytes()).hexdigest())
            for name, policy in args[0].items():
                if hasattr(policy, '_static_mask_scope'):
                    scopes[name] = policy._static_mask_scope
    fight.wrap_get_action_from_obs = measured
    try:
        runpy.run_path('validate.py', run_name='__main__')
    finally:
        report = dict(distribution_version='1.1.0', seed=seed,
            rng_seed_sources=['random', 'numpy', 'torch', 'simulator'],
            python_version=list(sys.version_info[:3]), python_executable=sys.executable,
            peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
            cpu_affinity=sorted(os.sched_getaffinity(0)), team_action_seconds=times,
            includes_first_model_load=True, model_warmup=False,
            static_mask_scope={name: scope.evidence() for name, scope in scopes.items()},
            policy_packages=policy_packages)
        metrics_path.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
