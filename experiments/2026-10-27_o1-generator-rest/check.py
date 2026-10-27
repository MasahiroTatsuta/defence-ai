"""native起動前のstdlib/stub検査。実ASRC/NN/Rayをローカルでは起動しない。"""
import ast
import base64
import contextlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from common import HERE, ROOT, read, save, sha
import build
sys.path.insert(0, str(ROOT))
from kaggle_nb.shared_source import verify_bundle


def main():
    assert sys.version_info[:2] == (3, 10)
    manifest = read(HERE / "build_manifest.json")
    assert sha(HERE / "campaign.json") == manifest["campaign_sha256"]
    assert sha(HERE / "protocol.json") == manifest["protocol_sha256"]
    for name, pin in manifest["source_files"].items():
        assert sha(ROOT / name) == pin, name
    reference = read(HERE / "source_input_reference.json")
    archive = Path(read(HERE / "campaign.json").get("source_archive_path", HERE / "bundles/shared_generator_sources.zip"))
    verify_bundle(archive, reference)
    # Source-only Notebookの実4セルを実行。/kaggle/workingだけを一時パスへ置換する。
    with tempfile.TemporaryDirectory() as temporary:
        temporary = Path(temporary)
        build.notebook("sources", temporary, deadline_utc="2099-01-01T00:00:00+00:00")
        nb = read(temporary / "notebook.ipynb")
        namespace = {}
        with contextlib.redirect_stdout(io.StringIO()):
            for cell in nb["cells"]:
                source = cell["source"].replace("/kaggle/working/o1_generator_shared_sources", str(temporary / "output"))
                exec(compile(source, "source-only-cell", "exec"), namespace)
        assert read(temporary / "output/source_input_reference.json") == reference
        assert sha(temporary / "output/shared_generator_sources.zip") == sha(archive)
        assert read(temporary / "output/receipt.json")["native_matches"] == 0
    with tempfile.TemporaryDirectory() as temporary:
        for identity in ("H4_Blue", "B26_Red", "B26_Blue"):
            build.notebook(identity, Path(temporary), deadline_utc="2099-01-01T00:00:00+00:00", source_input="fixture/input")
            assert len(read(Path(temporary) / "notebook.ipynb")["cells"]) == 4
    for path in [ROOT / "kaggle_nb/generator_score_rest_runner.py", ROOT / "kaggle_nb/generator_score_rest_recorder.py"] + list(HERE.glob("*.py")):
        ast.parse(path.read_text(), feature_version=(3, 10))
    tests = ("test_generator_score_rest_recorder.py", "test_generator_rest_controller.py", "test_generator_rest_audit.py",
        "test_generator_score_recorder.py", "test_generator_native_controller.py",
        "test_cow_retention.py", "test_full_pipeline_budget.py", "test_shared_source.py",
        "test_terminal_score_probe.py", "test_terminal_score_neutrality.py", "test_score_probe_connection.py",
        "test_official_terminal_score.py", "test_simulator_v110_migration.py")
    runs = HERE / "test_runs"
    runs.mkdir(exist_ok=True)
    run = runs / f"run{len(list(runs.iterdir()))+1:03d}"
    run.mkdir()
    checks = []
    for index, name in enumerate(tests, 1):
        result = subprocess.run([sys.executable, "tests/"+name], cwd=ROOT, capture_output=True, text=True)
        log = result.stdout + result.stderr
        path = run / f"{index:02d}.txt"
        path.write_text(log)
        count = re.search(r"Ran (\d+) tests", log)
        checks.append(dict(name=name, returncode=result.returncode, count=int(count[1]) if count else 0,
                           log_sha256=sha(path)))
        if result.returncode:
            print(log)
            raise SystemExit(1)
    data = dict(status="passed", tests=sum(c["count"] for c in checks), checks=checks,
        source_only_four_cells_roundtrip=True, native_notebook_four_cells_python310_syntax=True,
        build_manifest_sha256=sha(HERE / "build_manifest.json"),
        local_ml_ray_asrc_runs=0, kaggle_posts=0)
    save(run / "checks.json", data)
    save(HERE / "checks.json", data)
    print(json.dumps(dict(status="passed", tests=data["tests"], source_cells_roundtrip=True)))


if __name__ == "__main__":
    main()
