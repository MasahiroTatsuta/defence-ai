"""実疎通4episodeの終局windowから、Ctrain/O1で共通の固定batchを作る。"""
import bz2
import copy
import json
from pathlib import Path
import sys


def validate_fixed_batch_report(report):
    flags = ("exact_original_control_losses_gradients_adam_update",
             "exact_sampled_batch_reference_control", "exact_padding_reference_control",
             "exact_predictions_and_rng", "exact_dense_return_targets_losses_gradients",
             "terminal_value_advantage_changed", "padding_dense_return_unchanged",
             "exact_real_values_and_padding", "padding_value_advantage_changed")
    if (report.get("schema") != "o1-fixed-batch-v2" or report.get("status") != "passed"
            or report.get("native") is not True or type(report.get("actor_return_weight")) is not int
            or report["actor_return_weight"] != 1 or any(report.get(k) is not True for k in flags)):
        raise ValueError("sampled/terminal/padding native fixed-batch gate incomplete")
    provenance = report.get("terminal_batch_provenance", {})
    if set(provenance) != {"terminal", "padding"}:
        raise ValueError("both terminal and padding provenance required")
    for mode, proof in provenance.items():
        if (proof.get("mode") != mode or proof.get("real_trainer_batch_matches_replay") is not True
                or proof.get("exact_other_batch_fields") is not True
                or proof.get("exact_real_values_and_padding") is not True
                or len(proof.get("terminal_windows", [])) != 4):
            raise ValueError("incomplete real episode provenance")
        if mode == "padding" and any(r["layout"]["pad_before"] <= 0 or r["layout"]["pad_after"] <= 0
                                      for r in proof["terminal_windows"]):
            raise ValueError("front and back padding must both be exercised")
    return report


def window_layout(total, burn, forward, mode):
    if mode not in ("terminal", "padding") or min(total, forward) <= 0 or burn < 0:
        raise ValueError("invalid window parameters")
    if total < forward or (mode == "padding" and (forward <= 8 or burn == 0)):
        raise ValueError("insufficient real terminal steps or padding")
    train_start = total - (forward if mode == "terminal" else 8)
    start = max(0, train_start - burn) if mode == "terminal" else train_start
    before = burn - (train_start - start)
    after = burn + forward - (total - start) - before
    return dict(start=start, end=total, train_start=train_start,
                pad_before=before, pad_after=after)


def validate_window_values(control, candidate, masks, outcomes, other_outcomes, layouts):
    """実tensorをtolistした値を独立検査。実momentと前後paddingを区別する。"""
    if not (len(control) == len(candidate) == len(masks) == len(layouts)
            == len(outcomes) == len(other_outcomes) == 4):
        raise ValueError("expected four windows")
    for a, b, mask, old, new, layout in zip(control, candidate, masks, outcomes, other_outcomes, layouts):
        first = layout["pad_before"]
        last = first + layout["end"] - layout["start"]
        size = last + layout["pad_after"]
        if not len(a) == len(b) == len(mask) == size:
            raise ValueError("window shape mismatch")
        for t, (av, bv, mv) in enumerate(zip(a, b, mask)):
            if mv != [[int(first <= t < last)]]:
                raise ValueError("episode mask differs from window layout")
            if t < first:
                if av != [[0.0]] or bv != [[0.0]]:
                    raise ValueError("front padding must remain zero")
            elif t < last:
                if av != bv:
                    raise ValueError("real moment value changed")
            elif av != old or bv != new:
                raise ValueError("terminal padding must equal respective outcome")


def build_terminal_batch(captured_path, args, mode="terminal"):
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
    from fixed_batch_replay import player_replay_moments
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
        raw_moments = sum([cloudpickle.loads(bz2.decompress(block)) for block in blocks], [])
        if len(raw_moments) != report["steps"]:
            raise ValueError("original moment count differs")
        replay_moments, original_indices = player_replay_moments(raw_moments, players[0], args)
        blocks = [bz2.compress(cloudpickle.dumps(replay_moments[i:i+args["compress_steps"]]))
                  for i in range(0, len(replay_moments), args["compress_steps"])]
        total = len(replay_moments)
        layout = window_layout(total, args["burn_in_steps"], args["forward_steps"], mode)
        train_start, start = layout["train_start"], layout["start"]
        first_block = start // args["compress_steps"]
        old = {int(p): v for p, v in probe["legacy_outcome"].items()}
        candidate = {int(p): v for p, v in utilities.items()}
        windows.append(dict(args={}, outcome=old, moment=blocks[first_block:],
            base=first_block*args["compress_steps"], ep_idx=row["replay_ordinal"],
            start=start, end=total, train_start=train_start, total=total, policy_map=policies))
        receipts.append(dict(generation_index=generation, players=players, legacy_outcome=old,
            utility=candidate, probe_sha256=sha(folder / "terminal_score_probe.json"),
            replay_projection="frozen_independent_player_ignore_noaction",
            original_steps=report["steps"], replay_steps=total,
            kept_original_indices=original_indices, layout=layout, start=start, end=total, train_start=train_start, moment_sha256=[b["sha256"] for b in report["blocks"]]))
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
    for batch, label in ((control, "legacy_outcome"), (candidate, "utility")):
        expected = torch.tensor([[[r[label][p]] for p in r["players"]] for r in receipts], dtype=batch["outcome"].dtype)
        # make_batch outcome shape is (B, 1, P, 1).
        expected = expected.unsqueeze(1)
        if not torch.equal(batch["outcome"], expected):
            raise ValueError("outcome differs from independently validated probe")
    validate_window_values(control["value"].tolist(), candidate["value"].tolist(),
        control["episode_mask"].tolist(), control["outcome"][:, 0].tolist(),
        candidate["outcome"][:, 0].tolist(), [r["layout"] for r in receipts])
    return control, candidate, dict(real_trainer_batch_matches_replay=True,
        mode=mode, terminal_windows=receipts, exact_other_batch_fields=True,
        exact_real_values_and_padding=True,
        allowed_fields=["outcome", "value_padding"], selection="first player of each generation in original replay arrival order")
