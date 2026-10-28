"""GPU疎通と本学習の専用実行口。Macでは起動しない。"""
import os
from pathlib import Path
import subprocess
import sys
import time


def run(runtime, out, mode):
    if sys.platform != "linux" or sys.version_info[:2] != (3, 10) or mode not in ("smoke", "main"):
        raise RuntimeError("Kaggle Linux Python3.10 only")
    from io_utils import read, save, sha
    from terminal_batch import validate_fixed_batch_report
    from arm_runner import run as run_arm
    runtime, out = Path(runtime), Path(out)
    deadline = float(os.environ["POOL_NOTEBOOK_DEADLINE"])
    if mode == "main" and read(out / "recovered_smoke_gate.json")["status"] != "all_smoke_api_outputs_verified":
        raise ValueError("全API回収済み疎通ゲートが必要")
    uuids = []
    for ordinal, arm in enumerate(("Ctrain", "O1")):
        folder = out / mode / arm
        folder.mkdir(parents=True, exist_ok=False)
        text = (runtime / mode / arm / "config.json").read_text().replace("{OUT}", str(out)).replace("{RUNTIME}", str(runtime))
        (folder / "config.json").write_text(text)
        cfg = read(folder / "config.json")
        from o1_initial_binding import validate_initial_binding
        validate_initial_binding(cfg, str(runtime / "initial/model.pth"))
        if cfg["train_args"]["Learner"]["actor_return_weight"] != 1:
            raise ValueError("密報酬係数は1固定")
        if mode == "main" and deadline-time.monotonic() < (2-ordinal)*11220+600:
            raise TimeoutError("各3hを短縮せず両群を完了する時間が不足")
        env = dict(os.environ, POOL_ARM_DIR=str(folder), POOL_TEACHER_ARM=arm,
            H4_DIAGNOSTIC_DIR=str(folder / "numeric_diagnostics"))
        if mode == "smoke":
            with (folder / "numeric_selftest.log").open("x") as log:
                subprocess.run([sys.executable, "-B", str(runtime / "helpers/selftest_extra.py"),
                    str(folder / "numeric_selftest")], cwd=runtime / "repo", env=env,
                    stdout=log, stderr=subprocess.STDOUT, check=True, timeout=300)
            test = read(folder / "numeric_selftest/selftest.json")
            if test["status"] != "passed" or test["valid_action_faults_rejected"] != 3 or test["real_torch_weight_cache_cases"] != 4:
                raise ValueError("実CUDA数値検査の失敗")
            env["POOL_R1_CAPTURE_BATCH_PATH"] = str(folder / "fixed_batch.pt")
        run_arm([sys.executable, "-B", str(runtime / "helpers/launch_arm.py"), str(folder / "config.json")],
            folder / "training.log", cwd=runtime / "repo", env=env,
            timeout=2220 if mode == "smoke" else 11220, deadline=deadline-600)
        report = read(folder / "arm_report.json")
        if not report["normal_shutdown"] or report["replay"]["untrainable_records"] != 0:
            raise ValueError("不完全な終了またはreplay")
        if mode == "smoke":
            if report["completed_matches"] != 4 or report["issued_matches"] != 4 or report["optimizer_updates"] < 32:
                raise ValueError("4完走/32実更新が必要")
            with (folder / "fixed_batch_check.log").open("x") as log:
                subprocess.run([sys.executable, "-B", str(runtime / "gpu_verify.py"),
                    "--batch", str(folder / "fixed_batch.pt"), "--reference-train", str(runtime / "reference_train.py"),
                    "--candidate-train", str(runtime / "repo/handyrl/train.py"),
                    "--candidate-sha", sha(runtime / "repo/handyrl/train.py"), "--out", str(folder / "fixed_batch_check.json")],
                    cwd=runtime / "repo", env=env, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=300)
            validate_fixed_batch_report(read(folder / "fixed_batch_check.json"))
        elif (report["completed_matches"] < 16 or report["optimizer_updates"] < 1000
              or report["epoch"] < 3 or report["elapsed_seconds"] < 10800):
            raise ValueError("各3h・16完走・1000更新・epoch3を満たさない")
        uuids.append(report["gpu_uuid"])
        print(mode, arm, "completed", report["completed_matches"], "updates", report["optimizer_updates"], flush=True)
    if len(set(uuids)) != 1 or uuids[0] == "None":
        raise ValueError("両群のGPU UUIDが不一致")
    save(out / (mode + "_result.json"), dict(status="passed", gpu_uuid=uuids[0],
        mode=mode, main_started=mode == "main", performance_samples_added=0))


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
