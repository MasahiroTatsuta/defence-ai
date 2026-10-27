"""実疎通4episodeの終局windowから、Ctrain/O1で共通の固定batchを作る。"""
import bz2
import copy
import json
from pathlib import Path
import sys


def build_terminal_batch(captured_path, args):
    if sys.platform != "linux" or sys.version_info[:2] != (3, 10):
        raise RuntimeError("Kaggle Linux Python3.10 only")
    import cloudpickle
    import numpy as np
    import torch
    from handyrl.batcher import make_batch
    from handyrl.model import to_torch
    from handyrl.util import map_r
    from src.terminal_teacher import validate_probe
    from io_utils import read, sha
    arm = Path(captured_path).parent
    rows = [json.loads(line) for line in (arm / "replay_teacher_rows.jsonl").read_text().splitlines()]
    if len(rows) != 16 or [r["replay_ordinal"] for r in rows] != list(range(16)):
        raise ValueError("4episode×4playerの連続したreplay監査が必要")
    source = torch.load(captured_path, map_location="cpu", weights_only=False)
    # 最初の実Trainer batchも、replayへ接続された実教師値と対応させる。
    first = source["batch"]
    for slot, pair in enumerate(first["ep_indices"]):
        row = rows[int(pair[0])]
        expected = np.array([row["teacher_outcome"][str(p)] for p in row["players"]], dtype=np.float32)
        value = first["outcome"][slot].detach().cpu().numpy().reshape(-1)
        if not np.array_equal(expected, value):
            raise ValueError("実Trainer batchとreplay教師値が不一致")
    windows, receipts, seen = [], [], set()
    for row in rows:
        generation = row["generation_index"]
        if generation in seen:
            continue
        seen.add(generation)
        folder = arm / "episodes" / f"{generation:04d}"
        report, probe = read(folder / "episode.json"), read(folder / "terminal_score_probe.json")
        utilities = validate_probe(probe)
        players = row["players"]
        if len(players) != 1 or report["steps"] < args["forward_steps"]:
            raise ValueError("実終局windowの長さまたはplayerが不正")
        blocks = []
        for block in report["blocks"]:
            path = folder / block["file"]
            if sha(path) != block["sha256"] or path.stat().st_size != block["bytes"]:
                raise ValueError("実moment原本のSHA不一致")
            blocks.append(path.read_bytes())
        # 他playerを学習対象から外す。選んだ機体の元moment・行動・密報酬は変更しない。
        policies = [policy if p in players else "" for p, policy in enumerate(report["policy_map"])]
        total = report["steps"]
        train_start = total - args["forward_steps"]
        start = max(0, train_start - args["burn_in_steps"])
        first_block = start // args["compress_steps"]
        old = {int(p): v for p, v in probe["legacy_outcome"].items()}
        candidate = {int(p): v for p, v in utilities.items()}
        windows.append(dict(args={}, outcome=old, moment=blocks[first_block:],
            base=first_block*args["compress_steps"], ep_idx=row["replay_ordinal"],
            start=start, end=total, train_start=train_start, total=total, policy_map=policies))
        receipts.append(dict(generation_index=generation, players=players, legacy_outcome=old,
            utility=candidate, probe_sha256=sha(folder / "terminal_score_probe.json"),
            start=start, end=total, train_start=train_start, moment_sha256=[b["sha256"] for b in report["blocks"]]))
    if len(windows) != 4 or args["batch_size"] != 4 or args["record_hidden_in"] is not False:
        raise ValueError("4実episode・固定batch4・元hidden設定が必要")
    # 同じspaces.sample乱数を再生し、結果の全tensor差分を独立に制限する。
    np_state = np.random.get_state()
    control = map_r(make_batch(windows, args), lambda v: to_torch(v) if isinstance(v, np.ndarray) else v)
    np.random.set_state(np_state)
    other = [dict(window, outcome=r["utility"]) for window, r in zip(windows, receipts)]
    candidate = map_r(make_batch(other, args), lambda v: to_torch(v) if isinstance(v, np.ndarray) else v)
    def equal(a, b):
        if isinstance(a, torch.Tensor): return a.dtype == b.dtype and torch.equal(a, b)
        if isinstance(a, dict): return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
        if isinstance(a, (list, tuple)): return type(a) == type(b) and len(a) == len(b) and all(equal(x,y) for x,y in zip(a,b))
        return a == b
    for key in control.keys() - {"outcome", "value"}:
        if not equal(control[key], candidate[key]):
            raise ValueError("教師値以外のbatch差分: " + key)
    # いずれも末尾まで実momentがあるwindow。終局後paddingを人工的に足さない。
    if not equal(control["value"], candidate["value"]):
        mask = control["episode_mask"].expand_as(control["value"]) != 0
        if not torch.equal(control["value"][mask], candidate["value"][mask]):
            raise ValueError("元予測valueまで変更された")
    return control, candidate, dict(real_trainer_batch_matches_replay=True,
        terminal_windows=receipts, exact_other_batch_fields=True,
        allowed_fields=["outcome", "value_padding"], selection="first player of each generation in original replay arrival order")
