"""固定保存版のCPU起動・全原票回収・独立検査。失敗原本を上書きしない。"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from common import HERE, ROOT, OWNER, read, save, sha, stamp, verified_tls
from transport import API, get, token, open_api
from platform_api import query, listing, live_slots, input_status
from recover import fetch
from build import notebook, case_spec, initial_gate, FIRST_CAMPAIGN

sys.path.insert(0, str(ROOT))
from kaggle_nb.shared_source import verify_bundle
from kaggle_nb.check_terminal_score_neutrality import check_recovered_pair
TERMINAL = {"complete", "error", "cancelAcknowledged"}


def frozen():
    manifest, spec = read(HERE / "build_manifest.json"), read(HERE / "campaign.json")
    assert sha(HERE / "campaign.json") == manifest["campaign_sha256"]
    assert sha(HERE / "protocol.json") == manifest["protocol_sha256"] == spec["protocol_sha256"]
    for name, expected in manifest["source_files"].items():
        assert sha(ROOT / name) == expected, name
    verify_bundle(Path(spec.get("source_archive_path", HERE / "bundles/shared_generator_sources.zip")), read(HERE / "source_input_reference.json"))
    proof = read(HERE / "checks.json")
    assert proof["status"] == "passed"
    assert proof["build_manifest_sha256"] == sha(HERE / "build_manifest.json")
    assert spec["budget"]["current_cap_bytes"] == 10*1024**3 and not spec["new_training_runs"]
    assert initial_gate() == spec["inherited_first_pair"]
    for gate in spec.get("inherited_condition_gates", {}).values():
        path = HERE / "runs" / gate["attempt"] / "job01"
        assert sha(path / "recovery_report.json") == gate["report_sha256"]
        assert read(path / "recovery_report.json")["status"] == "passed_native"
        assert sha(path / "recovered/inventory.json") == gate["inventory_sha256"]
    return spec


def reservation():
    spec = read(HERE / "campaign.json")
    executions = [read(p) for p in (HERE / "runs").glob("*/job01/execution.json")]
    limits = dict(sources=spec["source_publisher_all_raw_cap_bytes"],
                  **{j["id"]:spec["native_pair_all_raw_cap_bytes"] for j in spec["jobs"]})
    extra = spec["prior_retry_pool_bytes_consumed"] + sum(
        max(0, sum(e["kind"] == kind for e in executions)-1)*cap for kind,cap in limits.items())
    metadata = sum(p.stat().st_size for root in (
        ROOT / "experiments/2026-10-27_full-pipeline-budget",
        ROOT / "experiments/2026-10-27_o1-measurement-first", FIRST_CAMPAIGN, HERE)
        for p in root.rglob("*") if p.is_file() and "recovered" not in p.parts and "__pycache__" not in p.parts)
    budget = spec["budget"]
    return dict(total_reserved_bytes=budget["total_reserved_bytes"], cap_bytes=10*1024**3,
        retries_reserved_bytes=extra, retry_cap_bytes=spec["cpu_all_retry_raw_pool_bytes"],
        metadata_bytes=metadata, metadata_cap_bytes=64*1024**2,
        fits=extra <= spec["cpu_all_retry_raw_pool_bytes"] and metadata <= 64*1024**2
             and budget["total_reserved_bytes"] <= 10*1024**3,
        projected_free_bytes=shutil.disk_usage(ROOT).free-budget["new_bytes_reserved"])


def metadata_matches(meta, execution):
    spec = read(execution["attempt_spec_path"])
    assert meta["currentVersionNumber"] == 1 and meta["isPrivate"] is True
    assert all(meta[k] is False for k in ("enableGpu", "enableTpu", "enableInternet"))
    assert meta["dockerImage"] == spec["docker_image"]
    assert meta["datasetDataSources"] == [spec["dataset_input"]]
    assert set(meta["kernelDataSources"]) == set(execution["kernel_inputs"])
    assert meta["machineShape"] == "None"  # 既存CPU4のAPI表現。nativeでもaffinityを検査する。
    assert meta["ref"] == OWNER + "/" + execution["slug"]


def prepare(kind, *, source_input=None):
    spec = frozen()
    assert kind in ["sources"]+[j["id"] for j in spec["jobs"]]
    clock = HERE / "stage_clock.json"
    if not clock.exists():
        raise ValueError("初回からの期限を継承したstage_clockが必要")
    assert datetime.now(timezone.utc) < datetime.fromisoformat(read(clock)["deadline_utc"])
    if kind != "sources":
        assert source_input
        assert read(HERE / "source_input_gate.json")["kernel_ref"] == source_input
        assert read(HERE / "source_input_gate.json")["status"] == "all_source_input_outputs_verified"
        gates = read(HERE / "condition_gates.json") if (HERE / "condition_gates.json").exists() else {}
        identities = [j["id"] for j in spec["jobs"]]
        for previous in identities[:identities.index(kind)]:
            gate = gates[previous]
            root = HERE / "runs" / gate["attempt"] / "job01"
            assert sha(root / "recovery_report.json") == gate["report_sha256"]
            assert read(root / "recovery_report.json")["status"] == "passed_native"
            assert sha(root / "recovered/inventory.json") == gate["inventory_sha256"]
        spec = case_spec(kind)
    base = HERE / "runs"
    base.mkdir(exist_ok=True)
    number = len(list(base.iterdir())) + 1
    attempt = base / f"{number:03d}_{kind}"
    dest = attempt / "job01"
    snapshot = dest / "preflight"
    snapshot.mkdir(parents=True)
    credential = token()
    owned, active = live_slots(credential, snapshot)
    if len(active) >= 5:
        raise BlockingIOError("Kaggleの5枠が使用中")
    for ref in spec["kernel_inputs"] + ([source_input] if source_input else []):
        data = get(API + "/kernels/pull?" + query(ref.split("/")[-1]), credential)
        save(snapshot / (ref.split("/")[-1] + "-metadata.json"), data["metadata"])
        assert data["metadata"]["currentVersionNumber"] == 1
        input_status(spec, ref, credential, snapshot)
    datasets = listing("datasets", credential, snapshot)
    dataset, = [d for d in datasets if d["ref"] == spec["dataset_input"]]
    assert dataset["isPrivate"] and dataset["currentVersionNumber"] == spec["dataset_input_version"]
    ready = get(API + "/datasets/status/" + spec["dataset_input"], credential)
    save(snapshot / "dataset-status.json", ready)
    assert (ready if isinstance(ready, str) else ready["status"]) == "ready"
    used = [int(m[1]) for row in owned if (m := re.fullmatch(OWNER + r"/defence-ai(\d+)", row["ref"]))]
    used += [int(read(p)["slug"].removeprefix("defence-ai")) for p in base.glob("*/job01/execution.json")]
    reserve = reservation()
    assert reserve["fits"] and reserve["projected_free_bytes"] >= 12*1024**3
    cap = spec["source_publisher_all_raw_cap_bytes"] if kind == "sources" else spec["native_pair_all_raw_cap_bytes"]
    prior_count = sum(read(p)["kind"] == kind for p in base.glob("*/job01/execution.json"))
    assert reserve["retries_reserved_bytes"] + (cap if prior_count else 0) <= reserve["retry_cap_bytes"]
    save(attempt / "spec.json", spec)
    save(attempt / "source_input_reference.json", read(HERE / "source_input_reference.json"))
    hashes = notebook(kind, attempt, deadline_utc=read(clock)["deadline_utc"], source_input=source_input)
    save(dest / "execution.json", dict(kind=kind, slug="defence-ai" + str(max(used)+1), version=1,
         created_utc=stamp(), attempt_spec_path=str(attempt / "spec.json"),
         kernel_inputs=spec["kernel_inputs"]+([source_input] if source_input else []),
         source_input=source_input, cell_sha256=hashes, all_raw_cap_bytes=cap,
         notebook_sha256=sha(attempt / "notebook.ipynb"), source_archive_path=str(spec.get("source_archive_path", HERE / "bundles/shared_generator_sources.zip")),
         attempt_spec_sha256=sha(attempt / "spec.json"), reference_sha256=sha(attempt / "source_input_reference.json"),
         source_commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()))
    save(snapshot / "reservation.json", reserve)
    paths = [str((attempt/n).relative_to(ROOT)) for n in ("notebook.ipynb", "spec.json", "source_input_reference.json", "job01/execution.json")]
    subprocess.run(["git", "add", "--", *paths, str(clock.relative_to(ROOT))], cwd=ROOT, check=True)
    subprocess.run(["git", "-c", "gc.auto=0", "commit", "--quiet", "-m", "O1 native first pair saved attempt " + attempt.name], cwd=ROOT, check=True)
    return attempt


def push(attempt):
    spec = frozen()
    dest = attempt / "job01"
    e = read(dest / "execution.json")
    assert sha(attempt / "notebook.ipynb") == e["notebook_sha256"]
    assert sha(attempt / "spec.json") == e["attempt_spec_sha256"]
    assert sha(attempt / "source_input_reference.json") == e["reference_sha256"]
    request = dict(id=0, slug=OWNER+"/"+e["slug"], newTitle=e["slug"],
        text=json.dumps(read(attempt / "notebook.ipynb"), ensure_ascii=False), language="python", kernelType="notebook",
        isPrivate=True, enableGpu=False, enableTpu=False, enableInternet=False,
        datasetDataSources=[spec["dataset_input"]], kernelDataSources=e["kernel_inputs"],
        competitionDataSources=[], modelDataSources=[], sessionTimeoutSeconds=14400,
        dockerImage=spec["docker_image"], dockerImagePinningType="original")
    save(dest / "request.json", request)
    with (dest / "post_once.lock").open("x") as stream:
        stream.write(stamp()+"\n")
    save(dest / "post.json", dict(status="acceptance_unknown", at=stamp()))
    req = urllib.request.Request(API+"/kernels/push", data=json.dumps(request, ensure_ascii=False).encode(),
          headers={"Authorization": "Bearer "+token(), "Content-Type": "application/json"}, method="POST")
    with open_api(req, timeout=120) as response:
        result = json.loads(response.read())
    save(dest / "response.json", result)
    assert not result.get("error") and result["versionNumber"] == 1
    return current(attempt)


def current(attempt):
    dest = attempt / "job01"
    e = read(dest / "execution.json")
    credential = token()
    pulled = get(API+"/kernels/pull?"+query(e["slug"]), credential)
    metadata_matches(pulled["metadata"], e)
    nb = json.loads(pulled["blob"]["source"])
    assert len(nb["cells"]) == 4
    for cell, digest in zip(nb["cells"], e["cell_sha256"]):
        assert hashlib.sha256("".join(cell["source"]).encode()).hexdigest() == digest
    if (dest / "response.json").exists():
        assert pulled["metadata"]["id"] == read(dest / "response.json")["kernelId"]
    status = get(API+"/kernels/status?"+query(e["slug"]), credential)
    save(dest / "latest-metadata.json", pulled["metadata"])
    save(dest / "latest-status.json", status)
    return status


def recover(attempt):
    e = read(attempt / "job01/execution.json")
    spec = read(attempt / "spec.json")
    status = current(attempt)
    assert status["status"] in TERMINAL
    archive = attempt / "job01/recovered"
    if archive.exists() and not (archive / "inventory.json").exists():
        archive.rename(attempt / "job01" / ("recovery_partial_" + str(time.time_ns())))
    if not (archive / "inventory.json").exists():
        fetch(e["slug"], archive)
    inventory = read(archive / "inventory.json")
    actual = {str(p.relative_to(archive)) for p in archive.rglob("*") if p.is_file() and p != archive / "inventory.json"}
    assert actual == set(inventory)
    for name, pin in inventory.items():
        p = archive / name
        assert p.stat().st_size == pin["bytes"] and sha(p) == pin["sha256"]
    listed = read(archive / "output-list.json")
    assert {"files/"+(x.get("fileName") or x["fileNameNullable"]) for x in listed} == {x for x in inventory if x.startswith("files/")}
    size = sum(v["bytes"] for v in inventory.values()) + (archive / "inventory.json").stat().st_size
    assert size <= e["all_raw_cap_bytes"]
    metadata_matches(read(archive / "metadata.json"), e)
    nb = read(archive / "notebook.ipynb")
    assert len(nb["cells"]) == 4
    assert [hashlib.sha256("".join(c["source"]).encode()).hexdigest() for c in nb["cells"]] == e["cell_sha256"]
    if status["status"] != "complete":
        raise ValueError("failed Notebook全原本を回収済み。成功加算0")
    if e["kind"] == "sources":
        bundle, = list((archive / "files").rglob("shared_generator_sources.zip"))
        verify_bundle(bundle, read(attempt / "source_input_reference.json"))
        saved_ref, = list((archive / "files").rglob("source_input_reference.json"))
        assert read(saved_ref) == read(attempt / "source_input_reference.json")
        report = dict(status="all_source_input_outputs_verified", kernel_ref=OWNER+"/"+e["slug"],
             verified_matches=0, version=1, archive_sha256=sha(bundle), all_files=len(inventory),
             inventory_sha256=sha(archive / "inventory.json"), raw_bytes=size)
    else:
        normal, = list((archive / "files").rglob("normal/manifest.json"))
        measured, = list((archive / "files").rglob("measured/manifest.json"))
        keys = ("ref", "currentVersionNumber", "isPrivate", "enableGpu", "enableInternet", "dockerImage",
                "machineShape", "kernelDataSources", "datasetDataSources")
        meta = read(archive / "metadata.json")
        report = check_recovered_pair(archive, inventory_sha256=sha(archive / "inventory.json"),
             expected_metadata={k:meta[k] for k in keys}, expected_cell_sha256=e["cell_sha256"],
             normal_manifest_name=str(normal.relative_to(archive)), measured_manifest_name=str(measured.relative_to(archive)),
             binding=spec["binding"], source_bundle=Path(e["source_archive_path"]))
        from audit import episode_pair
        report["actual_generator"] = episode_pair(normal.parent, measured.parent, spec)
        report.update(verified_matches=2, kernel_ref=OWNER+"/"+e["slug"], raw_bytes=size,
                      inventory_sha256=sha(archive / "inventory.json"))
    save(attempt / "job01/recovery_report.json", report)
    return report, size


verified_tls()
socket.setdefaulttimeout(45)
