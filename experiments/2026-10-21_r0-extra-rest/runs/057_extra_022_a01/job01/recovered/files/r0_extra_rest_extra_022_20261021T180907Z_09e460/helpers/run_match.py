"""Kaggle Python3.10専用。1カードにつきfresh process、coldもwarmupなし。"""
import importlib
import os
from pathlib import Path
import random
import resource
import runpy
import sys
import time

from evidence import Budget, Stream, native, read, rng, save, sha
from native_hooks import NativeHooks
from truth import Truth


class ColdPrefixComplete(BaseException): pass


def main():
    assert sys.version_info[:2] == (3, 10)
    dest, card_path, spec_path = map(Path, sys.argv[1:])
    card, spec = read(card_path), read(spec_path)
    seed = card['seed']
    assert os.environ['PYTHONHASHSEED'] == str(seed)
    assert card['phase'] == 'pilot' and card['variant'] in ('L50', 'NR1')
    os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:4])
    import numpy as np
    import torch
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    # 元ZIPが設定するCPU thread/samplingを維持。deterministic等を追加設定しない。
    for package, files in [('FinalL50', spec['l50_files']), ('H4', spec['archives']['H4']['members'])]:
        assert {p.name: sha(p) for p in Path(package).iterdir() if p.is_file()} == files
    import src.fight as fight
    import src.validator as validator
    prior_bytes=sum(p.stat().st_size for p in spec_path.parent.rglob('*') if p.is_file())
    # native traceの128 MiBとログ/manifest領域を先に確保。gzip前の量で上界を置く。
    remaining=2*1024**3-prior_bytes-144*1024**2
    assert remaining > 0, 'campaign output budget has no room for this card'
    budget = Budget(dest,limit=remaining,reserve=10*1024**3+128*1024**2)
    common, decisions = Stream(dest/'common.jsonl.gz', budget), Stream(dest/'decisions.jsonl.gz', budget)
    hooks = NativeHooks(True, common, decisions, live=card['variant'] == 'NR1')
    truth = Truth(dest, budget)
    teams = {card['color']: card['focal'], 'Blue' if card['color'] == 'Red' else 'Red': card['opponent']}
    packages = {kind: 'FinalL50' if kind == 'L50' else 'H4' for kind in set(teams.values()) if kind != 'BenchMark'}
    construction_seconds = [0.]
    for package in set(packages.values()):
        module = importlib.import_module(package); factory = module.getUserPolicy
        def measured_factory(*args, original=factory, **kwargs):
            started = time.perf_counter()
            try: return original(*args, **kwargs)
            finally: construction_seconds[0] += time.perf_counter()-started
        module.getUserPolicy = measured_factory
    original_info = validator.make_match_info
    def fixed_info(*args, **kwargs):
        value = original_info(*args, **kwargs); value['seed'] = seed; return value
    validator.make_match_info = fixed_info
    install_started=time.perf_counter()
    hooks.install(packages)
    installation_seconds=time.perf_counter()-install_started
    times = dict(Red=[], Blue=[]); conservative = dict(Red=[], Blue=[])
    initial_rng = rng()
    original_init, original_action = fight.Fight.__init__, fight.wrap_get_action_from_obs
    setup_seconds = installation_seconds
    cycle_times = {}
    serialization_at = [0.]
    event_at = [0.]
    def measured(args, limit):
        assert limit == 3.0
        started = time.perf_counter()
        try: return original_action(args, limit)
        finally:
            elapsed = time.perf_counter()-started
            times[args[-1]].append(elapsed); cycle_times[args[-1]] = elapsed
    def instrumented_init(instance, config):
        original_init(instance, dict(config, seed=seed))
        reset, step = instance.env.reset, instance.env.step
        def observed_reset(*args, **kwargs):
            nonlocal setup_seconds
            hooks.reset()
            answer = reset(*args, **kwargs)
            started = time.perf_counter()
            truth.reset(instance.env.manager, instance.matchInfo)
            common.write(dict(kind='reset_rng', rng=rng()))
            # 初期真値書出しをcoldに加算。元の環境生成時間はPolicy制限へ混ぜない。
            setup_seconds += time.perf_counter()-started
            return answer
        def observed_step(actions):
            nonlocal setup_seconds
            before = float(instance.env.manager.getElapsedTime()); saved_actions = native(actions)
            common.write(dict(kind='actions', time=before, actions=saved_actions, rng=rng()))
            answer = step(actions)
            started = time.perf_counter()
            truth.step(instance.env.manager, saved_actions, before)
            common.write(dict(kind='after_step_rng', time=before, rng=rng()))
            serialize = time.perf_counter()-started
            total_stream_seconds = common.seconds+decisions.seconds+truth.events.seconds
            stream_extra = total_stream_seconds-serialization_at[0]
            event_extra = truth.event_seconds-event_at[0]
            for color, elapsed in cycle_times.items():
                # 元makeObs/deploy/control全体と全陣営の真値保存を加算する上界。
                conservative[color].append(elapsed+hooks.native_seconds[color]+serialize+setup_seconds+
                    stream_extra+event_extra+construction_seconds[0])
            hooks.native_seconds = dict(Red=0., Blue=0.); cycle_times.clear(); setup_seconds = 0.
            serialization_at[0] = total_stream_seconds; event_at[0] = truth.event_seconds; construction_seconds[0] = 0.
            if card['phase'] == 'cold_prefix': raise ColdPrefixComplete()
            return answer
        instance.env.reset, instance.env.step = observed_reset, observed_step
    fight.Fight.__init__, fight.wrap_get_action_from_obs = instrumented_init, measured
    completed, failure = False, None
    try:
        sys.argv = ['validate.py', '--myagent-module-path', 'FinalL50' if card['focal'] == 'L50' else 'H4',
            '--opponent-module-path', {'L50':'FinalL50','H4':'H4','BenchMark':'Agents/BenchMark'}[card['opponent']],
            '--color', card['color'], '--num-validation', '1', '--make-log', '0',
            '--time-out', '3.0', '--memory-limit', '7.5', '--result-dir', str(dest)]
        try:
            runpy.run_path('validate.py', run_name='__main__')
        except ColdPrefixComplete:
            assert card['phase'] == 'cold_prefix'
        completed = True
    except BaseException as exc:
        failure = type(exc).__name__+': '+str(exc)
        raise
    finally:
        truth.close(completed)
        streams = [common.close(), decisions.close()]
        cpuinfo = Path('/proc/cpuinfo').read_text()
        identity = {k: sorted({line.split(':', 1)[1].strip() for line in cpuinfo.splitlines()
                              if line.startswith(k+'\t') or line.startswith(k+' ')})
                    for k in ('vendor_id', 'model name', 'flags', 'cpu family', 'model', 'stepping')}
        save(dest/'metrics.json', dict(completed=completed, failure=failure, card=card, seed=seed,
            distribution_version='1.1.0', python_version=list(sys.version_info[:3]), python_executable=sys.executable,
            peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
            cpu_affinity=sorted(os.sched_getaffinity(0)), cpu_identity=identity,
            worker_session=os.environ['LOSS_DIAGNOSTICS_SESSION'],
            torch_config=torch.__config__.show(), team_action_seconds=times,
            torch_threads=torch.get_num_threads(),torch_interop_threads=torch.get_num_interop_threads(),
            deterministic_algorithms=torch.are_deterministic_algorithms_enabled(),
            conservative_team_seconds=conservative, includes_first_model_load=True, model_warmup=False,
            streams=streams, initial_rng=initial_rng, final_rng=rng(),
            cpp_rng_internal_state_captured=False, simulator_seed=seed,
            cpp_rng_note='固定seed/初期設定/全サンプル物理軌跡を照合。C++内部乱数状態の直接取得は未実装。',
            pending_deploy_records=len(hooks.pending), performance_samples_added=0,
            shadow_only=card['variant'] == 'L50', live_nr1=card['variant'] == 'NR1'))


if __name__ == '__main__': main()
