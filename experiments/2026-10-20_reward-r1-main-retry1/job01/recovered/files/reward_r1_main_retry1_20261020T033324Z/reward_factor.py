"""R0/R1に共通の小さな実行補助。torch/Rayはローカルではimportしない。"""
import math


def coefficient(args):
    value = args['actor_return_weight']
    if type(value) not in (int, float) or not math.isfinite(value) or value not in (0, 1):
        raise ValueError('actor_return_weight must be exactly 0 or 1')
    if args.get('policy_to_imitate'):
        raise ValueError('R0/R1 does not permit imitation data')
    return value


def actor_advantage(advantages, args, batch):
    alpha = coefficient(args)
    if list(advantages) != ['value', 'return']:
        raise ValueError('unexpected advantage heads/order')
    if batch['imitation'].sum().item() != 0:
        raise ValueError('nonzero imitation mask outside this experiment')
    # 0 * NaNによる隠蔽をしない。両群で両headの有限性を確認する。
    from numeric_diagnostics import current, inspect_tensors
    monitor = current()
    if monitor is not None:
        monitor.check('actor_advantages', advantages)
    elif inspect_tensors(advantages):
        raise ValueError('nonfinite advantage')
    if alpha == 1:
        return sum(advantages.values())  # 元の演算順序（0 + value + return）を保持。
    return sum([advantages['value']])


def capture_smoke_batch(trainer, batch, hidden):
    """最初の正常batchを保存。既存のforward前snapshotを利用し、mainでは無効。"""
    import os
    # 旧launcherのRay runtime_envはPOOL_*を子actorへ転送する。
    path = os.environ.get('POOL_R1_CAPTURE_BATCH_PATH')
    if not path:
        return
    if trainer.args.get('r1_capture_smoke') is not True:
        raise ValueError('fixed batch capture is permitted only in smoke')
    from pathlib import Path
    destination = Path(path)
    if getattr(trainer, '_r1_batch_captured', False):
        return
    if destination.exists():
        raise FileExistsError('do not overwrite an earlier batch')
    import cloudpickle
    import torch
    from numeric_diagnostics import clone_tree
    snapshot = clone_tree(trainer.diagnostic.snapshot, cpu=True)
    # ロード時は同じ信頼済み環境が必要。torch.load(weights_only=False)は自分の原票限定。
    model = trainer.model
    snapshot['recipe'] = cloudpickle.dumps((type(model), model.observation_space, model.action_space,
                                            model.action_dist_class, model.model_config, trainer.args))
    snapshot['format'] = 'reward-r1-fixed-batch-v1'
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix('.tmp')
    torch.save(snapshot, temporary)
    if temporary.stat().st_size > 128 * 1024**2:
        raise ValueError('diagnostic batch exceeds 128 MiB; retain temporary and stop')
    temporary.replace(destination)
    trainer._r1_batch_captured = True
