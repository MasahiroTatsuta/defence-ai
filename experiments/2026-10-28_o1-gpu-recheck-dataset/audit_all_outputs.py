"""停止後に全POST版の終端・全API原本・保存4セルを独立再監査する。"""
import ast
import hashlib
from pathlib import Path
from common import HERE, ROOT, read, save, sha, stamp, verified_tls


def audit():
    state = read(HERE / "recovery_only_state.json")
    assert state["status"] == "all_submitted_versions_terminal_and_recovered" and not state["active_session"]
    attempts, total_files, total_bytes, gpu_leases = [], 0, 0, 0
    for execution in sorted((HERE / "runs").glob("*/job01/execution.json")):
        job = execution.parent
        if not (job / "post_once.lock").exists(): continue
        e, request = read(execution), read(job / "request.json")
        archive = job / "recovered"
        inventory = read(archive / "inventory.json")
        assert set(inventory) == {str(p.relative_to(archive)) for p in archive.rglob("*") if p.is_file() and p != archive / "inventory.json"}
        for name, pin in inventory.items():
            p = (archive / name).resolve()
            assert p.is_relative_to(archive.resolve()) and p.stat().st_size == pin["bytes"] and sha(p) == pin["sha256"]
        listed = read(archive / "output-list.json")
        expected = {"files/"+(r.get("fileName") or r["fileNameNullable"]) for r in listed}
        assert expected == {n for n in inventory if n.startswith("files/")}
        meta, status = read(archive / "metadata.json"), read(archive / "status.json")
        assert status["status"] in ("complete", "error", "cancelAcknowledged")
        assert meta["currentVersionNumber"] == 1 and meta["ref"] == request["slug"]
        for name in ("isPrivate", "enableGpu", "enableTpu", "enableInternet", "dockerImage"):
            assert meta[name] == request[name], name
        assert set(meta["kernelDataSources"]) == set(request["kernelDataSources"])
        assert meta["datasetDataSources"] == request["datasetDataSources"]
        saved = read(archive / "notebook.ipynb")
        sources = ["".join(c["source"]) for c in saved["cells"] if c["cell_type"] == "code"]
        assert len(sources) == 4
        assert [hashlib.sha256(s.encode()).hexdigest() for s in sources] == e["cell_sha256"]
        for source in sources: ast.parse(source, feature_version=(3, 10))
        item = dict(attempt=job.parents[0].name, kernel_ref=meta["ref"], remote_status=status["status"],
            raw_files=len(inventory), raw_bytes=sum(v["bytes"] for v in inventory.values()),
            inventory_sha256=sha(archive / "inventory.json"), saved_four_cells_and_metadata_verified=True)
        if request["enableGpu"]:
            gpu_leases += request["sessionTimeoutSeconds"]
            summary, = list((archive / "files").rglob("summary.json"))
            assert read(summary)["status"] == "failed_environment"
            assert not list((archive / "files").rglob("episode.json"))
            assert not list((archive / "files").rglob("optimizer_steps.jsonl"))
            item.update(native_matches=0, optimizer_updates=0, native_fixed_batch_verified=False)
        attempts.append(item)
        total_files += item["raw_files"]
        total_bytes += item["raw_bytes"]
    assert len(attempts) == 4 and gpu_leases <= 28800
    roots = [ROOT / "experiments" / name for name in (
        "2026-10-27_full-pipeline-budget", "2026-10-27_o1-measurement-first",
        "2026-10-27_o1-generator-native", "2026-10-27_o1-generator-rest", "2026-10-28_o1-through-zip")]
    metadata = sum(p.stat().st_size for root in roots for p in root.rglob("*")
                   if p.is_file() and "recovered" not in p.parts and "__pycache__" not in p.parts)
    assert metadata <= 64*1024**2
    verified_tls()
    from transport import API, get, token
    quota = get(API + "/kernels/quota", token())
    save(HERE / "quota_final.json", quota)
    baseline = read(HERE / "quota_initial.json")
    seconds = lambda value:float(value.get("seconds", 0))+float(value.get("nanos", 0))/1e9
    assert quota["quotaRefreshTime"] == baseline["quotaRefreshTime"]
    used = seconds(quota["gpuQuota"]["timeUsed"])-seconds(baseline["gpuQuota"]["timeUsed"])
    assert 0 <= used <= 28800
    result = dict(status="all_submitted_versions_all_originals_independently_verified", completed_utc=stamp(),
        attempts=attempts, raw_files=total_files, raw_bytes=total_bytes,
        local_submitted_gpu_maximum_lease_seconds=gpu_leases, reported_gpu_usage_seconds=used,
        gpu_cap_seconds=28800, future_main_started=False, gpu_native_smoke_passed=False,
        native_matches=0, optimizer_updates=0, performance_samples_added=0,
        metadata_bytes=metadata, metadata_cap_bytes=64*1024**2,
        reserved_full_pipeline_bytes=9714641674, retention_cap_bytes=10*1024**3,
        stop_new_posts_remains=True, quota_final_sha256=sha(HERE / "quota_final.json"))
    save(HERE / "independent_verification.json", result)
    print({k:result[k] for k in ("status", "raw_files", "raw_bytes", "reported_gpu_usage_seconds", "metadata_bytes")})


if __name__ == "__main__": audit()
