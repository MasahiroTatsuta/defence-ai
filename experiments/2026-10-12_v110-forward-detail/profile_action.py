"""Kaggle専用。最初のL50チーム行動を3秒のまま観察し、測定後に証拠を保存する。"""
import copy
import cProfile
import hashlib
import json
import os
from pathlib import Path
import pickle
import pstats
import random
import resource
import runpy
import sys
import time
import traceback


class FirstActionComplete(BaseException):
    pass


class FirstActionInterrupted(BaseException):
    pass


class Trace:
    def __init__(self, enabled):
        self.enabled = enabled
        self.spans = []
        self.stack = []

    def call(self, label, function, *args, **kwargs):
        if not self.enabled:
            return function(*args, **kwargs)
        record = dict(id=len(self.spans), parent=self.stack[-1] if self.stack else None,
                      label=label, status='interrupted')
        self.spans.append(record)
        self.stack.append(record['id'])
        start = time.perf_counter()
        try:
            result = function(*args, **kwargs)
            record['status'] = 'complete'
            return result
        finally:
            record['seconds'] = time.perf_counter() - start
            self.stack.pop()


def digest_tree(value, np, torch):
    """配列/テンソルは元dtype/shape/bytesを保存。-infもJSON数値へ変換しない。"""
    def encode(item):
        if isinstance(item, torch.Tensor):
            return encode(item.detach().cpu().numpy())
        if isinstance(item, np.ndarray):
            return dict(dtype=item.dtype.str, shape=list(item.shape),
                        sha256=hashlib.sha256(item.tobytes(order='C')).hexdigest())
        if isinstance(item, np.generic):
            return encode(item.item())
        if isinstance(item, dict):
            return {key: encode(val) for key, val in sorted(item.items())}
        if isinstance(item, (list, tuple)):
            return [encode(val) for val in item]
        if item is None or isinstance(item, (bool, int, float, str)):
            return item
        raise TypeError(type(item).__name__)
    encoded = encode(value)
    return hashlib.sha256(json.dumps(encoded, sort_keys=True, allow_nan=False).encode()).hexdigest()


def observe_policy(policy, trace, captures, profiler=None):
    original_class = policy.model_class

    def construct(*args, **kwargs):
        model = trace.call('model_construct', original_class, *args, **kwargs)
        old_load = model.load_state_dict
        old_forward = model.forward
        old_dist = model.get_action_dist

        # forward hookを増やすとTorchの高速経路条件が変わる。instanceラッパーのみ。
        for name, module in model.named_modules():
            if name:
                original = module.forward
                label = 'module:' + name + ':' + type(module).__name__
                def wrapped(*args, _original=original, _label=label, **kwargs):
                    return trace.call(_label, _original, *args, **kwargs)
                module.forward = wrapped

        def load(*args, **kwargs):
            return trace.call('load_state_dict', old_load, *args, **kwargs)

        def forward(*args, **kwargs):
            profile_first = profiler is not None and not captures
            if profile_first:
                profiler.enable()
            try:
                result = trace.call('forward', old_forward, *args, **kwargs)
            finally:
                if profile_first:
                    profiler.disable()
            captures.append(dict(input=(args, kwargs), output=result))
            return result

        def distribution(*args, **kwargs):
            result = trace.call('distribution', old_dist, *args, **kwargs)
            original_sample = result.sample
            def sample(*args, **kwargs):
                return trace.call('sample', original_sample, *args, **kwargs)
            result.sample = sample
            return result

        model.load_state_dict = load
        model.forward = forward
        model.get_action_dist = distribution
        return model
    policy.model_class = construct


def profile_records(profiler):
    if profiler is None or not profiler.getstats():
        return []
    rows = []
    for (filename, line, function), (primitive, calls, own, cumulative, callers) in pstats.Stats(profiler).stats.items():
        rows.append(dict(filename=filename, line=line, function=function,
            primitive_calls=primitive, total_calls=calls, self_seconds=own, cumulative_seconds=cumulative,
            callers=[dict(filename=key[0], line=key[1], function=key[2], counts=list(value))
                     for key, value in sorted(callers.items())]))
    return sorted(rows, key=lambda row: (-row['cumulative_seconds'], row['filename'], row['line'], row['function']))


def main():
    assert sys.version_info[:2] == (3, 10)
    destination, card_path, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    assert mode in ('capture_only', 'phase_timing')
    card = json.loads(card_path.read_text())
    sys.argv = ['validate.py'] + sys.argv[4:]
    os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:4])
    import numpy as np
    import torch
    import src.fight as fight
    import src.validator as validator
    from SubmissionAgent.GenericTorchModelUtil import GenericLayers
    random.seed(card['seed'])
    np.random.seed(card['seed'])
    torch.manual_seed(card['seed'])
    original_info = validator.make_match_info
    def fixed_info(*args, **kwargs):
        result = original_info(*args, **kwargs)
        result['seed'] = card['seed']
        return result
    validator.make_match_info = fixed_info
    trace = Trace(mode == 'phase_timing')
    profiler = cProfile.Profile() if trace.enabled else None
    captures, policies_seen = [], []
    original_action = fight.wrap_get_action_from_obs
    times = {'Red': [], 'Blue': []}
    captured, before, after, actions = None, None, None, None
    target_attempted = False
    target_completed = False
    target_exception = None
    def rng():
        return dict(random=random.getstate(), numpy=np.random.get_state(), torch=torch.get_rng_state())

    def measured(args, time_out):
        nonlocal captured, before, after, actions, target_attempted, target_completed, target_exception
        assert time_out == 3.0
        team = args[-1]
        if team != card['color']:
            start = time.perf_counter()
            try:
                return original_action(args, time_out)
            finally:
                times[team].append(time.perf_counter() - start)
        assert not target_attempted
        target_attempted = True
        active = [key for key in args[8] if team in key.split('_')[0]]
        for key in active:
            policy = args[0][args[7](key)]
            assert type(policy).__module__ == 'SubmissionAgent' and policy.model is None
            if all(policy is not seen for seen in policies_seen):
                policies_seen.append(policy)
                observe_policy(policy, trace, captures, profiler)
        captured = copy.deepcopy(dict(
            actors=[dict(name=key, observation=args[8][key], observation_space=args[5][key],
                         action_space=args[6][key], reward=args[1][key], done=args[2][key] or args[3][key],
                         info=args[4][key]) for key in active], rng=rng()))
        before = rng()
        old_load, old_make_layer = torch.load, GenericLayers.makeLayer
        def load(*args, **kwargs):
            return trace.call('torch_load', old_load, *args, **kwargs)
        def make_layer(self, layer_type, config, dummy):
            return trace.call('makeLayer:' + layer_type, old_make_layer, self, layer_type, config, dummy)
        torch.load = load
        GenericLayers.makeLayer = make_layer
        start = time.perf_counter()
        try:
            actions = original_action(args, time_out)
            target_completed = True
        except BaseException as exc:
            target_exception = type(exc).__name__
            # 初回だけの診断なので公式の代替行動/次のnative stepへ進まない。
            raise FirstActionInterrupted() from exc
        finally:
            times[team].append(time.perf_counter() - start)
            torch.load, GenericLayers.makeLayer = old_load, old_make_layer
            after = rng()
        raise FirstActionComplete()

    fight.wrap_get_action_from_obs = measured
    status, exception = 'not_attempted', None
    try:
        runpy.run_path('validate.py', run_name='__main__')
    except FirstActionComplete:
        status = 'first_action_complete'
    except BaseException as exc:
        exception = dict(type=type(exc).__name__, traceback=traceback.format_exc())
        status = 'first_action_failed' if target_attempted else 'setup_failed'
    finally:
        if target_attempted and not target_completed and target_exception == 'TimeoutError':
            status = 'first_action_timeout'
        models = [policy.model for policy in policies_seen if policy.model is not None]
        state_dicts = [model.state_dict() for model in models] if target_completed else []
        finite_state = all(bool(torch.isfinite(tensor).all()) for state in state_dicts for tensor in state.values())
        hidden = [policy.hidden for policy in policies_seen]
        hashes = dict(input=digest_tree([dict(name=actor['name'], observation=actor['observation'],
                                            reward=actor['reward'], done=actor['done'])
                                       for actor in captured['actors']], np, torch) if captured else None,
                      rng_before=digest_tree(before, np, torch) if before else None,
                      rng_after=digest_tree(after, np, torch) if after else None,
                      nn=digest_tree(captures, np, torch), hidden=digest_tree(hidden, np, torch),
                      model=digest_tree(state_dicts, np, torch), action=digest_tree(actions, np, torch))
        report = dict(status=status, card=card, mode=mode, distribution_version='1.1.0',
                      python_version=list(sys.version_info[:3]), python_executable=sys.executable,
                      rng_seed_sources=['random', 'numpy', 'torch', 'simulator'],
                      cpu_affinity=sorted(os.sched_getaffinity(0)), team_action_seconds=times,
                      target_attempted=target_attempted, target_completed=target_completed,
                      target_exception=target_exception, exception=exception, includes_first_model_load=True,
                      model_warmup=False, peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
                      spans=trace.spans, hashes=hashes, forward_calls=len(captures),
                      model_count=len(models), state_tensors=sum(len(state) for state in state_dicts),
                      finite_model_state=finite_state, performance_samples_added=0,
                      native_steps_after_target_action=0, forward_detail=True,
                      cprofile_scope='first_root_forward_only' if profiler else None,
                      cprofile=profile_records(profiler) if target_attempted else [])
        destination.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
        if captured:
            destination.with_suffix('.pkl').write_bytes(pickle.dumps(captured, protocol=5))
    print(status, mode, card, times, flush=True)
    if status == 'setup_failed' or not target_attempted:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
