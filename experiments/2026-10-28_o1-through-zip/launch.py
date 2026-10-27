"""O1専用の一度だけPOST・全原票回収。GPU全試行8h/保持10GiBを維持。"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import urllib.request
from common import HERE, ROOT, OWNER, read, save, sha, stamp, verified_tls
sys.path.insert(0, str(ROOT))
from transport import API, get, token, open_api
from platform_api import query, live_slots, listing, input_status
from recover import fetch
from build import notebook

TERMINAL = {"complete", "error", "cancelAcknowledged"}


def prepare(kind):
    if (HERE / "STOP_NEW_POSTS.json").exists():
        raise RuntimeError("安全停止中。投入済み版の全回収のみ実施し、新POSTしない")
    assert kind in ("sources", "smoke", "main")
    verified_tls()
    check = read(HERE / "checks.json")
    assert check["status"] == "passed" and check["source_reference_sha256"] == sha(HERE / "source_reference.json")
    for name, pin in check["sources"].items(): assert sha(ROOT / name) == pin, name
    raw_budget = read(ROOT / "experiments/2026-10-27_o1-measurement-first/preparation/budget_report.json")
    assert raw_budget["total_reserved_bytes"] <= 10*1024**3
    assert shutil.disk_usage(ROOT).free >= 12*1024**3
    attempts = list((HERE / "runs").glob("*/job01/execution.json"))
    stage_caps = dict(sources=16*1024**2, smoke=240*1024**2, main=768*1024**2)
    retry_reserved = sum(max(0, sum(read(p)["kind"] == k for p in attempts)-1)*cap for k,cap in stage_caps.items())
    if any(read(p)["kind"] == kind for p in attempts): retry_reserved += stage_caps[kind]
    assert retry_reserved <= 1024**3, "GPU/source再試行保持枠1GiB超過"
    ordinal = len(list((HERE / "runs").iterdir()))+1 if (HERE / "runs").exists() else 1
    attempt = HERE / "runs" / f"{ordinal:03d}_{kind}"
    snap = attempt / "job01/preflight"
    snap.mkdir(parents=True, exist_ok=False)
    credential = token()
    owned, active = live_slots(credential, snap)
    assert len(active) < 5
    cpu_spec = read(ROOT / "experiments/2026-10-27_o1-generator-rest/campaign.json")
    base = get(API + "/kernels/pull?" + query("defence-ai7"), credential)["metadata"]
    assert base["currentVersionNumber"] == 2 and base["enableGpu"] is True and base["machineShape"] == "NvidiaTeslaT4"
    save(snap / "gpu-reference.json", base)
    spec = dict(kind=kind, mode=kind, dataset_input=cpu_spec["dataset_input"],
        cpu_image=cpu_spec["docker_image"], gpu_image=base["dockerImage"],
        initial_zip_sha256="62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13",
        initial_weight_sha256=read(HERE / "preparation.json")["initial_weight_sha256"],
        source_reference_sha256=sha(HERE / "source_reference.json"),
        lease_seconds=14400 if kind == "sources" else 3600 if kind == "smoke" else 25200,
        run_name="o1_" + kind + "_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        archived_input_proofs=cpu_spec["archived_input_proofs"])
    inputs = []
    if kind != "sources":
        assert not any(a.get("enableGpu") for a in active), "別GPU実行枠が使用中"
        prior = read(HERE / "source_gate.json")
        inputs = [prior["kernel_ref"], OWNER+"/defence-ai270", OWNER+"/defence-ai401"]
        quota = get(API + "/kernels/quota", credential)
        save(snap / "quota.json", quota)
        baseline = read(HERE / "quota_initial.json")
        seconds = lambda d:d.get("seconds", 0)+d.get("nanos", 0)/1e9
        assert quota["quotaRefreshTime"] == baseline["quotaRefreshTime"]
        gpu = quota["gpuQuota"]
        used = seconds(gpu["timeUsed"])-seconds(baseline["gpuQuota"]["timeUsed"])
        reserved = seconds(gpu.get("timeReserved", {}))
        if kind == "smoke":
            spec["lease_seconds"] = min(3600, int(28800-used-reserved-25200))
            assert spec["lease_seconds"] >= 2400, "再疎通と両群3hを8h内に収める予算がない"
        assert used >= 0 and used+reserved+spec["lease_seconds"] <= 28800
        assert seconds(gpu["totalTimeAllowed"])-seconds(gpu["timeUsed"])-reserved >= spec["lease_seconds"]
        # 最初の疎通起動には本学習25200秒も予約。失敗/無応答の旧使用量も除外しない。
        future = 25200 if kind == "smoke" else 0
        assert used+reserved+spec["lease_seconds"]+future <= 28800
        spec["gpu_used_seconds_before_post"] = used
        if kind == "main":
            gate = read(HERE / "smoke_gate.json")
            assert gate["status"] == "all_smoke_api_outputs_verified"
            spec["smoke_gate"] = gate
            inputs.append(gate["kernel_ref"])
        for ref in inputs:
            meta = get(API + "/kernels/pull?" + query(ref.split("/")[-1]), credential)["metadata"]
            save(snap / (ref.split("/")[-1]+".json"), meta)
            assert meta["currentVersionNumber"] == 1
            input_status(spec, ref, credential, snap)
        datasets = listing("datasets", credential, snap)
        dataset, = [d for d in datasets if d["ref"] == spec["dataset_input"]]
        assert dataset["currentVersionNumber"] == cpu_spec["dataset_input_version"] and dataset["isPrivate"]
    used_numbers = [int(m[1]) for row in owned if (m := re.fullmatch(OWNER+r"/defence-ai(\d+)", row["ref"]))]
    used_numbers += [int(read(p)["slug"].removeprefix("defence-ai")) for p in attempts]
    notebook(kind, attempt, spec)
    save(attempt / "spec.json", spec)
    cells = read(attempt / "notebook.ipynb")["cells"]
    save(attempt / "job01/execution.json", dict(kind=kind, slug="defence-ai"+str(max(used_numbers)+1),
        version=1, created_utc=stamp(), kernel_inputs=inputs, notebook_sha256=sha(attempt / "notebook.ipynb"),
        cell_sha256=[hashlib.sha256(c["source"].encode()).hexdigest() for c in cells],
        all_raw_cap_bytes=(16 if kind == "sources" else 240 if kind == "smoke" else 768)*1024**2,
        lease_seconds=spec["lease_seconds"], spec_sha256=sha(attempt / "spec.json")))
    paths = [str((attempt / n).relative_to(ROOT)) for n in ("spec.json", "notebook.ipynb", "job01/execution.json")]
    subprocess.run(["git", "add", "--", *paths], check=True)
    subprocess.run(["git", "-c", "gc.auto=0", "commit", "--quiet", "-m", "O1 isolated attempt " + attempt.name], check=True)
    return attempt


def push(attempt):
    if (HERE / "STOP_NEW_POSTS.json").exists():
        raise RuntimeError("安全停止中。POSTを拒否")
    dest = attempt / "job01"
    execution, spec = read(dest / "execution.json"), read(attempt / "spec.json")
    assert sha(attempt / "notebook.ipynb") == execution["notebook_sha256"]
    assert sha(attempt / "spec.json") == execution["spec_sha256"]
    gpu = execution["kind"] != "sources"
    request = dict(id=0, slug=OWNER+"/"+execution["slug"], newTitle=execution["slug"],
        text=json.dumps(read(attempt / "notebook.ipynb"), ensure_ascii=False), language="python", kernelType="notebook",
        isPrivate=True, enableGpu=gpu, enableTpu=False, enableInternet=gpu,
        datasetDataSources=[spec["dataset_input"]] if gpu else [], kernelDataSources=execution["kernel_inputs"],
        competitionDataSources=[], modelDataSources=[], sessionTimeoutSeconds=execution["lease_seconds"],
        dockerImage=spec["gpu_image"] if gpu else spec["cpu_image"], dockerImagePinningType="original")
    if gpu: request["machineShape"] = "NvidiaTeslaT4"
    save(dest / "request.json", request)
    with (dest / "post_once.lock").open("x") as stream: stream.write(stamp()+"\n")
    save(dest / "post.json", dict(status="acceptance_unknown", at=stamp()))
    req = urllib.request.Request(API+"/kernels/push", data=json.dumps(request, ensure_ascii=False).encode(),
        headers={"Authorization":"Bearer "+token(),"Content-Type":"application/json"}, method="POST")
    with open_api(req, timeout=120) as response: result = json.loads(response.read())
    save(dest / "response.json", result)
    assert not result.get("error") and result["versionNumber"] == 1


def recover(attempt):
    dest = attempt / "job01"
    execution, spec = read(dest / "execution.json"), read(attempt / "spec.json")
    archive = dest / "recovered"
    fetch(execution["slug"], archive)
    inventory = read(archive / "inventory.json")
    for name,pin in inventory.items():
        p = archive / name
        assert sha(p) == pin["sha256"] and p.stat().st_size == pin["bytes"]
    size = sum(p["bytes"] for p in inventory.values())
    assert size <= execution["all_raw_cap_bytes"]
    metadata = read(archive / "metadata.json")
    assert metadata["currentVersionNumber"] == 1 and metadata["isPrivate"] and not metadata["enableTpu"]
    gpu = execution["kind"] != "sources"
    assert metadata["enableGpu"] is gpu and metadata["enableInternet"] is gpu
    assert metadata["dockerImage"] == (spec["gpu_image"] if gpu else spec["cpu_image"])
    assert metadata["datasetDataSources"] == ([spec["dataset_input"]] if gpu else [])
    assert metadata["machineShape"] == ("NvidiaTeslaT4" if gpu else "None")
    assert set(metadata["kernelDataSources"]) == set(execution["kernel_inputs"])
    nb = read(archive / "notebook.ipynb")
    assert [hashlib.sha256("".join(c["source"]).encode()).hexdigest() for c in nb["cells"]] == execution["cell_sha256"]
    report = dict(status="all_raw_recovered", verified_matches=0, raw_bytes=size,
        inventory_sha256=sha(archive / "inventory.json"), kernel_ref=OWNER+"/"+execution["slug"], version=1)
    save(dest / "raw_recovery.json", report)
    assert read(archive / "status.json")["status"] == "complete", "実行失敗。原本は全回収済み"
    if not gpu:
        reference, = list((archive / "files").rglob("source_input_reference.json"))
        bundle = reference.parent / "o1_learning_sources.zip"
        from kaggle_nb.shared_source import verify_bundle
        verify_bundle(bundle, read(HERE / "source_reference.json"))
        assert read(reference) == read(HERE / "source_reference.json")
        save(HERE / "source_gate.json", {**report, "status":"all_source_api_outputs_verified"})
    else:
        native, = list((archive / "files").rglob("native_verification.json"))
        value = read(native)
        assert read(native.parent / "completion.json")["status"] == "passed_pending_api_recovery"
        assert read(native.parent / "completion.json")["inventory_sha256"] == sha(native.parent / "evidence_inventory.json")
        for name, pin in read(native.parent / "evidence_inventory.json").items():
            assert Path(name).is_absolute() is False and ".." not in Path(name).parts
            p = native.parent / name
            assert p.stat().st_size == pin["bytes"] and sha(p) == pin["sha256"]
        from src.terminal_teacher import validate_probe
        for probe in native.parent.rglob("terminal_score_probe.json"):
            record = read(probe)
            utilities = validate_probe(record)
            receipt = read(probe.parent / "terminal_teacher.json")
            assert receipt["teacher_outcome"] == (utilities if receipt["arm"] == "O1" else record["legacy_outcome"])
            assert receipt["dense_actor_return_weight"] == 1
        assert value["status"] == "passed" and value["mode"] == execution["kind"]
        assert sum(v["completed_matches"] for v in value["arms"].values()) >= 8
        report["verified_matches"] = sum(v["completed_matches"] for v in value["arms"].values())
        if execution["kind"] == "smoke":
            for arm in ("Ctrain", "O1"):
                check = read(native.parent / "smoke" / arm / "fixed_batch_check.json")
                assert check["status"] == "passed" and check["exact_original_control_losses_gradients_adam_update"]
                assert check["exact_dense_return_targets_losses_gradients"] and check["terminal_value_advantage_changed"]
            save(HERE / "smoke_gate.json", dict(status="all_smoke_api_outputs_verified",
                native_verification_sha256=sha(native), native_inventory_sha256=sha(native.parent / "evidence_inventory.json"),
                api_inventory_sha256=report["inventory_sha256"], kernel_ref=report["kernel_ref"], version=1))
    report["status"] = "passed_native" if gpu else "sources_verified"
    save(dest / "recovery_report.json", report)
    return report, size
