"""COW実filesystem・予算・既存採点/計測の軽量回帰。古い回収出力は書き換えない。"""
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
        raise SystemExit("Python3.10で実行する")
    base = HERE/"test_runs"
    base.mkdir(exist_ok=True)
    run = base/f"run{len(list(base.iterdir()))+1:03d}"
    run.mkdir()
    checks = []
    names = ("test_cow_retention.py", "test_full_pipeline_budget.py", "test_shared_source.py",
             "test_terminal_score_probe.py", "test_terminal_score_neutrality.py", "test_score_probe_connection.py",
             "test_official_terminal_score.py", "test_simulator_v110_migration.py")
    for index, name in enumerate(names, 1):
        result = subprocess.run([sys.executable, "tests/"+name], cwd=ROOT, capture_output=True, text=True)
        text = result.stdout+result.stderr
        path = run/f"{index:02d}.txt"
        path.write_text(text)
        count = re.search(r"Ran (\d+) tests", text)
        checks.append(dict(test=name, returncode=result.returncode, count=int(count[1]) if count else 0,
                           log=str(path.relative_to(ROOT)), log_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        if result.returncode:
            print(text)
            break
    passed = len(checks) == len(names) and all(c["returncode"] == 0 for c in checks)
    data = dict(status="passed" if passed else "failed", tests=sum(c["count"] for c in checks), checks=checks,
                local_asrc_ml_ray_runs=0, native_simulation_matches=0, new_training=0)
    for path in (HERE/"checks.json", run/"checks.json"):
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n")
    print(json.dumps(dict(status=data["status"], tests=data["tests"])))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
