"""Kaggle-only timing around the original validation, controls unchanged."""
from pathlib import Path
import resource
import sys
import time

from timing_core import Timings
from trace_io import Recorder, save
from fallback_runtime import FallbackRuntime
from cold_action_timing import ColdActionTiming
import fallback_validate


def main():
    dest=Path(sys.argv[1]);started=time.perf_counter();cpu_started=time.process_time()
    timings=Timings();restorations=[];last_checkpoint=started;steps=0
    import src.fight as fight
    original_init=fight.Fight.__init__
    def replace(cls,name,label):
        original=getattr(cls,name)
        restorations.append((cls,name,original))
        setattr(cls,name,timings.wrap(label,original))
    for name in ('snapshot','write','reset','after_step','close'):
        replace(Recorder,name,'trace_'+name)
    for name in ('begin_deploy','pipeline','flush','close'):
        replace(FallbackRuntime,name,'adapter_'+name)
    original_action=ColdActionTiming.__call__
    restorations.append((ColdActionTiming,'__call__',original_action))
    def action(self,args,time_out):
        with timings.section('policy_'+args[-1]):return original_action(self,args,time_out)
    ColdActionTiming.__call__=action

    def checkpoint(manager,final=False,completed=False):
        nonlocal last_checkpoint
        now=time.perf_counter()
        if not final and now-last_checkpoint<30:return
        data=dict(schema=1,completed=completed,final=final,elapsed_seconds=now-started,
            process_cpu_seconds=time.process_time()-cpu_started,environment_steps=steps,
            simulation_seconds=float(manager.getElapsedTime()) if manager is not None else None,
            peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
            **timings.snapshot())
        save(dest/('profile.json' if final else 'progress.json'),data)
        last_checkpoint=now

    manager=None
    def initialized(self,config):
        nonlocal manager
        with timings.section('fight_init'):original_init(self,config)
        manager=self.env.manager
        original_step=self.env.step
        def step(actions):
            nonlocal steps
            with timings.section('env_step'):answer=original_step(actions)
            steps+=1
            checkpoint(self.env.manager)
            return answer
        self.env.step=step
    fight.Fight.__init__=initialized
    completed=False
    try:
        fallback_validate.main()
        completed=True
    finally:
        fight.Fight.__init__=original_init
        for cls,name,original in reversed(restorations):setattr(cls,name,original)
        checkpoint(manager,final=True,completed=completed)


if __name__=='__main__':main()
