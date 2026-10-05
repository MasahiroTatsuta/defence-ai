"""Kaggle専用。乱数固定と読取りログ。タイムアウトの代替乱数行動を停止し元の例外を保存。"""
from pathlib import Path
import os
import random
import hashlib
import resource
import runpy
import sys
import time

from trace_io import Recorder, native, save
from cold_action_timing import ColdActionTiming


def main():
    dest, seed, variant = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    sys.argv = ['validate.py']+sys.argv[4:]
    assert sys.version_info[:2] == (3,10)
    assert os.environ['PYTHONHASHSEED'] == str(seed)
    os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:4])
    import numpy as np
    import torch
    import src.fight as fight
    from ASRCAISim1.core import Fighter, Missile
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    save(dest/'rng_initial.json', dict(seed=seed, python=random.getstate(),
        numpy=native(np.random.get_state()), torch=native(torch.get_rng_state()),
        deterministic_algorithms=torch.are_deterministic_algorithms_enabled(),
        pythonhashseed=os.environ['PYTHONHASHSEED']))
    recorder = Recorder(dest, Fighter, Missile)
    from shared_runtime import SharedRuntime, install
    assert variant in ('A','TF1','TF1S','TF2')
    def rng_digest():
        n = np.random.get_state()
        blob = (repr(random.getstate()).encode() + n[1].tobytes()
                + repr((n[0],n[2],n[3],n[4])).encode() + torch.get_rng_state().numpy().tobytes())
        return hashlib.sha256(blob).hexdigest()
    runtime = SharedRuntime(dest, recorder, variant, rng_digest,
                            sys.argv[sys.argv.index('--color')+1])
    original_init = fight.Fight.__init__
    original_action = fight.wrap_get_action_from_obs

    timing = ColdActionTiming(original_action, fight.TimeoutError, sys.argv[sys.argv.index('--color')+1])

    def instrumented_init(self, match_config):
        match_config = dict(match_config, seed=seed)
        original_init(self,match_config)
        reset, step = self.env.reset, self.env.step
        def observed_reset(*args, **kwargs):
            answer = reset(*args, **kwargs)
            recorder.reset(self.env.manager, self.matchInfo)
            runtime.pipeline(self.env.manager, 'reset')
            return answer
        def observed_step(actions):
            # actionsを変更せず、実行前に値をコピー。Agentの状態には書き込まない。
            saved_actions = native(actions)
            action_time = float(self.env.manager.getElapsedTime())
            answer = step(actions)
            recorder.after_step(self.env.manager, saved_actions, action_time)
            runtime.pipeline(self.env.manager, 'after_step')
            runtime.flush(action_time, saved_actions)
            return answer
        self.env.reset, self.env.step = observed_reset, observed_step

    fight.Fight.__init__, fight.wrap_get_action_from_obs = instrumented_init, timing
    completed = False
    try:
        save(dest/'instrumentation.json', dict(variant=variant, gates=install(runtime)))
        runpy.run_path('validate.py',run_name='__main__')
        if timing.failures:
            raise RuntimeError('Action evaluation failed; see metrics.json for original traceback')
        assert timing.cold_model_verified
        completed = True
    finally:
        fight.Fight.__init__, fight.wrap_get_action_from_obs = original_init, original_action
        recorder.close(completed)
        runtime.close(completed)
        save(dest/'metrics.json',dict(peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
            cpu_affinity=sorted(os.sched_getaffinity(0)),team_action_seconds=timing.wall,
            team_action_cpu_seconds=timing.cpu,action_failures=timing.failures,
            includes_first_model_load=True,cold_model_verified=timing.cold_model_verified,recording_seconds=recorder.seconds,
            candidate_step_adapter_seconds=runtime.compute_seconds,
            shared_step_collection_seconds=runtime.shared_seconds,
            note='初回ロード込みPolicy時間に同stepのdeployアダプタ計算時間を加え3秒未満を検査。元timeout3秒/RSS7.5GiB維持。記録保存は外側。公式提出ZIP検査とは別。'))


if __name__ == '__main__':
    main()
