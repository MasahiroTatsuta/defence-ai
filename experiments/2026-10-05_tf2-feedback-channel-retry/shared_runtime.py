"""Separate shared-observation sidecar; original 30 helpers remain byte-identical."""
import ast
import copy
import time
from pathlib import Path
import fallback_runtime as original
from shared_core import capture, choose_shared
from trace_io import ReferenceNormalizer, native, save
from shadow_runtime import JsonStream


def candidate_deploy():
    """Copy exactly the existing method and replace only its selection input."""
    tree = ast.parse(Path(original.__file__).read_text())
    cls = next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='FallbackRuntime')
    fn = copy.deepcopy(next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='begin_deploy'))
    changed = plumbing = 0
    for node in ast.walk(fn):
        if isinstance(node,ast.Assign) and ast.unparse(node)=='decision = choose(measurement, missiles)':
            node.value = ast.parse('choose_shared(measurement, missiles, self.shared_raw[name]["missiles"])',mode='eval').body
            changed += 1
        if isinstance(node,ast.Expr) and ast.unparse(node)=='super().begin_deploy(agent, action)':
            node.value = ast.parse('Runtime.begin_deploy(self, agent, action)').body[0].value
            plumbing += 1
    assert changed == plumbing == 1
    module = ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[]))
    ns = dict(original.__dict__,choose_shared=choose_shared)
    exec(compile(module,original.__file__+'#TF2-selection-only','exec'),ns)
    return ns['begin_deploy']


_candidate_deploy = candidate_deploy()


class SharedRuntime(original.FallbackRuntime):
    def __init__(self,dest,recorder,mode,rng_digest,own_color):
        assert mode in ('TF1','TF1S','A','TF2')
        # Legacy streams retain TF1 instrumentation schema. Candidate identity is
        # separately recorded in shared_manifest and the experiment card.
        super().__init__(dest,recorder,'A' if mode=='A' else 'TF1',rng_digest,own_color)
        self.mode = mode
        self.shared_enabled = mode != 'TF1'
        self.shared_raw = {}; self.shared_seconds = []; self.shared_step_seconds = 0.
        self.shared_max_seconds = 0.
        self.shared_stream = JsonStream(Path(dest)/'shared_missiles.jsonl.gz') if self.shared_enabled else None
        self.shared_normalizer = ReferenceNormalizer()

    def begin_deploy(self,agent,action):
        started = time.perf_counter()
        name = agent.getFullName()
        if self.shared_enabled:
            before = self.rng_digest()
            original_ids = dict(self.recorder.ids)
            row = capture(agent,original.plain)
            assert self.cache_time[name] == row['time'], 'shared cache/actor observation stale'
            self.shared_raw[name] = row
            assert before == self.rng_digest(), 'shared collection consumed RNG'
            assert original_ids == self.recorder.ids, 'shared sidecar changed original ID table'
            elapsed = time.perf_counter()-started
            assert elapsed <= .25, 'shared collection compute budget exceeded'
            self.shared_step_seconds += elapsed
            self.shared_max_seconds = max(self.shared_max_seconds,elapsed)
        return _candidate_deploy(self,agent,action) if self.mode=='TF2' else super().begin_deploy(agent,action)

    def flush(self,action_time,actions):
        if self.shared_enabled:
            assert self.shared_raw.keys()==self.pending.keys()
            self.shared_normalizer.ids = dict(self.recorder.ids)
            for name,row in self.shared_raw.items():
                row = copy.deepcopy(row)
                row.update(mode=self.mode,rng_before_sha256=self.fallback_pending[name]['rng_before_sha256'])
                for m in row['missiles']:
                    m['raw_target_uuid'] = 'UUID:'+m['target']['truth']
                self.shared_stream.write(self.shared_normalizer.normalize(row))
        super().flush(action_time,actions)
        self.shared_seconds.append(self.shared_step_seconds)
        self.shared_step_seconds = 0.
        self.shared_raw.clear()

    def close(self,completed):
        super().close(completed)
        streams = [self.shared_stream.close()] if self.shared_enabled else []
        save(self.dest/'shared_coordinate_ids.json',self.shared_normalizer.mapping())
        save(self.dest/'shared_manifest.json',dict(schema=1,completed=completed,mode=self.mode,
            original_instrumentation_variant=self.variant,enabled=self.shared_enabled,streams=streams,
            max_collection_seconds=self.shared_max_seconds,step_collection_seconds=self.shared_seconds,
            actor_input='existing agent.msls and ourObservables cache; no physical truth fed to selection',
            timestamp_source='received missile motion.time; datalink send timestamp unavailable',
            maximum_cached_missile_age_seconds=1., original_id_tables_unchanged=True))


install = original.install
