"""EP2-only deploy adapter; the original 30 helpers remain immutable.

TF1 is only the legacy logging schema for target-only actions. Its selection
rule is replaced here for EP2; it is never enabled as an additional fallback.
"""
import ast
import copy
import inspect
from pathlib import Path

import fallback_runtime as original
from fallback_runtime import FallbackRuntime, install
from selection_probe import choose
from trace_io import encoded, save
from shadow_runtime import JsonStream


def internal_variant(mode):
    assert mode in ('A_reference', 'EP2_readonly', 'A', 'EP2')
    return 'TF1' if mode == 'EP2' else 'A'


class Ep2Runtime(FallbackRuntime):
    def __init__(self, dest, recorder, variant, rng_digest, own_color):
        super().__init__(dest, recorder, internal_variant(variant), rng_digest, own_color)
        self.mode = variant
        self.ep2_stream = JsonStream(Path(dest)/'ep2.jsonl.gz') if variant != 'A_reference' else None
        self.ep2_pending = {}
        self.ep2_records = self.ep2_proposals = 0

    def select(self, measurement, agent):
        name = agent.getFullName()
        legacy = original.choose(measurement, original.observed_missiles(agent.ourObservables[0], original.plain))
        if self.ep2_stream is None:
            return legacy
        # The observation was copied by the original makeObs hook, in the same
        # local CRS as lastTrackInfo. No simulator-truth geometry is read here.
        view = self.views[name]
        observation = {k:view[k] for k in ('time', 'parent', 'friends', 'enemy_tracks')}
        assert observation['time'] == self.cache_time[name]
        inputs = dict(requested_index=measurement['requested_index'], candidates=measurement['candidates'])
        before = encoded([inputs, observation])
        decision = choose(inputs, observation)
        assert encoded([inputs, observation]) == before, 'EP2 modified observed inputs'
        if decision['reason'] in ('escort_dead', 'no_closing_eligible_preserve_original'):
            assert decision['chosen_target'] is None and not decision['changed']
        self.ep2_pending[name] = dict(time=view['time'], agent=name, asset=view['parent'],
            mode=self.mode, observation=copy.deepcopy(observation), decision=copy.deepcopy(decision),
            inputs_unchanged=True)
        self.ep2_proposals += decision['changed']
        return decision if self.mode == 'EP2' else legacy

    def flush(self, action_time, actions):
        if self.ep2_stream is not None:
            assert self.ep2_pending.keys() == self.pending.keys()
            for name, value in self.ep2_pending.items():
                row = self.fallback_pending[name]
                value.update(raw_nn_action=row['raw_nn_action'], effective_deploy_action=row['effective_deploy_action'],
                    changed=row['changed'], effective_gates=copy.deepcopy(self.pending[name]['gates']))
                if value['decision']['reason'] in ('escort_dead', 'no_closing_eligible_preserve_original'):
                    assert value['effective_deploy_action'] == value['raw_nn_action'] and not value['changed']
                self.ep2_stream.write(self.shadow_normalizer.normalize(value))
                self.ep2_records += 1
        super().flush(action_time, actions)
        self.ep2_pending.clear()

    def close(self, completed):
        super().close(completed)
        streams = [self.ep2_stream.close()] if self.ep2_stream is not None else []
        save(self.dest/'ep2_manifest.json', dict(schema=1, completed=completed, mode=self.mode,
            original_instrumentation_variant=self.variant, streams=streams, records=self.ep2_records,
            proposed_changes=self.ep2_proposals, active=self.mode == 'EP2',
            geometry_source='existing Actor makeObs local-CRS friendly motion and enemy tracks',
            enemy_roles_used=False, additional_fallback_enabled=False, original_helpers_unchanged=True))


def make_begin_deploy():
    source = inspect.getsource(FallbackRuntime.begin_deploy)
    import textwrap
    source = textwrap.dedent(source)
    old = 'decision = choose(measurement, missiles)'
    assert source.count(old) == 1
    source = source.replace(old, 'decision = self.select(measurement, agent)')
    function = ast.parse(source).body[0]
    # A copied function with zero-argument super needs the original class cell.
    calls = [n for n in ast.walk(function) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'super']
    assert len(calls) == 1 and not calls[0].args
    calls[0].args = [ast.Name(id='FallbackRuntime', ctx=ast.Load()), ast.Name(id='self', ctx=ast.Load())]
    namespace = dict(original.__dict__)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[])),
                 'fallback_runtime#EP2-selection-only', 'exec'), namespace)
    return namespace['begin_deploy']


Ep2Runtime.begin_deploy = make_begin_deploy()
