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
    from fixed_batch_numeric import inspect_fixed_result
    from fixed_batch_targets import target_roles, validate_trace
    from pool_models import PoolStrictModel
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
    if not issubclass(cls, PoolStrictModel):
        raise ValueError('actual strict policy mask validator required')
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

    def run(path, alpha, chosen_batch=None):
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
        batch = clone(bundle['batch'] if chosen_batch is None else chosen_batch, cuda=True)
        hidden = clone(bundle['hidden'], cuda=True)
        before = clone(batch)
        before_hidden = clone(hidden)
        target_calls, priorities, parts, predictions = [], [], {}, []
        target_modes = []
        def logged_prediction(*values):
            result = forward_prediction(*values)
            predictions.append(clone(result))
            return result
        def logged_target(*target_args):
            result = compute_target(*target_args)
            target_calls.append(result)
            target_modes.append(target_args[0])
            return result
        def checked_outputs(stage, value):
            if inspect_tensors(value.get('policy'), allow_negative_inf=True):
                raise ValueError('invalid policy prediction')
            finite({k: v for k, v in value.items() if k != 'policy'})
        namespace = dict(torch=torch, F=F, map_r=map_r, to_numpy=to_numpy,
                         forward_prediction=logged_prediction, compute_target=logged_target,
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
            trace_plan = validate_trace(target_calls, step_args, target_modes)
            av = target_calls[trace_plan['actor_value_index']][1]
            ar = target_calls[trace_plan['actor_return_index']][1]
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
        result = dict(predictions=predictions, losses=clone(loss), count=count, priorities=priorities,
                      targets=clone(target_calls), target_modes=list(target_modes), parts=parts, gradients=gradients, clipped=clipped,
                      clip_norm=clone(norm), model_after=clone(raw.state_dict()),
                      optimizer_after=clone(optimizer.state_dict()), rng_after=clone(rng()))
        issues = inspect_fixed_result(result, inspect_tensors)
        if issues:
            Path(output).with_suffix('.failure.json').write_text(json.dumps(dict(
                status='failed', stage='fixed_result_numeric', issues=issues), ensure_ascii=False, indent=2) + '\n')
            raise ValueError('nonfinite fixed-batch diagnostic: ' + json.dumps(issues, ensure_ascii=False))
        del wrapped, raw, optimizer
        torch.cuda.empty_cache()
        return result

    # 最初のTrainer sampled batchを保持し、原版との全結果を比較する。
    sampled_reference = run(reference_path, 1)
    sampled_control = run(candidate_path, 1)
    equal(sampled_reference, sampled_control, 'sampled original vs Ctrain alpha1')
    del sampled_reference, sampled_control
    from terminal_batch import build_terminal_batch, validate_fixed_batch_report
    provenances = {}
    for mode in ('terminal', 'padding'):
        control_batch, o1_batch, provenance = build_terminal_batch(batch_path, captured_args, mode)
        reference = run(reference_path, 1, control_batch)
        control = run(candidate_path, 1, control_batch)
        equal(reference, control, mode + ' original vs Ctrain alpha1')
        candidate = run(candidate_path, 1, o1_batch)
        for key in ('predictions', 'count', 'rng_after'):
            equal(control[key], candidate[key], 'Ctrain/O1 ' + key)
        for key in ('r', 'ent', 'ent_loss'):
            equal(control['losses'][key], candidate['losses'][key], 'Ctrain/O1 loss/' + key)
        for key in ('critic_return_gradient', 'policy_return_gradient', 'return_advantage', 'valid_mask'):
            equal(control['parts'][key], candidate['parts'][key], 'Ctrain/O1 component/' + key)
        # critic/actor/priorityの各return targetを、実設定の呼出位置で比較する。
        trace_plan = validate_trace(control['targets'], captured_args, control['target_modes'])
        validate_trace(candidate['targets'], captured_args, candidate['target_modes'])
        for index in trace_plan['return_indices']:
            equal(control['targets'][index], candidate['targets'][index], 'dense return target/' + str(index))
        for result in (control, candidate):
            equal(result['parts']['applied_advantage'],
                  result['parts']['value_advantage'] + result['parts']['return_advantage'],
                  'alpha1 keeps both actor advantages')
        valid = control['parts']['valid_mask'].expand_as(control['parts']['value_advantage']) > 0
        if torch.equal(control['parts']['value_advantage'][valid], candidate['parts']['value_advantage'][valid]):
            raise ValueError(mode + ' batch did not change value advantage on valid actor rows')
        provenances[mode] = provenance
        del reference, control, candidate, control_batch, o1_batch
    report = dict(schema='o1-fixed-batch-v2', status='passed', native=True, batch_sha256=sha(batch_path),
        source_sha256={'original':sha(reference_path),'candidate':sha(candidate_path)},
        exact_original_control_losses_gradients_adam_update=True,
        target_role_plan=target_roles(captured_args),
        numeric_negative_inf_scope="policy_logits_only_with_strict_model_mask_guard",
        exact_predictions_and_rng=True, exact_dense_return_targets_losses_gradients=True,
        terminal_value_advantage_changed=True, actor_return_weight=1,
        terminal_batch_provenance=provenances,
        exact_sampled_batch_reference_control=True,
        exact_padding_reference_control=True, padding_dense_return_unchanged=True,
        exact_real_values_and_padding=True, padding_value_advantage_changed=True,
        constructor_model_config_sha256=sha(pristine_path), torch=torch.__version__,
        gpu_uuid=str(getattr(torch.cuda.get_device_properties(0), 'uuid', None)),
        limitation='実Trainer batchと実回収4episodeの終局・前後padding windowを検査。性能改善と別seedでの再現は未検証。')
    validate_fixed_batch_report(report)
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
