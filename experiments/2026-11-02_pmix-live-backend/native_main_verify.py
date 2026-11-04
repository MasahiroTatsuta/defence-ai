"""疎通原票の再展開・公式S/U再計算・重みstrict CPU読込み。Kaggleのみ。"""
import bz2
from pathlib import Path
import sys


def verify(runtime, out, mode, selected):
    if mode != "main": raise ValueError("main-only verification")
    if sys.platform != "linux" or sys.version_info[:2] != (3, 10):
        raise RuntimeError("Kaggle Linux Python3.10 only")
    import cloudpickle
    import torch
    from io_utils import read, save, sha
    from control_contract import select_checkpoint
    from offset_clock import verify_clock
    from training_adapter import audit_moments
    from retention import check_episode_blocks, usage
    from src.terminal_teacher_raw import validated_utilities as validate_probe
    from C0.R8ContestTorchNNSampleForHandyRL import R8ContestTorchNNSampleForHandyRL
    from ASRCAISim1.plugins.HandyRLUtility.distribution import getActionDistributionClass
    if torch.cuda.is_available(): raise ValueError("CPU再ロードではCUDAを隠す")
    torch.set_num_threads(1)
    initial = torch.load(runtime / "initial/model.pth", map_location="cpu", weights_only=True)
    if usage(out) > 480*1024**2: raise ValueError("main notebook output exceeds 480 MiB")
    result, scenarios = {}, {}
    if selected not in ("Ctrain", "Pmix"):raise ValueError("unknown main arm")
    for arm in (selected,):
        root = out / mode / arm
        report, ready, clock = [read(root / n) for n in ("arm_report.json", "ready.json", "clock.json")]
        from native_main_single import validate_report
        validate_report(report, read(root / "process_end.json"))
        if len(ready.get("workers", [])) != 2 or ready.get("gpu_uuid") != report.get("gpu_uuid") or "T4" not in ready.get("gpu_name", ""):
            raise ValueError("main worker or GPU readiness differs")
        if not all(ready[k] is True for k in ("initial_equal", "optimizer_fresh", "replay_fresh")):
            raise ValueError("fresh初期状態ではない")
        if any(not w["initial_equal"] or w["cuda"] or w["threads"] != 1 or w["tensors"] != 315 for w in ready["workers"]):
            raise ValueError("actorの初期重み/CPU/threads不一致")
        if not read(root / "process_end.json")["normal_shutdown"]:
            raise ValueError("終了不完全")
        if mode=="smoke" and arm in ("Ctrain", "Pmix"):
            from terminal_batch import validate_fixed_batch_report
            validate_fixed_batch_report(read(root/"fixed_batch_check.json"))
        offset = 4 if arm == "Pmix-route4" else 0
        timing = verify_clock(root, report, clock, offset)
        files = sorted((root / "episodes").glob("*/episode.json"))
        if len(files) != report["completed_matches"] or (mode == "smoke" and len(files) != 4):
            raise ValueError("episode件数不一致")
        physical = []
        for index, file in enumerate(files):
            ep = read(file)
            record, teacher = [read(file.parent / n) for n in ("terminal_score_probe.json", "terminal_teacher.json")]
            if teacher.get("schema")!="o1-raw-terminal-teacher-v1":raise ValueError("old teacher receipt rejected")
            utility = validate_probe(record)
            target = record["legacy_outcome"]
            if teacher["teacher_outcome"] != target or ep["outcome"] != record["legacy_outcome"]:
                raise ValueError("元票または教師値の不一致")
            if teacher["arm"] != "Ctrain" or teacher["dense_actor_return_weight"] != 1:
                raise ValueError("群/係数が不一致")
            witness = check_episode_blocks(file, ep, audit_moments, lambda b: cloudpickle.loads(bz2.decompress(b)))
            if mode == "smoke" and witness["pruned_blocks"]: raise ValueError("疎通momentの欠損")
            info = ep["generation"]
            from pmix_route import opponent, C0_MODEL_SHA, B26_MODEL_SHA
            expected_kind = opponent("Ctrain" if arm == "Ctrain" else "Pmix", info["index"])
            adapter = ep["adapter"]
            if info.get("opponent_kind") != expected_kind or adapter.get("opponent_kind") != expected_kind:
                raise ValueError("opponent route mismatch")
            if expected_kind in ("C0", "B26"):
                expected_sha = C0_MODEL_SHA if expected_kind == "C0" else B26_MODEL_SHA
                if adapter.get("verified_opponent_weight_sha256") != expected_sha or adapter.get("submitted_policy_calls", 0) < 1:
                    raise ValueError("fixed opponent verification missing")
            elif adapter.get("verified_opponent_weight_sha256") is not None:
                raise ValueError("unexpected H4 weight")
            cfg = read(root / "config.json")
            if info["index"] != index + offset or info["seed"] != cfg["pool"]["seed"] + index + offset:
                raise ValueError("中央seedが不一致")
            physical.append((info["scenario_sha256"], ep["initial_state_sha256"]))
        if list((root / "numeric_diagnostics").rglob("failure.json")) or list((root / "episodes").glob("*/failure.json")):
            raise ValueError("故障原票が存在")
        checkpoints = [read(p) for p in (root / "training/policies/checkpoints").glob("Learner-*.json")]
        selected = select_checkpoint(checkpoints, 1800 if mode == "smoke" else 10800, mode)
        weight = Path(selected["path"])
        if not weight.resolve().is_relative_to(root.resolve()) or sha(weight) != selected["sha256"]:
            raise ValueError("選択重みの束縛不一致")
        final = torch.load(weight, map_location="cpu", weights_only=True)
        if not all(torch.isfinite(v).all() for v in final.values()) or not any(not torch.equal(final[k], v) for k,v in initial.items()):
            raise ValueError("重みが非有限または更新されていない")
        obs, action, aux = cloudpickle.loads((root / "spaces.pkl").read_bytes())
        config = dict(read(runtime / "repo/C0/model_config.json"), custom_classes={}, auxiliary_task_truth_space=aux)
        model = R8ContestTorchNNSampleForHandyRL(obs, action, getActionDistributionClass(action), config)
        model.load_state_dict(final, strict=True)
        result[arm] = dict(status="passed", completed_matches=len(files), optimizer_updates=report["optimizer_updates"],
            checkpoint=str(weight.relative_to(out)), checkpoint_sha256=sha(weight), strict_cpu_load=True, clock=timing)
        scenarios[arm] = physical
    # 疎通の中央カードは4件すべて固定。本学習の非同期発行数は同数とは仮定しない。
    # 異なるNotebook間の初期物理は全API回収後にhost側で照合する。
    if len({read(out / mode / arm / "arm_report.json")["gpu_uuid"] for arm in result}) != 1:
        raise ValueError("GPU UUID differs")
    save(out / "native_verification.json", dict(status="passed", mode=mode, arms=result,
         main_started=mode == "main", performance_samples_added=0))


if __name__ == "__main__": verify(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4])
