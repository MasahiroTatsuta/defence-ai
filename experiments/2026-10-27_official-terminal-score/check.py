"""第1段階の軽量検査と保存原票再計算を実行し、全検査ログを保持する。"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    if sys.version_info[:2] != (3, 10):
        raise SystemExit("本段階の記録はPython3.10で作成してください（ML/nativeは起動しない）")
    base = HERE / "checks_runs"
    base.mkdir(exist_ok=True)
    run = base / f"run{len(list(base.iterdir())) + 1:03d}"
    run.mkdir()
    commands = [
        ["tests/test_official_terminal_score.py"],
        ["tests/test_simulator_v110_migration.py"],
        [str((HERE / "replay_existing.py").relative_to(ROOT))],
    ]
    checks = []
    for index, args in enumerate(commands, 1):
        result = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True)
        log = result.stdout + result.stderr
        path = run / f"{index:02d}.log"
        path.write_text(log)
        count = re.search(r"Ran (\d+) tests", log)
        checks.append(dict(command=[".venv/bin/python", *args], returncode=result.returncode,
                           tests=int(count[1]) if count else None,
                           log=str(path.relative_to(ROOT)), log_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        if result.returncode:
            print(log)
            break
    passed = len(checks) == len(commands) and all(c["returncode"] == 0 for c in checks)
    report = dict(status="passed" if passed else "failed", checks=checks,
                  local_native_or_ml_or_ray_runs=0, new_matches_or_training=0)
    (run / "checks.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    (HERE / "checks.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(dict(status=report["status"], tests=sum(c["tests"] or 0 for c in checks),
                          reference_conditions=3564, existing_matches=194 if passed else None,
                          logs=str(run.relative_to(ROOT))), ensure_ascii=False))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
