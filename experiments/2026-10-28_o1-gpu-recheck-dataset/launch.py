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
from terminal_batch import validate_fixed_batch_report
from kaggle_nb.o1_gpu_recheck_budget import MAIN_LEASE, SMOKE_LEASE
from kaggle_nb.gpu_reservation import collect, assess, require, key, booking_lock, ReservationError

TERMINAL = {"complete", "error", "cancelAcknowledged"}
LEDGER_ROOTS=[ROOT/'experiments'/name for name in ('2026-10-28_o1-through-zip','2026-10-28_o1-gpu-first','2026-10-28_o1-gpu-retry','2026-10-28_o1-gpu-numeric-retry','2026-10-28_o1-gpu-target-retry','2026-10-28_o1-gpu-recheck')]+[HERE]

def metadata_report():
    roots=[p for p in (ROOT/'experiments').iterdir() if p.is_dir() and (p.name.startswith('2026-10-27_o1-') or p.name.startswith('2026-10-28_o1-') or p.name=='2026-10-27_full-pipeline-budget')]
    size=sum(p.stat().st_size for root in roots for p in root.rglob('*') if p.is_file() and 'recovered' not in p.parts and '__pycache__' not in p.parts and not ('transfer' in p.parts and p.suffix=='.bundle'))
    cap=read(HERE/'full_pipeline_budget.json')['components']['new_inventory_and_protocol_metadata']
    if size+4*1024**2>cap:raise ValueError('metadata全工程枠不足')
    return dict(actual_bytes=size,reserved_next_protocol_bytes=4*1024**2,cap_bytes=cap,transfer_data_charged_in_retry_pool=True)

def campaign_attempts():
    return [p for root in LEDGER_ROOTS for p in sorted((root/'runs').glob('*/job01/execution.json'))]

def storage_report(kind,exclude=None):
    from kaggle_nb.o1_retry_storage_transfer import reservation
    ledger=collect(LEDGER_ROOTS,read(HERE/'quota_initial.json'),OWNER)
    paths=[p for p in campaign_attempts() if exclude is None or p.resolve()!=Path(exclude).resolve()]
    return reservation(paths,ledger,kind,LEDGER_ROOTS)



def verify_current_sources():
    check = read(HERE / 'checks.json')
    assert check['status'] == 'passed' and check['source_reference_sha256'] == sha(HERE/'source_reference.json')
    for name, pin in check['sources'].items():
        assert sha(ROOT/name) == pin, name
    reference = read(HERE/'source_reference.json')
    for original, deployed in (('gpu_environment_check.py','environment_check.py'),
                               ('environment_manifests.py','environment_manifests.py')):
        assert reference['files']['helpers/'+deployed]['sha256'] == sha(ROOT/'kaggle_nb'/original), '新しい検証済みSource Inputが必要'


def prepare(kind):
    if (HERE / "STOP_NEW_POSTS.json").exists():
        raise RuntimeError("安全停止中。投入済み版の全回収のみ実施し、新POSTしない")
    with booking_lock(HERE):
        return _prepare(kind)


def gpu_report(quota, lease, future, *, exclude_key=None):
    baseline = read(HERE / "quota_initial.json")
    ledger = collect(LEDGER_ROOTS, baseline, OWNER)
    return ledger, assess(ledger, baseline, quota, new_lease_seconds=lease,
                         future_seconds=future, exclude_key=exclude_key)


def check_other_active_gpu(active, ledger, credential, snapshot, *, exclude_ref=None):
    known = ledger['bookings']
    for row in active:
        if row['ref'] == exclude_ref:
            continue
        key(row['ref'], 1)  # 保存先にも使うrefを検査する。
        if any(item['ref']==row['ref'] and item['gpu']
               and item.get('state') not in ('settled','cancelled_before_post') for item in known):
            raise ReservationError('ローカルPOST原本がGPUを指定する未終端版: '+row['ref'])
        # 一覧のGPU=false/version0は使わず、現在の保存版metadataを照合する。
        meta = get(API + '/kernels/pull?' + query(row['ref'].split('/')[-1]), credential)['metadata']
        save(snapshot / (row['ref'].split('/')[-1]+'-active-metadata.json'), meta)
        if meta['ref'] != row['ref'] or meta['currentVersionNumber'] <= 0 or meta['enableGpu'] is not False or meta['machineShape'] != 'None':
            raise ReservationError('外部GPUまたは未確定の実行枠: '+row['ref'])


def _prepare(kind):
    if (HERE / "STOP_NEW_POSTS.json").exists():
        raise RuntimeError("安全停止中。投入済み版の全回収のみ実施し、新POSTしない")
    assert kind in ("sources", "smoke"), "今回の実行範囲は初回疎通まで"
    verified_tls()
    verify_current_sources()
    metadata_report()
    raw_budget = read(HERE / "full_pipeline_budget.json")
    assert sum(raw_budget["components"].values()) == raw_budget["total_reserved_bytes"] <= 10*1024**3
    assert shutil.disk_usage(ROOT).free >= 12*1024**3
    attempts = campaign_attempts()
    storage = storage_report(kind)
    assert storage['fits'], 'GPU/source再試行保持枠1GiB超過'
    ordinal = len(list((HERE / "runs").iterdir()))+1 if (HERE / "runs").exists() else 1
    attempt = HERE / "runs" / f"{ordinal:03d}_{kind}"
    snap = attempt / "job01/preflight"
    snap.mkdir(parents=True, exist_ok=False)
    save(snap/"storage-reservation.json", storage)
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
        resource_budget_sha256=sha(HERE / "full_pipeline_budget.json"),
        lease_seconds=14400 if kind == "sources" else SMOKE_LEASE if kind == "smoke" else MAIN_LEASE,
        run_name="o1_" + kind + "_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        archived_input_proofs=cpu_spec["archived_input_proofs"])
    training = read(HERE/'training_reference.json')
    spec['training_reference'] = training
    spec['purpose'] = 'verify_saved_completed_pair_no_retraining'
    if kind == 'smoke': spec['run_name'] = training['run_name']
    spec['training_dataset_input'] = read(HERE/'transfer_reference.json')['dataset_ref']
    inputs = []
    if kind != "sources":
        prior = read(HERE / "source_gate.json")
        inputs = [prior["kernel_ref"], OWNER+"/defence-ai270", OWNER+"/defence-ai401"]
        quota = get(API + "/kernels/quota", credential)
        save(snap / "quota.json", quota)
        future = MAIN_LEASE if kind == 'smoke' else 0
        ledger, report = gpu_report(quota, spec['lease_seconds'], future)
        if kind == "smoke":
            candidate = SMOKE_LEASE
            if report['max_new_lease_seconds'] >= SMOKE_LEASE:
                spec['lease_seconds'] = candidate
                ledger, report = gpu_report(quota, candidate, future)
            else:
                save(snap/'gpu-ledger.json', ledger); save(snap/'gpu-reservation.json', report)
                raise ReservationError('保存batch再検査の900秒と両群3hを全8h内へ予約できない')
        save(snap/'gpu-ledger.json', ledger); save(snap/'gpu-reservation.json', report)
        require(report)
        check_other_active_gpu(active, ledger, credential, snap)
        spec['gpu_used_seconds_before_post'] = report['settled_or_reported_spent_seconds']
        if kind == "main":
            gate = read(HERE / "smoke_gate.json")
            assert gate["status"] == "all_smoke_api_outputs_verified"
            spec["smoke_gate"] = gate
            inputs.append(gate["kernel_ref"])
        for ref in inputs:
            meta = get(API + "/kernels/pull?" + query(ref.split("/")[-1]), credential)["metadata"]
            save(snap / (ref.split("/")[-1]+".json"), meta)
            assert meta["currentVersionNumber"] == 1
            if ref == training['kernel_ref']:
                # 失敗Notebookの「完走済みデータ」だけを、CPU出版時の全SHA照合後に診断Inputとして使う。
                probe = read(HERE/'source_training_probe.json')
                assert probe['status']=='all_saved_output_bytes_verified'
                assert probe['training_inventory_sha256']==training['inventory_sha256']
                save(snap/'failed_training_input_as_diagnostic_only.json', dict(kernel_ref=ref,original_status='error',not_accepted_as_smoke_success=True))
            else:
                input_status(spec, ref, credential, snap)
        datasets = listing("datasets", credential, snap)
        dataset, = [d for d in datasets if d["ref"] == spec["dataset_input"]]
        assert dataset["currentVersionNumber"] == cpu_spec["dataset_input_version"] and dataset["isPrivate"]
    transfer_meta, = [d for d in listing('datasets', credential, snap) if d['ref']==spec['training_dataset_input']]
    assert transfer_meta['currentVersionNumber']==1 and transfer_meta['isPrivate']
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
    with booking_lock(HERE):
        return _push(attempt)


def _push(attempt):
    if (HERE / "STOP_NEW_POSTS.json").exists():
        raise RuntimeError("安全停止中。POSTを拒否")
    dest = attempt / "job01"
    if (dest/'post_once.lock').exists():
        raise FileExistsError('同じ保存版へ二重POSTしない')
    if (dest/'reservation_cancelled.json').exists():
        raise ReservationError('POST前に取消済みの予約。新しい準備票が必要')
    verify_current_sources()
    metadata_report()
    execution, spec = read(dest / "execution.json"), read(attempt / "spec.json")
    storage = storage_report(execution['kind'], exclude=dest/'execution.json')
    save(dest/'pre_post_storage.json', storage)
    assert storage['fits'], 'POST直前の再試行保持枠不足'

    assert sha(attempt / "notebook.ipynb") == execution["notebook_sha256"]
    assert sha(attempt / "spec.json") == execution["spec_sha256"]
    assert spec['lease_seconds'] == execution['lease_seconds']
    assert spec['source_reference_sha256'] == sha(HERE/'source_reference.json')
    assert spec['resource_budget_sha256'] == sha(HERE/'full_pipeline_budget.json')
    gpu = execution["kind"] != "sources"
    if gpu:
        snapshots = dest/'pre_post_checks'
        snapshot = snapshots / f'{len(list(snapshots.iterdir()))+1:03d}' if snapshots.exists() else snapshots/'001'
        snapshot.mkdir(parents=True, exist_ok=False)
        credential = token()
        quota = get(API+'/kernels/quota', credential)
        save(snapshot/'quota.json', quota)
        _, active = live_slots(credential, snapshot)
        if len(active) >= 5: raise ReservationError('実行枠が使用中')
        current_key = key(OWNER+'/'+execution['slug'], execution['version'])
        future = MAIN_LEASE if execution['kind']=='smoke' else 0
        ledger, report = gpu_report(quota, execution['lease_seconds'], future, exclude_key=current_key)
        save(snapshot/'gpu-ledger.json', ledger); save(snapshot/'gpu-reservation.json', report)
        require(report)
        check_other_active_gpu(active, ledger, credential, snapshot)
    transfer_meta, = [d for d in listing('datasets', token(), dest) if d['ref']==spec['training_dataset_input']]
    assert transfer_meta['currentVersionNumber']==1 and transfer_meta['isPrivate']
    request = dict(id=0, slug=OWNER+"/"+execution["slug"], newTitle=execution["slug"],
        text=json.dumps(read(attempt / "notebook.ipynb"), ensure_ascii=False), language="python", kernelType="notebook",
        isPrivate=True, enableGpu=gpu, enableTpu=False, enableInternet=gpu,
        datasetDataSources=[spec["dataset_input"], spec["training_dataset_input"]] if gpu else [spec["training_dataset_input"]], kernelDataSources=execution["kernel_inputs"],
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
    assert set(metadata["datasetDataSources"]) == set([spec["dataset_input"], spec["training_dataset_input"]] if gpu else [spec["training_dataset_input"]])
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
        probe, = list((archive/'files').rglob('training_input_probe.json'))
        proof = read(probe)
        assert proof['status']=='all_saved_output_bytes_verified' and proof['training_inventory_sha256']==spec['training_reference']['inventory_sha256']
        save(HERE/'source_training_probe.json', proof)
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
                validate_fixed_batch_report(check)
            save(HERE / "smoke_gate.json", dict(status="all_smoke_api_outputs_verified",
                native_verification_sha256=sha(native), native_inventory_sha256=sha(native.parent / "evidence_inventory.json"),
                api_inventory_sha256=report["inventory_sha256"], kernel_ref=report["kernel_ref"], version=1))
    report["status"] = "passed_native" if gpu else "sources_verified"
    save(dest / "recovery_report.json", report)
    return report, size
