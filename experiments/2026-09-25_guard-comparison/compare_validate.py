"""Kaggle専用。既存評価器を変えず、乱数固定と読取りログを外側で追加。"""
from pathlib import Path
import os
import random
import resource
import runpy
import sys
import time

from trace_io import Recorder, native, save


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
    from experiment_runtime import Runtime, install
    runtime = Runtime(dest, variant, recorder)
    times = {'Red':[], 'Blue':[]}
    original_init = fight.Fight.__init__
    original_action = fight.wrap_get_action_from_obs

    def measured(args, time_out):
        started = time.perf_counter()
        try:
            return original_action(args,time_out)
        finally:
            times[args[-1]].append(time.perf_counter()-started)

    def instrumented_init(self, match_config):
        match_config = dict(match_config, seed=seed)
        original_init(self,match_config)
        reset, step = self.env.reset, self.env.step
        def observed_reset(*args, **kwargs):
            answer = reset(*args, **kwargs)
            recorder.reset(self.env.manager, self.matchInfo)
            return answer
        def observed_step(actions):
            # actionsを変更せず、実行前に値をコピー。Agentの状態には書き込まない。
            saved_actions = native(actions)
            action_time = float(self.env.manager.getElapsedTime())
            answer = step(actions)
            recorder.after_step(self.env.manager, saved_actions, action_time)
            runtime.flush(action_time, saved_actions)
            return answer
        self.env.reset, self.env.step = observed_reset, observed_step

    fight.Fight.__init__, fight.wrap_get_action_from_obs = instrumented_init, measured
    completed = False
    try:
        save(dest/'instrumentation.json', dict(variant=variant, gates=install(runtime)))
        runpy.run_path('validate.py',run_name='__main__')
        completed = True
    finally:
        fight.Fight.__init__, fight.wrap_get_action_from_obs = original_init, original_action
        recorder.close(completed)
        runtime.close(completed)
        save(dest/'metrics.json',dict(peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
            cpu_affinity=sorted(os.sched_getaffinity(0)),team_action_seconds=times,
            includes_first_model_load=True,recording_seconds=recorder.seconds,
            note='Policy/帰投/行動コピーは3秒計測内。gzip保存は計測外。観測/射撃ゲート計測は環境側。7.5GiB制限維持。'))


if __name__ == '__main__':
    main()
