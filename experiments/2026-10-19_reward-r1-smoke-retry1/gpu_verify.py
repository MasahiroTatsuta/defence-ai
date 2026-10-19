"""Kaggle T4専用の実batch比較。ローカルではimport/--helpまで。Rayは起動しない。"""
import argparse
import ast
import copy
import hashlib
import json
import os
from pathlib import Path
import random
import sys
from types import SimpleNamespace

REFERENCE_SHA = '0c53eecf89d52f19fc62b350b34ff1daa19be6fbda4f9533e4a0f827a3ba2a02'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def extract(path, namespace):
    tree = ast.parse(Path(path).read_text())
    names = ('compose_losses', 'compute_loss')
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    if sorted(n.name for n in nodes) != sorted(names):
        raise ValueError('missing/duplicate actual loss functions')
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), namespace)
    return namespace


def verify(batch_path, reference_path, candidate_path, candidate_sha, output):
    if sys.platform != 'linux' or sys.version_info[:2] != (3, 10):
        raise RuntimeError('native verification requires Kaggle Linux Python3.10')
    import cloudpickle
    import numpy as np
    import torch
    import torch.nn.functional as F
    from handyrl.batcher import forward_prediction
    from handyrl.losses import compute_target
    from handyrl.model import ModelWrapper, to_numpy
    from handyrl.util import map_r
    from numeric_diagnostics import inspect_tensors
    from reward_factor import actor_advantage
    if (torch.__version__.split('+')[0] != '2.7.0' or not torch.cuda.is_available()
            or torch.cuda.device_count() != 1 or 'T4' not in torch.cuda.get_device_name(0)):
        raise RuntimeError('require specified torch2.7.0 and one visible T4')
    if sha(reference_path) != REFERENCE_SHA or sha(candidate_path) != candidate_sha:
        raise ValueError('loss source hash mismatch')
    if Path(output).exists():
        raise FileExistsError('fresh verification output required')
    # 自分で保存した信頼済みbatchだけをロードする。
    bundle = torch.load(batch_path, map_location='cpu', weights_only=False)
    if bundle['format'] != 'reward-r1-fixed-batch-v1':
        raise ValueError('wrong batch format')
    cls, obs_space, action_space, action_dist, model_config, captured_args = cloudpickle.loads(bundle['recipe'])
    # NN constructorはself.model_configへ出力層を追加する。構築後configを再利用しない。
    from model_recipe import constructor_config
    pristine_path = Path(os.environ['POOL_C0_WEIGHT']).with_name('model_config.json')
    binding = json.loads(Path(os.environ['POOL_BINDING']).read_bytes())
    if sha(pristine_path) != binding['c0_members']['model_config.json']:
        raise ValueError('pristine constructor config hash differs')
    model_config = constructor_config(json.loads(pristine_path.read_bytes()), model_config)
    if captured_args.get('separate_policy_gradients') is not False or captured_args.get('policy_to_imitate'):
        raise ValueError('batch does not match frozen R0/R1 design')
    torch.set_num_threads(1)

    def clone(value, cuda=False):
        if isinstance(value, torch.Tensor):
            value = value.detach().clone()
            return value.cuda() if cuda else value.cpu()
        if isinstance(value, dict):
            return {k: clone(v, cuda) for k, v in value.items()}
        if isinstance(value, list):
            return [clone(v, cuda) for v in value]
        if isinstance(value, tuple):
            return tuple(clone(v, cuda) for v in value)
        return copy.deepcopy(value)

    def equal(left, right, label):
        if isinstance(left, torch.Tensor):
            ok = isinstance(right, torch.Tensor) and left.dtype == right.dtype and torch.equal(left.cpu(), right.cpu())
        elif isinstance(left, np.ndarray):
            ok = isinstance(right, np.ndarray) and left.dtype == right.dtype and np.array_equal(left, right)
        elif isinstance(left, dict):
            ok = isinstance(right, dict) and left.keys() == right.keys()
            if ok:
                for k in left:
                    equal(left[k], right[k], label + '/' + str(k))
        elif isinstance(left, (tuple, list)):
            ok = type(left) == type(right) and len(left) == len(right)
            if ok:
                for i, (a, b) in enumerate(zip(left, right)):
                    equal(a, b, label + '/' + str(i))
        else:
            ok = left == right
        if not ok:
            raise ValueError('exact comparison failed: ' + label)

    def rng():
        return dict(python=random.getstate(), numpy=np.random.get_state(), torch=torch.get_rng_state(),
                    cuda=torch.cuda.get_rng_state_all())

    def restore_rng(state):
        random.setstate(state['python'])
        np.random.set_state(state['numpy'])
        torch.set_rng_state(state['torch'])
        torch.cuda.set_rng_state_all(state['cuda'])

    def gradient(loss, parameters):
        return [g.detach().cpu().clone() if g is not None else None
                for g in torch.autograd.grad(loss, parameters, retain_graph=True, allow_unused=True)]

    def run(path, alpha):
        args = copy.deepcopy(captured_args)
        args['actor_return_weight'] = alpha
        raw = cls(obs_space, action_space, action_dist, copy.deepcopy(model_config)).cuda()
        raw.load_state_dict(bundle['model_before'], strict=True)
        # 実Trainerも1 GPUではDataParallelを使わない。
        wrapped = ModelWrapper(raw)
        wrapped.train(bundle['model_training'])
        parameters = list(raw.parameters())
        optimizer = torch.optim.Adam(parameters, lr=args['default_lr'], weight_decay=1e-5)
        optimizer.load_state_dict(clone(bundle['optimizer_before']))
        batch = clone(bundle['batch'], cuda=True)
        hidden = clone(bundle['hidden'], cuda=True)
        before = clone(batch)
        before_hidden = clone(hidden)
        target_calls, priorities, parts = [], [], {}
        def logged_target(*target_args):
            result = compute_target(*target_args)
            target_calls.append(result)
            return result
        def checked_outputs(stage, value):
            if inspect_tensors(value.get('policy'), allow_negative_inf=True):
                raise ValueError('invalid policy prediction')
            finite({k: v for k, v in value.items() if k != 'policy'})
        namespace = dict(torch=torch, F=F, map_r=map_r, to_numpy=to_numpy,
                         forward_prediction=forward_prediction, compute_target=logged_target,
                         actor_advantage=actor_advantage,
                         check_outputs=checked_outputs)
        def finite(value):
            if inspect_tensors(value):
                raise ValueError('nonfinite fixed-batch diagnostic')
        extract(path, namespace)
        original_compose = namespace['compose_losses']
        def logged_compose(outputs, entropy, logp, rho, advantage, targets, step_batch, step_args):
            if parts:
                raise ValueError('expected one joint policy-gradient component')
            av, ar = target_calls[-2][1], target_calls[-1][1]
            mask = step_batch['turn_mask'] * step_batch['importance_weight']
            if not (mask > 0).any().item():
                raise ValueError('no valid actor rows')
            pv = (-logp * (rho * av)).mul(mask).sum()
            pr = (-logp * (rho * ar)).mul(mask).sum()
            loss, count = original_compose(outputs, entropy, logp, rho, advantage, targets, step_batch, step_args)
            parts.update(policy_value_loss=clone(pv), policy_return_loss=clone(pr),
                         policy_value_gradient=gradient(pv, parameters),
                         policy_return_gradient=gradient(pr, parameters),
                         critic_value_gradient=gradient(loss['v'], parameters),
                         critic_return_gradient=gradient(loss['r'], parameters),
                         value_advantage=clone(av), return_advantage=clone(ar), valid_mask=clone(mask),
                         applied_advantage=clone(advantage))
            return loss, count
        namespace['compose_losses'] = logged_compose
        replay = SimpleNamespace(update=SimpleNamespace(remote=lambda *values: priorities.append(clone(values))))
        restore_rng(bundle['rng'])
        # 元関数の外側dictへのpop(ep_indices)だけを許し、tensorは同じ参照で検査。
        loss, count = namespace['compute_loss'](dict(batch), wrapped, hidden, args, replay)
        finite(loss)
        # compute_lossは外側dictのep_indicesを戻す。tensor/hiddenの書換えを検出する。
        equal(before, clone(batch), 'batch unchanged')
        equal(before_hidden, clone(hidden), 'hidden unchanged')
        optimizer.zero_grad()
        loss['total'].backward()
        gradients = [clone(p.grad) if p.grad is not None else None for p in parameters]
        norm = torch.nn.utils.clip_grad_norm_(parameters, 4.0)
        finite(norm)
        clipped = [clone(p.grad) if p.grad is not None else None for p in parameters]
        optimizer.step()
        result = dict(losses=clone(loss), count=count, priorities=priorities,
                      targets=clone(target_calls), parts=parts, gradients=gradients, clipped=clipped,
                      clip_norm=clone(norm), model_after=clone(raw.state_dict()),
                      optimizer_after=clone(optimizer.state_dict()), rng_after=clone(rng()))
        finite(result)
        del wrapped, raw, optimizer
        torch.cuda.empty_cache()
        return result

    reference = run(reference_path, 1)
    r0 = run(candidate_path, 1)
    equal(reference, r0, 'original vs alpha1')
    r1 = run(candidate_path, 0)
    for key in ('targets', 'priorities', 'count', 'rng_after'):
        equal(r0[key], r1[key], 'R0/R1 ' + key)
    for key in ('v', 'r', 'ent', 'ent_loss'):
        equal(r0['losses'][key], r1['losses'][key], 'R0/R1 loss/' + key)
    for key in ('critic_value_gradient', 'critic_return_gradient', 'policy_value_gradient',
                'policy_return_gradient', 'value_advantage', 'return_advantage', 'valid_mask'):
        equal(r0['parts'][key], r1['parts'][key], 'R0/R1 component/' + key)
    equal(r1['losses']['p'], r1['parts']['policy_value_loss'], 'R1 policy loss only value')
    equal(r1['parts']['applied_advantage'], r1['parts']['value_advantage'], 'R1 applied advantage')
    # 0係数でもreturnのNaNを無視せず停止することを、実tensorで検査する。
    injected = 0
    for alpha in (0, 1):
        try:
            actor_advantage({'value': torch.ones(1, device='cuda'),
                             'return': torch.full((1,), float('nan'), device='cuda')},
                            dict(actor_return_weight=alpha), {'imitation': torch.zeros(1, device='cuda')})
        except (ValueError, RuntimeError):
            injected += 1
        else:
            raise ValueError('nonfinite advantage injection was ignored')
    gv, gr = r0['parts']['policy_value_gradient'], r0['parts']['policy_return_gradient']
    dot = nv = nr = 0.0
    for a, b in zip(gv, gr):
        if a is not None:
            nv += float(a.double().square().sum())
        if b is not None:
            nr += float(b.double().square().sum())
        if a is not None and b is not None:
            dot += float((a.double() * b.double()).sum())
    av, ar, mask = (r0['parts'][k] for k in ('value_advantage', 'return_advantage', 'valid_mask'))
    av, ar, mask = torch.broadcast_tensors(av, ar, mask)
    valid = mask > 0
    metrics = dict(value_gradient_norm=nv**0.5, return_gradient_norm=nr**0.5,
                   gradient_dot=dot, gradient_cosine=dot / (nv * nr)**0.5 if nv > 0 and nr > 0 else None,
                   valid_advantage_elements=int(valid.sum()),
                   opposite_advantage_signs=int(((av * ar < 0) & valid).sum()),
                   value_advantage_rms=float(av[valid].double().square().mean().sqrt()),
                   return_advantage_rms=float(ar[valid].double().square().mean().sqrt()))
    report = dict(status='passed', native=True, batch_sha256=sha(batch_path),
        source_sha256={'original': sha(reference_path), 'candidate': sha(candidate_path)},
        exact_original_alpha1=True, exact_critic_losses_and_gradients=True, exact_priority_and_targets=True,
        exact_rng_after=True, alpha0_policy_value_only=True, nonfinite_injections_rejected=injected,
        metrics=metrics, constructor_model_config_sha256=sha(pristine_path), torch=torch.__version__, gpu_uuid=str(getattr(torch.cuda.get_device_properties(0), 'uuid', None)),
        limitation='1つの固定batchの因果切分け。学習全体の改善/全batchの勾配対立を保証しない。')
    Path(output).write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--batch', type=Path, required=True)
    parser.add_argument('--reference-train', type=Path, required=True)
    parser.add_argument('--candidate-train', type=Path, required=True)
    parser.add_argument('--candidate-sha', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    verify(args.batch, args.reference_train, args.candidate_train, args.candidate_sha, args.out)
