"""Experimental deploy adapter. NN output remains the environment's raw action."""
import ast
import copy
import importlib
from pathlib import Path
import time

from experiment_runtime import Runtime, install as install_baseline, plain
from instrument_deploy import instrument
from shadow_core import measure
from shadow_runtime import JsonStream, ShadowRuntime
from fallback_core import observed_missiles, choose, apply
from trace_io import ReferenceNormalizer, native, save


class FallbackRuntime(Runtime):
    def __init__(self, dest, recorder, variant, rng_digest, own_color):
        assert variant in ('A', 'TF1') and own_color in ('Red', 'Blue')
        super().__init__(dest, 'A', recorder)
        self.variant = variant
        self.rng_digest = rng_digest
        self.own_color = own_color
        self.enabled = True  # Both variants get the same read-only diagnostic hooks.
        self.shadow_normalizer = ReferenceNormalizer()
        self.shadow_normalizer.ids = recorder.ids
        self.pipeline_stream = JsonStream(Path(dest)/'weapon_pipeline.jsonl.gz')
        self.fallback_stream = JsonStream(Path(dest)/'fallback.jsonl.gz')
        self.context = None
        self.range_cache = {}
        self.cache_time = {}
        self.fallback_pending = {}
        self.compute_seconds = []
        self.step_seconds = 0.
        self.max_seconds = 0.
        self.pipeline_missing = 0
        self.opportunities = self.extra_calls = 0
        self.first_change = None

    pipeline = ShadowRuntime.pipeline

    def after_policy(self, action, done, name, space):
        variant = self.variant
        self.variant = 'A'
        try:
            result = super().after_policy(action, done, name, space)
        finally:
            self.variant = variant
        if not done:
            self.pending[name]['variant'] = variant
        return result

    def begin_deploy(self, agent, action):
        started = time.perf_counter()
        name = agent.getFullName()
        assert name not in self.fallback_pending
        assert self.cache_time[name] == float(agent.manager.getElapsedTime()), 'stale observation cache'
        assert set(self.range_cache[name]) == {str(t.truth) for t in agent.lastTrackInfo}, 'range cache/track mismatch'
        for field, value in action[0].items():
            assert agent.action_mask[0][field][value] > 0, 'raw NN action masked before TF1'
        super().begin_deploy(agent, action)
        rng_before = self.rng_digest()
        measurement = measure(agent, action[0], self.range_cache[name], plain, self.rng_digest)
        missiles = observed_missiles(agent.ourObservables[0], plain)
        assert len(missiles) == (measurement['candidates'][0]['flying_missiles']
            if measurement['candidates'] else sum(1 for _ in missiles))
        decision = choose(measurement, missiles)
        effective = apply(action, decision, self.variant == 'TF1')
        assert self.rng_digest() == rng_before, 'adapter consumed RNG'
        changed = native(action) != native(effective)
        record = self.pending[name]
        if self.variant == 'TF1':
            record.update(effective_deploy_action=native(effective), changed=changed,
                reason='target_fallback' if changed else 'baseline')
            target = int(effective[0]['target'])-1
            record['selected_target'] = plain(agent.lastTrackInfo[target].to_json()) if 0 <= target < len(agent.lastTrackInfo) else None
        if changed:
            self.changed_actions += 1
            if self.first_change is None:
                self.first_change = record['time']
        self.opportunities += decision['chosen_target'] is not None
        self.extra_calls += measurement['extra_launchable_calls']
        row = dict(measurement, time=record['time'], agent=name,
            asset=list(agent.parents.values())[0].getFullName(), own_observed_missiles=missiles,
            decision=decision, raw_nn_action=native(action), effective_deploy_action=native(effective),
            changed=changed, variant=self.variant, rng_before_sha256=rng_before)
        elapsed = time.perf_counter()-started
        assert elapsed <= .25, 'TF1 diagnostic compute budget exceeded'
        row['adapter_seconds'] = elapsed
        self.max_seconds = max(self.max_seconds, elapsed)
        self.step_seconds += elapsed
        self.fallback_pending[name] = row
        return effective

    def flush(self, action_time, actions):
        assert self.fallback_pending.keys() == self.pending.keys()
        for name, row in self.fallback_pending.items():
            normal = self.pending[name]
            index = row['effective_deploy_action'][0]['target']-1
            selected = next((c for c in row['candidates'] if c['index'] == index), None)
            if selected is not None:
                for gate in ('launchable','simultaneous_ok','range_ok','interval_ok'):
                    if gate in normal['gates']:
                        assert selected['gates'][gate] == normal['gates'][gate], gate
                if 'r_norm' in normal['gates']:
                    import math
                    assert math.isclose(selected['r_norm'], normal['gates']['r_norm'], rel_tol=1e-12, abs_tol=1e-12)
            if row['changed']:
                assert normal['gates']['fire_accepted'], 'reselected target did not pass actual deploy'
            row['effective_gates'] = copy.deepcopy(normal['gates'])
            self.fallback_stream.write(self.shadow_normalizer.normalize(row))
        super().flush(action_time, actions)
        self.compute_seconds.append(self.step_seconds)
        self.step_seconds = 0.
        self.fallback_pending.clear()

    def close(self, completed):
        super().close(completed)
        streams = [self.fallback_stream.close(), self.pipeline_stream.close()]
        save(self.dest/'fallback_coordinate_ids.json', self.shadow_normalizer.mapping())
        save(self.dest/'fallback_manifest.json', dict(schema=1, completed=completed,
            variant=self.variant, streams=streams, max_adapter_seconds=self.max_seconds,
            step_adapter_seconds=self.compute_seconds, extra_range_calls=0,
            extra_launchable_calls=self.extra_calls, opportunities=self.opportunities,
            changed_actions=self.changed_actions, first_change_time=self.first_change,
            pipeline_missing_samples=self.pipeline_missing, input_source='current own observables only'))


def install(runtime):
    counts = install_baseline(runtime)
    module = importlib.import_module('SubmissionAgent.R8ContestPyAgentSample01')
    cls = module.R8ContestPyAgentSample01
    # Same once-only instrumented deploy; only its input binding now uses a return value.
    tree, expected = instrument(Path(module.__file__).read_text())
    fn = tree.body[0]
    assert ast.unparse(fn.body[0]) == '_guard_runtime.begin_deploy(self, action)'
    fn.body[0] = ast.parse('action = _guard_runtime.begin_deploy(self, action)').body[0]
    namespace = dict(module.__dict__, _guard_runtime=runtime)
    exec(compile(ast.fix_missing_locations(tree), module.__file__+'#TF1', 'exec'), namespace)
    cls.deploy = namespace['deploy']
    assert counts == expected
    original_obs, original_range = cls.makeObs, module.calcRNorm

    def ranged(parent, motion, track, shooter_head_on):
        result = original_range(parent, motion, track, shooter_head_on)
        context = runtime.context
        if (context is not None and parent.getFullName() == list(context.parents.values())[0].getFullName()
                and motion is context.ourMotion[0] and shooter_head_on is False):
            cache = runtime.range_cache[context.getFullName()]
            identity = str(track.truth)
            assert identity not in cache
            cache[identity] = float(result)
        return result

    def observed(self):
        assert runtime.context is None
        name = self.getFullName()
        runtime.context = self
        runtime.range_cache[name] = {}
        runtime.cache_time[name] = float(self.manager.getElapsedTime())
        try:
            return original_obs(self)
        finally:
            runtime.context = None

    module.calcRNorm, cls.makeObs = ranged, observed
    return dict(baseline_taps=counts, variant=runtime.variant, raw_nn_actions_preserved=True,
        extra_range_calls=0, max_extra_launchable_calls=5, effective_action_field='target only')
