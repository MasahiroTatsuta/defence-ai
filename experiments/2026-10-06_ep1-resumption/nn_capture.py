"""Common all-forward evidence, exactly one original call and no warm-up."""
import gzip
import hashlib
import importlib
import inspect as python_inspect
from pathlib import Path

from nn_tree import encode, digest
from logits_check import layout, inspect
from trace_io import encoded, native, save


class EvidenceStream:
    def __init__(self, path):
        self.path = Path(path)
        self.stream = gzip.open(path, 'wb', compresslevel=1)
        self.count = self.size = 0
        self.sha = hashlib.sha256()

    def write(self, row):
        line = encoded(row)+b'\n'
        assert self.size+len(line) <= 512*1024**2, 'full NN evidence size limit'
        self.stream.write(line)
        self.stream.flush()
        self.sha.update(line)
        self.count += 1
        self.size += len(line)

    def close(self):
        self.stream.close()
        return dict(file=self.path.name, records=self.count, uncompressed_bytes=self.size, sha256=self.sha.hexdigest())


class Capture:
    def __init__(self, dest, runtime):
        self.dest, self.runtime = Path(dest), runtime
        self.stream = EvidenceStream(self.dest/'nn_evidence.jsonl.gz')
        self.context = None
        self.checked = self.failed = 0

    def install(self):
        import SubmissionAgent as module
        import torch
        from ASRCAISim1.plugins.HandyRLUtility.util import map_r
        policy_step, capture = module.CpuPolicy.step, self
        source = Path(python_inspect.getfile(module.CpuPolicy.__bases__[0])).read_bytes()
        (self.dest/'standalone_policy_source.py').write_bytes(source)
        self.source_sha = hashlib.sha256(source).hexdigest()
        cpuinfo = Path('/proc/cpuinfo').read_text()
        identity = {key:sorted(set(line.split(':',1)[1].strip() for line in cpuinfo.splitlines()
                    if line.startswith(key+'\t') or line.startswith(key+' ')))
                    for key in ('vendor_id','model name','flags','cpu family','model','stepping')}
        save(self.dest/'cpu_model_environment.json',dict(cpu_capability=torch.backends.cpu.get_cpu_capability(),
            torch_threads=torch.get_num_threads(), interop_threads=torch.get_num_interop_threads(),
            deterministic_algorithms=torch.are_deterministic_algorithms_enabled(), cpuinfo=cpuinfo,
            cpu_identity=identity, torch_config=torch.__config__.show()))
        cls = importlib.import_module('SubmissionAgent.R8ContestTorchNNSampleForHandyRL').R8ContestTorchNNSampleForHandyRL
        original_forward = cls.forward

        def forward(model, obs, state, seq_len=None, mask=None):
            context = capture.context
            assert context is not None and context['forward'] is None
            inputs = encode(dict(obs=obs, state=state, seq_len=seq_len, mask=mask))
            rng_before = capture.runtime.rng_digest()
            context['forward'] = dict(arguments_before=inputs,rng_before_sha256=rng_before)
            answer = original_forward(model, obs, state, seq_len, mask)
            rng_after = capture.runtime.rng_digest()
            native_obs = map_r(obs, lambda x:x.detach().numpy().squeeze(0))
            mapping = layout(native_obs, model.action_space, model.model_config, model.entity_embeds)
            logits = answer['policy'].detach().numpy().squeeze(0)
            hidden = map_r(answer['hidden'], lambda x:x.detach().numpy().squeeze(0))
            from logits_check import hidden_tree, check_hidden_tree
            values, _ = check_hidden_tree(hidden_tree(hidden))
            diagnostics = inspect(logits.tolist(), mapping, values)
            diagnostics['fixed_shapes_valid'] = logits.shape == (37,) and len(values) == 512
            if capture.checked == 0:
                save(capture.dest/'nn_model_config.json',dict(config=model.model_config,entity_keys=list(model.entity_embeds)))
            context['forward'] = dict(arguments_before=inputs,
                arguments_after=encode(dict(obs=obs, state=state, seq_len=seq_len, mask=mask)),
                output=encode(answer), rng_before_sha256=rng_before, rng_after_sha256=rng_after,
                diagnostics=diagnostics)
            # Persist the complete call before any numerical/equality assertion.
            return answer

        def step(policy, observation, reward, done, info, name, observation_space, action_space):
            if done:
                return policy_step(policy, observation, reward, done, info, name, observation_space, action_space)
            view = capture.runtime.views[name]
            assert capture.context is None
            capture.context = dict(time=view['time'], agent=name, asset=view['parent'],
                policy_observation=encode(observation), hidden_before=encode(policy.hidden.get(name)),
                rng_before_sha256=capture.runtime.rng_digest(), cold_model=policy.model is None, forward=None)
            try:
                action = policy_step(policy, observation, reward, done, info, name, observation_space, action_space)
                row = capture.context
                row.update(action=native(action), hidden_after=encode(policy.hidden[name]),
                    policy_observation_after=encode(observation), rng_after_sha256=capture.runtime.rng_digest())
                capture.stream.write(row)
                assert row['forward'] is not None, 'missing actual NN call'
                assert row['policy_observation'] == row['policy_observation_after'], 'policy input mutated'
                f = row['forward']
                assert f['arguments_before'] == f['arguments_after'], 'forward arguments mutated'
                assert f['diagnostics']['valid'] and f['diagnostics']['fixed_shapes_valid'], 'invalid NN bytes; evidence saved'
                assert capture.runtime.rng_digest() == row['rng_after_sha256'], 'sidecar consumed RNG'
                capture.checked += 1
                return action
            except Exception:
                capture.failed += 1
                save(capture.dest/'nn_evidence_failure.json', capture.context)
                raise
            finally:
                capture.context = None
        cls.forward, module.CpuPolicy.step = forward, step

    def close(self, completed):
        save(self.dest/'nn_evidence_manifest.json', dict(schema=1, completed=completed,
            checked_forward_calls=self.checked, failed_calls=self.failed, streams=[self.stream.close()],
            standalone_policy_sha256=self.source_sha, additional_inference=False, includes_cold_start=True,
            evidence_saved_before_assertions=True))
