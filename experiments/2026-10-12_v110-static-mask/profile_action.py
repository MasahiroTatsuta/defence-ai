"""Kaggle専用。最初のL50チーム行動を3秒のまま観察し、測定後に証拠を保存する。"""
import copy
import hashlib
import json
import os
from pathlib import Path
import pickle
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


def observe_policy(policy, trace, captures):
    original_class = policy.model_class

    def construct(*args, **kwargs):
        model = trace.call('model_construct', original_class, *args, **kwargs)
        old_load = model.load_state_dict
        old_forward = model.forward
        old_dist = model.get_action_dist

        def load(*args, **kwargs):
            return trace.call('load_state_dict', old_load, *args, **kwargs)

        def forward(*args, **kwargs):
            result = trace.call('forward', old_forward, *args, **kwargs)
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


def main():
    assert sys.version_info[:2] == (3, 10)
    destination, card_path, kind = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    assert kind in ('cold', 'whole')
    mode = 'capture_only'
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
    trace = Trace(False)
    captures, policies_seen = [], []
    trajectory = []
    first_hashes = None
    first_state_hash = None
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
        nonlocal first_hashes, first_state_hash
        assert time_out == 3.0
        team = args[-1]
        if team != card['color']:
            start = time.perf_counter()
            try:
                return original_action(args, time_out)
            finally:
                times[team].append(time.perf_counter() - start)
        assert kind == 'whole' or not target_attempted
        first = not target_attempted
        target_attempted = True
        target_completed = False
        captures.clear()
        active = [key for key in args[8] if team in key.split('_')[0]]
        for key in active:
            policy = args[0][args[7](key)]
            assert type(policy).__module__ == 'SubmissionAgent'
            if all(policy is not seen for seen in policies_seen):
                assert policy.model is None
                policies_seen.append(policy)
                observe_policy(policy, trace, captures)
        actor_data = dict(
            actors=[dict(name=key, observation=args[8][key], observation_space=args[5][key],
                         action_space=args[6][key], reward=args[1][key], done=args[2][key] or args[3][key],
                         info=args[4][key]) for key in active], rng=rng())
        if first:
            captured = copy.deepcopy(actor_data)
        input_hash = digest_tree([dict(name=a['name'], observation=a['observation'], reward=a['reward'],
                                      done=a['done']) for a in actor_data['actors']], np, torch)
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
        hashes = dict(input=input_hash, rng_before=digest_tree(before, np, torch),
                      rng_after=digest_tree(after, np, torch), nn=digest_tree(captures, np, torch),
                      hidden=digest_tree([p.hidden for p in policies_seen], np, torch),
                      action=digest_tree(actions, np, torch), forward_calls=len(captures))
        if first:
            states = [p.model.state_dict() for p in policies_seen if p.model is not None]
            first_state_hash = digest_tree(states, np, torch)
            first_hashes = dict({k: v for k, v in hashes.items() if k != 'forward_calls'}, model=first_state_hash)
        trajectory.append(hashes)
        if kind == 'cold':
            raise FirstActionComplete()
        return actions

    fight.wrap_get_action_from_obs = measured
    status, exception = 'not_attempted', None
    try:
        runpy.run_path('validate.py', run_name='__main__')
        assert kind == 'whole' and target_completed
        status = 'whole_game_complete'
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
        hashes = first_hashes or dict(input=digest_tree([dict(name=actor['name'], observation=actor['observation'],
                                            reward=actor['reward'], done=actor['done'])
                                       for actor in captured['actors']], np, torch) if captured else None,
                      rng_before=digest_tree(before, np, torch) if before else None,
                      rng_after=digest_tree(after, np, torch) if after else None,
                      nn=digest_tree(captures, np, torch), hidden=digest_tree(hidden, np, torch),
                      model=digest_tree(state_dicts, np, torch), action=digest_tree(actions, np, torch))
        scope_evidence = [p._static_mask_scope.evidence() for p in policies_seen
                          if hasattr(p, '_static_mask_scope')]
        report = dict(status=status, card=card, mode=mode, kind=kind, variant=card['variant'],
                      distribution_version='1.1.0', seed=card['seed'],
                      python_version=list(sys.version_info[:3]), python_executable=sys.executable,
                      rng_seed_sources=['random', 'numpy', 'torch', 'simulator'],
                      cpu_affinity=sorted(os.sched_getaffinity(0)), team_action_seconds=times,
                      target_attempted=target_attempted, target_completed=target_completed,
                      target_exception=target_exception, exception=exception, includes_first_model_load=True,
                      model_warmup=False, peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
                      spans=trace.spans, hashes=hashes,
                      forward_calls=sum(r['forward_calls'] for r in trajectory) or len(captures),
                      model_count=len(models), state_tensors=sum(len(state) for state in state_dicts),
                      finite_model_state=finite_state, performance_samples_added=0,
                      native_steps_after_target_action=0 if kind == 'cold' else None,
                      first_state_hash=first_state_hash,
                      final_state_hash=digest_tree(state_dicts, np, torch),
                      trajectory=trajectory, mask_scope=scope_evidence,
                      sympy_loaded='sympy' in sys.modules,
                      symbolic_shapes_loaded='torch.fx.experimental.symbolic_shapes' in sys.modules)
        destination.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
        if captured:
            destination.with_suffix('.pkl').write_bytes(pickle.dumps(captured, protocol=5))
    print(status, mode, card, times, flush=True)
    if status == 'setup_failed' or not target_attempted:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
