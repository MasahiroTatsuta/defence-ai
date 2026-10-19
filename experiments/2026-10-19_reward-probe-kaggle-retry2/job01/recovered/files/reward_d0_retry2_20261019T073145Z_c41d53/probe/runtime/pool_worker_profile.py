"""Kaggle Python3.10のみ。各カードfresh process、両側別パッケージ、cold込み計測。"""
import importlib
import os
from pathlib import Path
import random
import resource
import runpy
import sys
import time
from evidence import Budget,Stream,native,read,rng,save,sha
from native_hooks_profile import NativeHooks
from truth_profile import Truth
from frozen_policy import FrozenL50Policy
from timing_components import components,instrument_stream


def main():
    if sys.version_info[:2]!=(3,10): raise RuntimeError('Python3.10 worker required')
    dest,card_path,spec_path=map(Path,sys.argv[1:])
    card,spec=read(card_path),read(spec_path)
    seed=card['seed']
    if os.environ.get('PYTHONHASHSEED')!=str(seed) or os.environ.get('CUDA_VISIBLE_DEVICES')!='':
        raise RuntimeError('CPU/hash seed environment mismatch')
    os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4])
    import numpy as np
    import torch
    random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
    for package,pins in spec['projection'].items():
        if {p.name:sha(p) for p in Path(package).iterdir() if p.is_file()}!=pins:
            raise ValueError('package projection mismatch')
    import src.fight as fight
    import src.validator as validator
    budget=Budget(dest,limit=spec['remaining_output_bytes'],reserve=10*1024**3+128*1024**2)
    common=Stream(dest/'common.jsonl.gz',budget);decisions=Stream(dest/'decisions.jsonl.gz',budget)
    live=card['variant']=='NR1'
    focal=NativeHooks(live,common,decisions,live=live)
    opponent=NativeHooks(False,common,decisions)
    hooks=[focal,opponent]
    truth=Truth(dest,budget)
    for stream in (common,decisions,truth.events):instrument_stream(stream)
    op=card['opponent'];oppackage={'FrozenL50':'PoolOpponent','H4':'H4','BenchMark':'Agents.BenchMark'}[op]
    packages=['PoolFocal']+([oppackage] if op!='BenchMark' else [])
    construction=[0.];construction_intervals=[]
    adapter=card['stage']=='adapter_baseline' and op=='FrozenL50' and card['variant']!='original_C0_opponent'
    for package in packages:
        module=importlib.import_module(package);factory=module.getUserPolicy
        def measured_factory(*args,original=factory,wrap=adapter and package=='PoolOpponent',label=package,**kwargs):
            started=time.perf_counter()
            try:
                if wrap:
                    if kwargs or len(args)>1: raise ValueError('Policy factory contract changed')
                    return FrozenL50Policy(original,args[0] if args else None)
                return original(*args,**kwargs)
            finally:
                ended=time.perf_counter();construction[0]+=ended-started
                construction_intervals.append(dict(kind='factory',package=label,start=started,end=ended))
        module.getUserPolicy=measured_factory
    started=time.perf_counter()
    focal.install({'L50':'PoolFocal'})
    if op!='BenchMark': opponent.install({'L50' if op=='FrozenL50' else 'H4':oppackage})
    setup=time.perf_counter()-started
    setup_intervals=[dict(kind='install',start=started,end=started+setup)]
    initial_rng=rng()
    original_info=validator.make_match_info
    def fixed_info(*args,**kwargs):
        value=original_info(*args,**kwargs);value['seed']=seed;return value
    validator.make_match_info=fixed_info
    original_init,original_action=fight.Fight.__init__,fight.wrap_get_action_from_obs
    times=dict(Red=[],Blue=[]);conservative=dict(Red=[],Blue=[]);breakdown=dict(Red=[],Blue=[]);cycle={};stream_at=[0.];event_at=[0.];action_intervals=dict(Red=[],Blue=[])
    def measured(args,limit):
        if limit!=3.0: raise ValueError('action limit changed')
        started=time.perf_counter()
        try: return original_action(args,limit)
        finally:
            elapsed=time.perf_counter()-started
            times[args[-1]].append(elapsed);cycle[args[-1]]=elapsed
            action_intervals[args[-1]].append(dict(kind='official_action',start=started,end=started+elapsed))
    def instrumented_init(instance,config):
        original_init(instance,dict(config,seed=seed))
        reset,step=instance.env.reset,instance.env.step
        def observed_reset(*args,**kwargs):
            nonlocal setup
            for hook in hooks:
                hook.reset();hook.profile_phase="reset"
            answer=reset(*args,**kwargs)
            for hook in hooks:hook.profile_phase="between_actions"
            started=time.perf_counter();truth.reset(instance.env.manager,instance.matchInfo)
            common.write(dict(kind='reset_rng',rng=rng()))
            ended=time.perf_counter();setup+=ended-started
            setup_intervals.append(dict(kind='truth_reset',start=started,end=ended))
            return answer
        def observed_step(actions):
            nonlocal setup
            before=float(instance.env.manager.getElapsedTime());saved=native(actions)
            common.write(dict(kind='actions',time=before,actions=saved,rng=rng()))
            for hook in hooks:hook.profile_phase="step"
            answer=step(actions)
            for hook in hooks:hook.profile_phase="between_actions"
            started=time.perf_counter();truth.step(instance.env.manager,saved,before)
            common.write(dict(kind='after_step_rng',time=before,rng=rng()))
            serialize=time.perf_counter()-started
            trace_interval=dict(kind='truth_after_step',start=started,end=started+serialize)
            stream_total=common.seconds+decisions.seconds+truth.events.seconds
            size=sum(p.stat().st_size for p in dest.rglob('*') if p.is_file())
            if size+1024**2>spec['match_output_cap_bytes']:
                raise RuntimeError('compressed match output lease exhausted')
            for color,elapsed in cycle.items():
                ledger_started=time.perf_counter()
                row=components(elapsed,sum(h.native_seconds[color] for h in hooks),serialize,setup,
                    stream_total-stream_at[0],truth.event_seconds-event_at[0],construction[0])
                row['component_sum']=row['legacy_upper_bound']
                row['legacy_upper_bound']=elapsed+sum(h.native_seconds[color] for h in hooks)+serialize+setup+stream_total-stream_at[0]+truth.event_seconds-event_at[0]+construction[0]
                row['under_unchanged_three_seconds']=row['legacy_upper_bound']<3.0
                row['callback_intervals']=[r for h in hooks for r in h.profile_callback_intervals if r['team']==color]
                row['native_original_intervals']=[r for h in hooks for r in h.profile_original_intervals if r['team']==color]
                row['official_interval']=action_intervals[color][-1]
                row['setup_intervals']=list(setup_intervals)
                row['construction_intervals']=list(construction_intervals)
                row['stream_intervals']=[r for stream in (common,decisions,truth.events) for r in stream.profile_intervals]
                row['event_intervals']=list(truth.profile_event_intervals)
                row['trace_interval']=trace_interval
                row['decomposition_bookkeeping_seconds']=time.perf_counter()-ledger_started
                row['bookkeeping_interval']=dict(kind='ledger',start=ledger_started,end=time.perf_counter())
                breakdown[color].append(row)
                conservative[color].append(row['legacy_upper_bound']+row['decomposition_bookkeeping_seconds'])
            for hook in hooks: hook.native_seconds=dict(Red=0.,Blue=0.)
            for hook in hooks:
                hook.profile_callback_intervals.clear();hook.profile_original_intervals.clear()
            for stream in (common,decisions,truth.events):stream.profile_intervals.clear()
            construction_intervals.clear();setup_intervals.clear();truth.profile_event_intervals.clear()
            cycle.clear();setup=0.;construction[0]=0.
            stream_at[0]=stream_total;event_at[0]=truth.event_seconds
            return answer
        instance.env.reset,instance.env.step=observed_reset,observed_step
    fight.Fight.__init__,fight.wrap_get_action_from_obs=instrumented_init,measured
    completed=False;failure=None
    try:
        sys.argv=['validate.py','--myagent-module-path','PoolFocal','--opponent-module-path',oppackage.replace('.','/'),
            '--color',card['color'],'--num-validation','1','--make-log','0','--time-out','3.0',
            '--memory-limit','7.5','--result-dir',str(dest)]
        runpy.run_path('validate.py',run_name='__main__');completed=True
    except BaseException as exc:
        failure=type(exc).__name__+': '+str(exc);raise
    finally:
        truth.close(completed)
        streams=[common.close(),decisions.close()]
        cpuinfo=Path('/proc/cpuinfo').read_text()
        identity={k:sorted({line.split(':',1)[1].strip() for line in cpuinfo.splitlines()
                    if line.startswith(k+'\t') or line.startswith(k+' ')})
                  for k in ('vendor_id','model name','flags','cpu family','model','stepping')}
        save(dest/'metrics.json',dict(completed=completed,failure=failure,card=card,seed=seed,
            distribution_version='1.1.0',python_version=list(sys.version_info[:3]),python_executable=sys.executable,
            peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
            cpu_affinity=sorted(os.sched_getaffinity(0)),cpu_identity=identity,
            worker_session=os.environ['POOL_SESSION'],torch_config=torch.__config__.show(),
            torch_threads=torch.get_num_threads(),torch_interop_threads=torch.get_num_interop_threads(),
            deterministic_algorithms=torch.are_deterministic_algorithms_enabled(),
            team_action_seconds=times,conservative_team_seconds=conservative,timing_component_seconds=breakdown,
            includes_first_model_load=True,model_warmup=False,streams=streams,initial_rng=initial_rng,final_rng=rng(),
            pending_deploy_records=sum(len(h.pending) for h in hooks),performance_samples_added=0,
            cpp_rng_internal_state_captured=False,adapter_opponent=adapter,live_nr1=live,
            projection_sha256=spec['projection'],focal_color=card['color'],opponent_kind=op))


if __name__=='__main__': main()
