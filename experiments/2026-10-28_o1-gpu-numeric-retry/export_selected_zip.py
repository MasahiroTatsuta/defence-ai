"""停止後の既選択R0を同一bytesで出力。未検証のO1疎通重みは提出しない。"""
import ast
import hashlib
from pathlib import Path
import shutil
import zipfile
from common import HERE, ROOT, read, save, sha, stamp


def export():
    assert read(HERE / "STOP_NEW_POSTS.json")["status"] == "no_further_posts_recovery_only"
    state = read(HERE / "recovery_only_state.json")
    assert state["status"] == "all_submitted_versions_terminal_and_recovered" and not state["active_session"]
    old = ROOT / "experiments/2026-10-22_r0-final-zip"
    proof = read(old / "completion.json")
    assert proof["status"] == "submission_zip_offline_verified"
    assert proof["verified_matches"] == 7 and proof["canonical_match_errors"] == 0
    assert proof["all_required_functions_actual_policy_verified"]
    assert proof["actual_zip_bytes_equal_local_desktop_and_after_matches"]
    audits = []
    for entry in proof["canonical"]:
        attempt = old / entry["attempt"]
        report = read(attempt / "job01/recovery_report.json")
        assert sha(attempt / "job01/recovery_report.json") == entry["report_sha256"]
        assert report["submission_zip_offline_verified_for_assigned_cards"]
        assert report["zip_sha256"] == proof["package"]["zip_sha256"]
        archive = attempt / "job01/recovered"
        inventory = read(archive / "inventory.json")
        actual = {str(p.relative_to(archive)) for p in archive.rglob("*") if p.is_file() and p != archive / "inventory.json"}
        assert actual == set(inventory)
        for name, pin in inventory.items():
            path = (archive / name).resolve()
            assert path.is_relative_to(archive.resolve())
            assert path.stat().st_size == pin["bytes"] and sha(path) == pin["sha256"]
        metadata = read(archive / "metadata.json")
        assert read(archive / "status.json")["status"] == "complete"
        assert metadata["isPrivate"] and not any(metadata[k] for k in ("enableGpu", "enableTpu", "enableInternet"))
        assert metadata["dockerImage"] == read(attempt / "spec.json")["docker_image"]
        assert metadata["currentVersionNumber"] == 1 and metadata["ref"] == report["kernel_ref"]
        def cells(path):
            return [ast.dump(ast.parse("".join(c["source"]))) for c in read(path)["cells"] if c["cell_type"] == "code"]
        assert len(cells(archive / "notebook.ipynb")) == 4
        assert cells(archive / "notebook.ipynb") == cells(attempt / "notebook.ipynb")
        audits.append(dict(attempt=str(attempt.relative_to(ROOT)), verified_matches=entry["verified_matches"],
            raw_files=len(inventory), inventory_sha256=sha(archive / "inventory.json"), report_sha256=entry["report_sha256"]))
    assert sum(a["verified_matches"] for a in audits) == 7
    source = ROOT / "submissions/learnerr0_e30_20261027_ready.zip"
    expected = proof["package"]
    assert sha(source) == expected["zip_sha256"]
    with zipfile.ZipFile(source) as archive:
        names = archive.namelist()
        assert len(names) == len(set(names)) == 13 and archive.testzip() is None
        assert all(Path(n).name == n for n in names)
        assert {n: hashlib.sha256(archive.read(n)).hexdigest() for n in names} == expected["files_sha256"]
        functions = {n.name for n in ast.parse(archive.read("__init__.py")).body if isinstance(n, ast.FunctionDef)}
        assert {"getUserAgentClass", "getUserAgentModelConfig", "isUserAgentSingleAsset", "getUserPolicy"} <= functions
        for name in names:
            if name.endswith(".py"): ast.parse(archive.read(name), feature_version=(3, 10))
    destination = ROOT / "submissions/learnerr0_e30_20261028_ready.zip"
    desktop = Path.home() / "Desktop" / destination.name
    for path in (destination, desktop):
        if path.exists(): assert sha(path) == expected["zip_sha256"]
        else: shutil.copy2(source, path)
    assert sha(destination) == sha(desktop) == expected["zip_sha256"]
    assert destination.stat().st_size < 64_000_000
    record = dict(status="selected_R0_exported_O1_not_adopted", at=stamp(),
        package=dict(name=destination.name, path=str(destination), desktop_path=str(desktop),
            bytes=destination.stat().st_size, sha256=sha(destination)),
        prior_seven_actual_zip_cpu_offline_matches_reaudited=audits,
        inherited_by_exact_zip_bytes=True, new_final_validation_matches=0,
        O1_main_training_runs=0, O1_performance_matches=0, O1_adopted=False,
        weights_policy_or_args_changed=False, competition_submission=False,
        stopping_reason=str(HERE / "STOP_NEW_POSTS.json"),
        prior_zip_completion_sha256=sha(old / "completion.json"))
    save(HERE / "zip_readiness.json", record)
    print(record["package"])


if __name__ == "__main__": export()
