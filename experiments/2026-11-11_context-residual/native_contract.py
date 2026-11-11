"""Real torch/ASRC model-contract checks; executable only on Kaggle Linux 3.10.

Saved observations are diagnostic fixtures, never a counterfactual reward dataset.
The initial candidate is saved before the deliberately artificial optimizer test.
"""
import base64
import copy
import gzip
import hashlib
import importlib
import json
from pathlib import Path
import pickle
import sys


def main(package_name, fixture_path, output):
    assert sys.platform == 'linux' and sys.version_info[:2] == (3, 10)
    import numpy as np
    import torch
    from codec import pack, unpack, digest, rng, save
    from ASRCAISim1.plugins.HandyRLUtility.util import map_r
    from ASRCAISim1.plugins.HandyRLUtility.distribution import getActionDistributionClass
    package = importlib.import_module(package_name)
    Base = importlib.import_module(package_name + '.R8ContestTorchNNSampleForHandyRL').R8ContestTorchNNSampleForHandyRL
    Wrapper = importlib.import_module(package_name + '.residual_model').SwitchResidualModel
    output = Path(output)
    output.mkdir(exist_ok=False)
    fixture = json.loads(gzip.decompress(Path(fixture_path).read_bytes()))
    spaces, actions = pickle.loads(base64.b64decode(fixture['header']['spaces']))
    first_args = unpack(fixture['steps'][0]['input'])
    name = first_args[4]
    config = json.loads((Path(package.__file__).parent/'model_config.json').read_bytes())
    original_path = Path(package.__file__).parent/'model.pth'
    assert hashlib.sha256(original_path.read_bytes()).hexdigest() == 'c4bf2f5d791814fd50f697bad49e3bee3588fcfd690ae33cfa547533d6de6b14'
    original = torch.load(original_path, map_location='cpu', weights_only=True)
    assert len(original) == 315
    torch.set_num_threads(1)
    torch.manual_seed(27909000)
    before_constructor = torch.get_rng_state().clone()
    base = Base(spaces[name], actions[name], getActionDistributionClass(actions[name]), copy.deepcopy(config))
    after_base_constructor = torch.get_rng_state().clone()
    torch.set_rng_state(before_constructor)
    model = Wrapper(spaces[name], actions[name], getActionDistributionClass(actions[name]), copy.deepcopy(config))
    assert torch.equal(after_base_constructor, torch.get_rng_state()), 'adapter initialization changed RNG'
    base.load_state_dict(original, strict=True)
    model.base.load_state_dict(original, strict=True)
    base.eval()
    model.eval()
    assert all(not p.requires_grad for p in model.base.parameters())
    initial = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
    torch.save(initial, output/'initial_model.pth')
    initial_sha = hashlib.sha256((output/'initial_model.pth').read_bytes()).hexdigest()

    def equal(a, b):
        if isinstance(a, dict):
            assert set(a) == set(b)
            for k in a: equal(a[k], b[k])
        elif isinstance(a, (tuple, list)):
            assert type(a) is type(b) and len(a) == len(b)
            for x, y in zip(a, b): equal(x, y)
        elif a is None: assert b is None
        else: assert a.dtype == b.dtype and a.shape == b.shape and torch.equal(a, b)

    def batch(value):
        return map_r(value, lambda x: torch.as_tensor(np.array(x)).contiguous().unsqueeze(0) if x is not None else None)

    memories = {}
    inputs = []
    with torch.no_grad():
        for row in fixture['steps']:
            args = unpack(row['input'])
            if args[2]: continue
            obs = batch(args[0])
            hidden = memories.get(args[4], batch(base.init_hidden()))
            old_rng = digest(rng())
            reference = base(obs, hidden)
            actual = model(obs, hidden)
            equal(reference, actual)
            assert digest(rng()) == old_rng and bool((model.last_diagnostics['delta'] == 0).all())
            memories[args[4]] = reference.get('hidden')
            inputs.append((obs, hidden))
    assert inputs
    valid_inputs = [(o,h) for o,h in inputs if bool(o['observation_mask']['parent'][:,0].eq(1).all())]
    assert valid_inputs
    obs, hidden = max(valid_inputs, key=lambda pair: int(pair[0]['observation_mask']['enemy'].sum()))
    # Both sides must use Policy's no_grad inference path. MultiheadAttention can
    # select a different CPU kernel when reference parameters require gradients.
    with torch.no_grad():
        original_outputs = base(obs, hidden)
        equal(original_outputs, model(obs, hidden))
    # Gate-feature permutation test with frozen outputs held fixed (base symmetry tested separately).
    permuted = copy.deepcopy(obs)
    for key in model.entity_names:
        permuted[key] = permuted[key].flip(1)
        permuted['observation_mask'][key] = permuted['observation_mask'][key].flip(1)
    if model.has_relative:
        permuted['friend_enemy_relative'] = permuted['friend_enemy_relative'].flip(2)
        permuted['observation_mask']['friend_enemy_relative'] = permuted['observation_mask']['friend_enemy_relative'].flip(2)
        permuted['friend_enemy_relative'][:, 1:] = permuted['friend_enemy_relative'][:, 1:].flip(1)
        permuted['observation_mask']['friend_enemy_relative'][:, 1:] = permuted['observation_mask']['friend_enemy_relative'][:, 1:].flip(1)
    equal(model.context(obs, original_outputs), model.context(permuted, original_outputs))
    model.train()
    assert not model.base.training
    before_train = {key: value.clone() for key, value in model.base.state_dict().items()}
    params = list(model.trainable_parameters())
    assert params and not set(map(id, params)) & set(map(id, model.base.parameters()))
    optimizer = torch.optim.Adam(params, lr=0.0001, weight_decay=0.00001)
    result = model(obs, hidden)
    loss = sum((result[key] - 1).square().mean() for key in model.critic_keys)
    for key in ('turn', 'pitch', 'shotInterval', 'shotThreshold'):
        lo, hi = model.slices[key]
        logits = result['policy'][:, lo:hi]
        target = torch.isfinite(logits).to(torch.int64).argmax(-1)
        loss = loss + torch.nn.functional.cross_entropy(logits, target)
    assert bool(torch.isfinite(loss))
    loss.backward()
    assert any(p.grad is not None and bool(p.grad.abs().sum() > 0) for p in params)
    assert all(p.grad is None for p in model.base.parameters())
    assert all(p.grad is None or bool(torch.isfinite(p.grad).all()) for p in params)
    torch.nn.utils.clip_grad_norm_(params, 4.0)
    optimizer.step()
    equal(before_train, model.base.state_dict())
    assert any(not torch.equal(initial[k], v) for k, v in model.state_dict().items() if not k.startswith('base.'))
    model.eval()
    with torch.no_grad():
        updated = model(obs, hidden)
        lo, hi = model.slices['target']
        equal(updated['policy'][:,lo:hi], original_outputs['policy'][:,lo:hi])
        assert bool(model.last_diagnostics['delta'].abs().max() <= 0.5)
        assert torch.equal(torch.isneginf(updated['policy']), torch.isneginf(original_outputs['policy']))
        reloaded = Wrapper(spaces[name], actions[name], getActionDistributionClass(actions[name]), copy.deepcopy(config))
        reloaded.load_state_dict(model.state_dict(), strict=True)
        reloaded.eval()
        equal(updated, reloaded(obs, hidden))
    save(output/'model_contract.json', dict(status='passed', fixture_sha256=hashlib.sha256(Path(fixture_path).read_bytes()).hexdigest(),
        fixture_observations=len(inputs), source_stream_sha256=fixture['source_sha256'],
        base_state_tensors=len(original), wrapper_state_tensors=len(initial), trainable_parameters=sum(p.numel() for p in params),
        initial_checkpoint_sha256=initial_sha, initial_checkpoint_saved_before_artificial_update=True,
        exact_zero_logits_hidden_RNG=True, constructor_RNG_equal=True, artificial_adapter_update_finite=True,
        base_all_tensors_unchanged=True, base_gradients_absent=True, target_unchanged=True,
        action_masks_preserved=True, bounded_delta=True, updated_strict_CPU_reload=True,
        contextual_features_permutation_equal=True, actual_sampling_equivalence_pending=True,
        real_training_loss_and_native_rollouts_pending=True, performance_samples_added=0))
    print('OUT residual model contract passed; native sampling/rollout/training gates remain', flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
