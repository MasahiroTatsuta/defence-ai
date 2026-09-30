"""Kaggle専用。新規プロセスで初回4機行動まで測り、試合の成績には数えない。"""
import os
from pathlib import Path
import random
import resource
import runpy
import sys
import time
import tracemalloc

from action_timing import ActionTiming
from trace_io import Recorder, native, save


class FirstActionDone(BaseException):
    """FightのException捕捉を通さず、意図的に初回行動の直後で診断を終える。"""


def modules():
    return {name: name in sys.modules for name in ('sympy', 'torch.fx.experimental.symbolic_shapes')}


class FirstActionTiming(ActionTiming):
    def __init__(self, original, timeout_error, color):
        super().__init__(original, timeout_error)
        self.color = color
        self.actions = None
        self.before = None
        self.model_unloaded = None

    def __call__(self, args, time_out):
        own = args[-1] == self.color
        if own:
            assert time_out == 3.0
            policies = [p for p in args[0].values() if hasattr(p, 'model_weight')]
            assert len(policies) == 1 and policies[0].model is None, 'model must load inside first timed action'
            self.model_unloaded = True
            self.before = modules()
            assert tracemalloc.is_tracing(), 'keep validator memory instrumentation'
        result = super().__call__(args, time_out)
        if own:
            self.actions = native(result)
            assert len(self.actions) == 4 and all(k.startswith(self.color+'_') for k in self.actions)
            raise FirstActionDone()
        return result


def main():
    started = time.perf_counter()
    dest, seed, mode = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    sys.argv = ['validate.py']+sys.argv[4:]
    color = sys.argv[sys.argv.index('--color')+1]
    assert mode in ('original', 'eager_dependency') and sys.version_info[:2] == (3,10)
    assert os.environ['PYTHONHASHSEED'] == str(seed) and os.environ['CUDA_VISIBLE_DEVICES'] == ''
    os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:4])
    import numpy as np
    import torch
    import src.fight as fight
    from ASRCAISim1.core import Fighter, Missile
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    save(dest/'rng_initial.json', dict(seed=seed, python=random.getstate(), numpy=native(np.random.get_state()),
        torch=native(torch.get_rng_state()), deterministic_algorithms=True, pythonhashseed=str(seed)))
    imports_elapsed = time.perf_counter()-started
    recorder = Recorder(dest, Fighter, Missile)
    from experiment_runtime import Runtime, install
    runtime = Runtime(dest, 'A', recorder)
    timing = FirstActionTiming(fight.wrap_get_action_from_obs, fight.TimeoutError, color)
    original_init, original_action = fight.Fight.__init__, fight.wrap_get_action_from_obs
    def instrumented_init(self, config):
        original_init(self, dict(config, seed=seed))
        reset = self.env.reset
        def observed_reset(*args, **kwargs):
            answer = reset(*args, **kwargs)
            recorder.reset(self.env.manager, self.matchInfo)
            return answer
        self.env.reset = observed_reset
    fight.Fight.__init__, fight.wrap_get_action_from_obs = instrumented_init, timing
    before_import = modules(); install_seconds = None; status = 'unexpected_error'
    try:
        assert not before_import['torch.fx.experimental.symbolic_shapes'], 'dependency already loaded before probe'
        install_start = time.perf_counter(); install(runtime); install_seconds = time.perf_counter()-install_start
        after_import = modules()
        assert after_import['torch.fx.experimental.symbolic_shapes'] == (mode == 'eager_dependency')
        try:
            runpy.run_path('validate.py', run_name='__main__')
        except FirstActionDone:
            assert timing.actions is not None and not timing.failures
            assert len(timing.wall[color]) == 1 and timing.wall[color][0] < 3.0
            status = 'first_action_completed'
        else:
            assert len(timing.failures) == 1 and timing.failures[0]['timeout']
            assert timing.failures[0]['team'] == color and timing.failures[0]['team_call'] == 1
            status = 'first_action_timeout'
    finally:
        fight.Fight.__init__, fight.wrap_get_action_from_obs = original_init, original_action
        recorder.close(False); runtime.close(False)
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
        traced = tracemalloc.get_traced_memory()[1]
        if rss >= 7.5*1024**3 or traced >= 7.5*1024**3: status = 'memory_limit_exceeded'
        save(dest/'first_action.json', dict(status=status, mode=mode, color=color, seed=seed,
            actions=timing.actions, model_unloaded_before_action=timing.model_unloaded,
            modules_before_agent_import=before_import, modules_after_agent_import=locals().get('after_import'),
            modules_before_action=timing.before, modules_after_action=modules(),
            process_import_seconds=imports_elapsed, agent_install_seconds=install_seconds,
            elapsed_seconds=time.perf_counter()-started, team_action_seconds=timing.wall,
            team_action_cpu_seconds=timing.cpu, action_failures=timing.failures,
            peak_rss_bytes=rss, peak_traced_bytes=traced, cpu_affinity=sorted(os.sched_getaffinity(0)),
            includes_first_model_load=True, full_match=False,
            note='依存importの初期化時間を別途記録。重みロードと4機初回行動は3秒内。初回だけの診断で対戦成績/提出適合は未判定。'))
    assert status in ('first_action_completed', 'first_action_timeout'), status


if __name__ == '__main__': main()
