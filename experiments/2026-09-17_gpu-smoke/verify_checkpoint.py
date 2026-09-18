"""学習済みcheckpointをCPUで読み込み、実更新・有限lossと突き合わせる。"""
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import torch
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

def verify(out):
    log = out/'training.log'
    if log.exists() and re.search(r'Traceback \(most recent call last\)|RayTaskError|RayActorError|CUDA out of memory', log.read_text()):
        raise RuntimeError('学習ログに例外があります。保存重みだけを根拠に成功にしません')
    checkpoints = []
    for p in out.glob('training/*/policies/checkpoints/Learner-*.pth'):
        match = re.fullmatch(r'Learner-(\d+)\.pth', p.name)
        if match and int(match[1]) >= 1:
            checkpoints.append((int(match[1]), p))
    if not checkpoints:
        raise RuntimeError('更新後checkpointがありません。初期重みだけでは成功にしません')
    epoch, checkpoint = max(checkpoints)
    state = torch.load(checkpoint, map_location='cpu', weights_only=True)
    if not isinstance(state, dict) or not state:
        raise RuntimeError('checkpointの形式が不正です')
    tensors = [v for v in state.values() if isinstance(v, torch.Tensor)]
    if not tensors or not all(torch.isfinite(v).all().item() for v in tensors):
        raise RuntimeError('checkpointが空、または非有限値です')
    updates, losses = [], []
    for directory in out.glob('training/*/logs/Learner'):
        acc = EventAccumulator(str(directory), size_guidance={'scalars':0})
        acc.Reload()
        tags = acc.Tags().get('scalars', [])
        if 'trainer/num_updates' in tags:
            updates.extend(e.value for e in acc.Scalars('trainer/num_updates'))
        for tag in tags:
            if tag.startswith('trainer/loss/'):
                losses.extend(e.value for e in acc.Scalars(tag))
    if not updates or not all(math.isfinite(x) for x in updates) or max(updates) < 1:
        raise RuntimeError('TensorBoardに実際の重み更新の記録がありません')
    if not losses or not all(math.isfinite(x) for x in losses):
        raise RuntimeError('lossが未記録、または非有限値です')
    matches = []
    for p in out.glob('training/*/matches/matches*.csv'):
        with p.open() as f:
            matches.extend(csv.DictReader(f))
    if not matches:
        raise RuntimeError('試合生成の記録がありません')
    return dict(status='passed', checkpoint=str(checkpoint.relative_to(out)),
                sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
                epoch=epoch, target_epochs=2, reached_target=epoch>=2,
                optimizer_updates=max(updates), finite_loss_samples=len(losses),
                generated_matches=len(matches), cpu_load=True,
                note='GPU学習の疎通確認。対戦性能・提出互換性の確認ではない。')

if __name__ == '__main__':
    out = Path(sys.argv[1]).resolve()
    try:
        report = verify(out)
    except Exception as exc:
        (out/'checkpoint_check.json').write_text(json.dumps(dict(status='failed',reason=str(exc)),ensure_ascii=False,indent=2))
        raise
    (out/'checkpoint_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False,indent=2))
