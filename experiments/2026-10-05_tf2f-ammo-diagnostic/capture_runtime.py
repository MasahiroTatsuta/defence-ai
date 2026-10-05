"""Capture selected pre-NN states without changing the evaluated action."""
import copy
import inspect
import time
from pathlib import Path
from snapshot_core import fingerprint, rng_state, pack, sha_bytes
from trace_io import native, save


class Capture:
    def __init__(self, dest, runtime, case, enabled):
        self.dest, self.runtime, self.case, self.enabled = Path(dest), runtime, case, enabled
        self.pending, self.entries = [], []
        self.compute_seconds, self.frame_seconds = [], 0.
        self.serialization_seconds = 0.

    def install(self):
        import SubmissionAgent as module
        policy_step = module.CpuPolicy.step
        policy_source = Path(inspect.getfile(module.CpuPolicy.__bases__[0])).read_bytes()
        (self.dest / 'standalone_policy_source.py').write_bytes(policy_source)
        self.policy_source_sha256 = sha_bytes(policy_source)
        capture = self
        def stepped(policy, observation, reward, done, info, name, observation_space, action_space):
            view = capture.runtime.views.get(name)
            selected = capture.enabled and not done and view is not None and view['time'] == capture.case['capture_time_s'] and view['parent'] in capture.case['capture_assets']
            if not selected:
                return policy_step(policy, observation, reward, done, info, name, observation_space, action_space)
            started = time.perf_counter()
            assert policy.model is not None and name in policy.hidden, 'capture needs initialized real model and hidden'
            before = rng_state()
            obs_hash, hidden_hash = fingerprint(observation), fingerprint(policy.hidden[name])
            captured = copy.deepcopy(dict(observation=observation, hidden=policy.hidden[name], rng_before=before,
                reward=reward, done=done, info=info, agent=name, observation_space=observation_space, action_space=action_space,
                asset=view['parent'], time_s=view['time'], case=copy.deepcopy(capture.case),
                model_config=policy.model_config, is_deterministic=policy.isDeterministic))
            assert fingerprint(observation) == fingerprint(captured['observation']) == obs_hash
            assert fingerprint(policy.hidden[name]) == fingerprint(captured['hidden']) == hidden_hash
            assert fingerprint(before) == fingerprint(rng_state()), 'capture changed RNG'
            capture.frame_seconds += time.perf_counter() - started
            capture.before_infer()
            action = policy_step(policy, observation, reward, done, info, name, observation_space, action_space)
            started = time.perf_counter()
            after = rng_state()
            captured.update(action=native(action), hidden_after=copy.deepcopy(policy.hidden[name]), rng_after=after,
                observation_sha256=obs_hash, hidden_sha256=hidden_hash, rng_before_sha256=fingerprint(before),
                rng_after_sha256=fingerprint(after))
            capture.after_infer(captured)
            capture.pending.append(captured)
            assert fingerprint(after) == fingerprint(rng_state()), 'post-action capture changed RNG'
            capture.frame_seconds += time.perf_counter() - started
            return action
        module.CpuPolicy.step = stepped

    def flush(self, action_time):
        started = time.perf_counter()
        for value in self.pending:
            assert value['time_s'] == action_time
            index = len(self.entries)
            filename = f'feedback_snapshot_{index:02d}.pkl'
            blob = pack(value)
            assert len(blob) <= 16 * 1024**2, 'snapshot size budget'
            (self.dest / filename).write_bytes(blob)
            self.entries.append(dict(file=filename, bytes=len(blob), sha256=sha_bytes(blob),
                asset=value['asset'], agent=value['agent'], time_s=value['time_s'], action=value['action'],
                observation_sha256=value['observation_sha256'], hidden_sha256=value['hidden_sha256'],
                rng_before_sha256=value['rng_before_sha256'], rng_after_sha256=value['rng_after_sha256']))
        self.pending.clear()
        self.serialization_seconds += time.perf_counter() - started
        self.compute_seconds.append(self.frame_seconds)
        self.frame_seconds = 0.

    def close(self, completed):
        save(self.dest / 'feedback_capture_manifest.json', dict(schema=1, completed=completed, enabled=self.enabled,
            case=self.case, snapshots=self.entries, compute_seconds=self.compute_seconds,
            serialization_seconds=self.serialization_seconds, standalone_policy_sha256=self.policy_source_sha256,
            preserves_original_actions=True, additional_inference_during_match=False))
