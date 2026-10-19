"""既存のcold計測/NN/物理記録を維持して、同じR0の通常/詳細を実行。Kaggleのみ。"""
import copy
import os
from pathlib import Path
import runpy
import sys


def main():
    if sys.version_info[:2] != (3, 10) or sys.platform != 'linux':
        raise RuntimeError('Kaggle Linux Python3.10 only; no local native execution')
    runtime, dest, card, specfile, bindingfile, mode = sys.argv[1:]
    if mode not in ('baseline', 'detail'):
        raise ValueError('unexpected D0 mode')
    runtime, dest = Path(runtime).resolve(), Path(dest).resolve()
    sys.path.insert(0, str(runtime))
    from evidence import Budget, Stream, read, save, sha
    from reward_probe import Probe, validate_binding
    binding, spec = read(bindingfile), read(specfile)
    validate_binding(binding)
    if sha(bindingfile) != spec['reward_binding_sha256']:
        raise ValueError('D0 binding changed')
    for name, pin in binding['runtime_helpers'].items():
        if sha(runtime / name) != pin:
            raise ValueError('inherited worker helper changed: ' + name)
    for name, pin in binding['probe_sources'].items():
        if sha(Path(__file__).parent / name) != pin:
            raise ValueError('probe implementation changed: ' + name)
    budget = Budget(dest, limit=spec['remaining_output_bytes'], reserve=10 * 1024**3 + 128 * 1024**2)
    common = Stream(dest / 'reward_common.jsonl.gz', budget)
    detail = Stream(dest / 'reward_components.jsonl.gz', budget)
    probe = Probe(mode == 'detail', common, detail, binding)
    import src.fight as fight
    builder = fight.wrapEnvForTwoTeamCombatMatchMaking

    def observed_builder(base):
        wrapped = builder(base)

        class D0Environment(wrapped):
            def __init__(self, context):
                context = copy.deepcopy(context)
                if not isinstance(context['config'], list):
                    raise ValueError('unexpected Fight config layout')
                context['config'].append(probe.register())
                super().__init__(context)

            def step(self, action):
                result = super().step(action)
                probe.step(self.manager, result[1])
                return result

        return D0Environment

    fight.wrapEnvForTwoTeamCombatMatchMaking = observed_builder
    completed, failure = False, None
    try:
        sys.argv = [str(runtime / 'pool_worker.py'), str(dest), card, specfile]
        runpy.run_path(str(runtime / 'pool_worker.py'), run_name='__main__')
        completed = read(dest / 'metrics.json')['completed']
    except BaseException as exc:
        failure = type(exc).__name__ + ': ' + str(exc)
        raise
    finally:
        reports = [common.close(), detail.close()]
        save(dest / 'reward_metrics.json', dict(completed=completed, failure=failure, mode=mode,
             binding_sha256=sha(bindingfile), frames=probe.frames, component_receipts=probe.receipts,
             streams=reports, native_class_substitution=(mode == 'detail'), active_R0_in_both_modes=True,
             original_native_call_contract='one base invocation per overridden callback', performance_samples_added=0))


if __name__ == '__main__':
    main()
