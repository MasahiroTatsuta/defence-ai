"""本段階の軽量回帰・保存方式レビュー。native/ML/外部APIは起動しない。"""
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
        raise SystemExit("Python3.10の標準ライブラリ検査だけを実行する")
    base = HERE / "check_runs"
    base.mkdir(exist_ok=True)
    run = base / f"run{len(list(base.iterdir())) + 1:03d}"
    run.mkdir()
    commands = [["tests/" + name] for name in (
        "test_shared_source.py", "test_terminal_score_probe.py", "test_terminal_score_neutrality.py",
        "test_score_probe_connection.py", "test_official_terminal_score.py", "test_simulator_v110_migration.py",
    )] + [[str((HERE / "review_storage.py").relative_to(ROOT))]]
    checks = []
    for index, args in enumerate(commands, 1):
        result = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True)
        text = result.stdout + result.stderr
        path = run / f"{index:02d}.txt"
        path.write_text(text)
        count = re.search(r"Ran (\d+) tests", text)
        checks.append(dict(command=[".venv/bin/python", *args], returncode=result.returncode,
                           tests=int(count[1]) if count else None, log=str(path.relative_to(ROOT)),
                           sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        if result.returncode:
            print(text)
            break
    passed = len(checks) == len(commands) and all(c["returncode"] == 0 for c in checks)
    if passed:
        for name in ("storage_review.json", "source_manifest.json", "source_bundle_reference.json"):
            with (run / name).open("xb") as stream:
                stream.write((HERE / name).read_bytes())
    report = dict(status="passed_local_implementation_only" if passed else "failed", checks=checks,
                  new_native_or_ml_or_ray_runs=0, new_training_or_performance_matches=0,
                  native_neutrality_passed=False)
    for path in (run / "checks.json", HERE / "checks.json"):
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(dict(status=report["status"], tests=sum(c["tests"] or 0 for c in checks),
                          logs=str(run.relative_to(ROOT))), ensure_ascii=False))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
