"""Kaggle-only measurement hooks. Baseline decision stream stays unchanged."""
import gzip
import hashlib
import importlib
from pathlib import Path
import time

from experiment_runtime import Runtime, install as install_baseline, plain
from shadow_core import measure, summarize_record
from trace_io import ReferenceNormalizer, encoded, save


class JsonStream:
    def __init__(self, path):
        self.path = Path(path)
        self.stream = gzip.open(path, 'wb', compresslevel=1)
        self.digest = hashlib.sha256()
        self.rows = self.size = 0

    def write(self, data):
        line = encoded(data) + b'\n'
        if self.size + len(line) > 128 * 1024**2:
            raise RuntimeError('shadow sidecar exceeds 128 MiB per match')
        self.stream.write(line)
        self.stream.flush()
        self.digest.update(line)
        self.rows += 1
        self.size += len(line)

    def close(self):
        self.stream.close()
        return dict(file=self.path.name, records=self.rows,
                    uncompressed_bytes=self.size, sha256=self.digest.hexdigest())


class ShadowRuntime(Runtime):
    def __init__(self, dest, recorder, enabled, rng_digest, own_color):
        super().__init__(dest, 'A', recorder)
        self.enabled = enabled
        assert own_color in ('Red','Blue')
        self.own_color = own_color
        self.rng_digest = rng_digest
        # Sidecar CRS labels must never affect the original decision stream's labels.
        self.shadow_normalizer = ReferenceNormalizer()
        self.shadow_normalizer.ids = recorder.ids
        self.context = None
        self.range_cache = {}
        self.shadow_pending = {}
        self.shadow_stream = JsonStream(Path(dest)/'shadow_gates.jsonl.gz') if enabled else None
        self.pipeline_stream = JsonStream(Path(dest)/'weapon_pipeline.jsonl.gz') if enabled else None
        self.max_seconds = 0.
        self.extra_calls = self.opportunity_rows = self.candidate_rows = 0
        self.pipeline_missing = 0

    def begin_deploy(self, agent, action):
        super().begin_deploy(agent, action)
        if not self.enabled:
            return
        name = agent.getFullName()
        assert name not in self.shadow_pending
        row = measure(agent, action[0], self.range_cache[name], plain, self.rng_digest)
        row.update(time=float(agent.manager.getElapsedTime()), agent=name,
                   asset=list(agent.parents.values())[0].getFullName())
        self.shadow_pending[name] = row
        self.max_seconds = max(self.max_seconds, row['measurement_seconds'])
        self.extra_calls += row['extra_launchable_calls']

    def flush(self, action_time, actions):
        if self.enabled:
            assert self.shadow_pending.keys() == self.pending.keys()
            for name, normal in self.pending.items():
                # Runtime.flush adds this field; reproduce its value without changing its row.
                gates = normal['gates']
                normal_view = dict(normal, not_evaluated_gates=[k for k in (
                    'target_requested','track_available','launchable','simultaneous_ok',
                    'r_norm','range_ok','elapsed_since_shot','interval_ok') if k not in gates])
                row = summarize_record(self.shadow_pending[name], normal_view)
                self.opportunity_rows += row['h1_has_alternative']
                self.candidate_rows += len(row['candidates'])
                self.shadow_stream.write(self.shadow_normalizer.normalize(row))
        super().flush(action_time, actions)
        self.shadow_pending.clear()

    def pipeline(self, manager, phase):
        if not self.enabled:
            return
        started = time.perf_counter()
        rng_before = self.rng_digest()
        records = []
        for weak in manager.getAssets():
            fighter = weak()
            if not isinstance(fighter, self.recorder.fighter_type):
                continue
            if fighter.getTeam() != self.own_color:
                continue
            name = fighter.getFullName()
            if not name.rsplit('/',1)[-1].startswith(fighter.getTeam()+'F'):
                continue
            row = dict(asset=name, alive=bool(fighter.isAlive()),
                remaining_missiles=int(fighter.remMsls), next_missile=int(fighter.nextMsl),
                queue_available=False, queue=None, capacity=None)
            tracks = getattr(fighter,'track',None)
            row['tracked_truths'] = [str(t.truth) for t in tracks] if tracks is not None else None
            controllers = fighter.controllers
            weak_pilot = controllers.get('HumanIntervention')
            pilot = weak_pilot() if weak_pilot is not None else None
            if pilot is not None and hasattr(pilot, 'recognizedShotCommands'):
                queue = []
                for stamp, target in pilot.recognizedShotCommands:
                    age = float(manager.getTime() - stamp)
                    target = plain(target)
                    tracked = (str(target.get('truth')) in row['tracked_truths']
                        if isinstance(target,dict) and row['tracked_truths'] is not None else None)
                    queue.append(dict(recognized_time_s=float(manager.getElapsedTime())-age,
                        age_s=age, target=target, tracked_at_sample=tracked))
                row.update(queue_available=True, queue=queue, capacity=int(pilot.capacity))
            else:
                self.pipeline_missing += 1
            commands = plain(fighter.commands)
            row['commands_available'] = isinstance(commands,dict)
            from_agent = commands.get('fromAgent') if isinstance(commands,dict) else None
            row['from_agent_weapon'] = from_agent.get('weapon') if isinstance(from_agent,dict) else None
            row['controller_weapon'] = commands.get('weapon') if isinstance(commands,dict) else None
            records.append(row)
        self.pipeline_stream.write(self.shadow_normalizer.normalize(dict(time=float(manager.getElapsedTime()),
            phase=phase, sample_interval_s=3, fighters=records)))
        assert self.rng_digest() == rng_before, 'pipeline recording consumed RNG'
        assert time.perf_counter()-started <= 1., 'pipeline diagnostic time cap exceeded'

    def close(self, completed):
        super().close(completed)
        sidecars = [s.close() for s in (self.shadow_stream,self.pipeline_stream) if s is not None]
        if self.enabled:
            save(self.dest/'shadow_coordinate_ids.json',self.shadow_normalizer.mapping())
        save(self.dest/'shadow_manifest.json', dict(schema=1, completed=completed, enabled=self.enabled,
            mode='shadow' if self.enabled else 'baseline', streams=sidecars,
            max_measurement_seconds=self.max_seconds, extra_launchable_calls=self.extra_calls,
            extra_range_calls=0, candidate_rows=self.candidate_rows,
            opportunity_rows=self.opportunity_rows, pipeline_missing_samples=self.pipeline_missing,
            normal_variant='A', action_changes=0, queue_sample_interval_s=3,
            selected_numeric_tolerance=dict(relative=1e-12, absolute=1e-12),
            note='Queue/commands sampled after reset/each 3s step; no engine command IDs or continuous approval trace. Missing queue is unknown. No hit/crash cause inference.'))


def install(runtime):
    counts = install_baseline(runtime)
    if not runtime.enabled:
        return dict(baseline_taps=counts, shadow_enabled=False)
    module = importlib.import_module('SubmissionAgent.R8ContestPyAgentSample01')
    agent_cls = module.R8ContestPyAgentSample01
    original_make_obs = agent_cls.makeObs
    original_range = module.calcRNorm

    def ranged(parent, motion, track, shooter_head_on):
        answer = original_range(parent, motion, track, shooter_head_on)
        context = runtime.context
        if (context is not None and parent.getFullName() == list(context.parents.values())[0].getFullName()
                and motion is context.ourMotion[0] and shooter_head_on is False):
            name = context.getFullName()
            identity = str(track.truth)
            assert identity not in runtime.range_cache[name], 'duplicate own range observation'
            runtime.range_cache[name][identity] = float(answer)
        return answer

    def observed(self):
        assert runtime.context is None
        runtime.context = self
        runtime.range_cache[self.getFullName()] = {}
        try:
            return original_make_obs(self)
        finally:
            runtime.context = None

    module.calcRNorm = ranged
    agent_cls.makeObs = observed
    return dict(baseline_taps=counts, shadow_enabled=True,
        raw_range_source='tap existing makeObs calcRNorm for own MotionState', max_extra_launchable_calls=5)
