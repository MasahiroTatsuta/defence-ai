"""既存Notebookを読取専用で照合し、共通Input参照版と保守proxyを作る。POSTしない。"""
import ast
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from kaggle_nb import shared_source
from kaggle_nb.source_reference_notebook import common_sources, convert_notebook, make_bundle_from_notebook, payload_from_notebook


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n")


def main():
    pins, reviewed = {}, []

    def raw(relative, expected_sha=None):
        data = (ROOT / relative).read_bytes()
        pin = shared_source.proof(data)
        if expected_sha and pin["sha256"] != expected_sha:
            raise ValueError("既存原本SHA不一致: " + str(relative))
        pins[str(relative)] = pin
        return data

    def read(relative, expected_sha=None):
        return json.loads(raw(relative, expected_sha))

    inputs = read(HERE.relative_to(ROOT) / "inputs.json")
    campaign = Path(inputs["campaign"])
    completion = read(campaign / "completion.json", inputs["completion_sha256"])
    extra_names = {
        "project/src/official_terminal_score.py": "src/official_terminal_score.py",
        "project/src/terminal_score_probe.py": "src/terminal_score_probe.py",
        "project/kaggle_nb/shared_source.py": "kaggle_nb/shared_source.py",
        "project/kaggle_nb/score_probe_connection.py": "kaggle_nb/score_probe_connection.py",
        "project/kaggle_nb/check_terminal_score_neutrality.py": "kaggle_nb/check_terminal_score_neutrality.py",
        "project/overlays/ASRCAISim1ScoreProbe.py": "simulator/sample/scripts/R8Contest/HandyRLSample/handyrl/envs/ASRC/ASRCAISim1ScoreProbe.py",
    }
    extras = {name: raw(relative) for name, relative in extra_names.items()}
    bundle = None
    reference = None
    source_bytes = None
    for item in completion["canonical"]:
        recovered = campaign / item["attempt"] / "job01/recovered"
        receipt = read(campaign / item["attempt"] / "job01/recovery_report.json", item["report_sha256"])
        inventory = read(recovered / "inventory.json", receipt["archive_inventory_sha256"])
        nb = read(recovered / "notebook.ipynb", inventory["notebook.ipynb"]["sha256"])
        payload, _ = payload_from_notebook(nb)
        common = common_sources(payload)
        if reference is None:
            content_key = hashlib.sha256(shared_source.encoded({n: shared_source.proof(v) for n, v in {**common, **extras}.items()})).hexdigest()
            bundle = HERE / "bundles" / ("shared_sources_" + content_key[:16] + ".zip")
            bundle_reference = bundle.with_suffix(".reference.json")
            if bundle.exists():
                reference = json.loads(bundle_reference.read_text())
                shared_source.verify_bundle(bundle, reference)
            else:
                reference = make_bundle_from_notebook(nb, bundle, extra_sources=extras)
                save(bundle_reference, reference)
            save(HERE / "source_bundle_reference.json", reference)
            source_bytes = sum(map(len, common.values()))
        converted = convert_notebook(nb, reference,
            input_bundle="/kaggle/input/UNASSIGNED_SOURCE_INPUT/shared_sources.zip",
            scratch_directory="/tmp/shared_score_probe_sources", extra_sources=extras)
        dest = HERE / "notebook_previews" / content_key[:16] / (item["job_id"] + ".preview.ipynb")
        dest.parent.mkdir(parents=True, exist_ok=True)
        # 保存版の実行結果を容量削減扱いしない。双方を次回入力Notebookとして比較する。
        for cell in nb["cells"]:
            cell["outputs"], cell["execution_count"] = [], None
        normalized_old = (json.dumps(nb, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
        save(dest, converted)
        reviewed.append(dict(job_id=item["job_id"], original_source=str(recovered / "notebook.ipynb"),
                             normalized_old_notebook_bytes=len(normalized_old), reference_notebook_bytes=dest.stat().st_size,
                             common_source_output_bytes=sum(map(len, common.values())),
                             unchanged_job=payload["JOB"]["id"], preview_only=True))
    # 参照票は各Outputで必要。長いパス分も4KiBの余白を取る。
    ref_receipt = dict(schema=shared_source.SCHEMA, status="all_members_verified", reference=reference,
                       installed_directory="/tmp/shared_score_probe_sources", source_output_copies=0)
    reference_bound = len(shared_source.encoded(ref_receipt)) + 4096
    deltas = [r["common_source_output_bytes"] + r["normalized_old_notebook_bytes"]
              - r["reference_notebook_bytes"] - reference_bound for r in reviewed]
    proxy = read("experiments/2026-10-27_improvement-research/evidence.json")["budget_proxy"]
    jobs = 43  # 旧2者520性能＋資源診断ひな型14探索/29追試。新しい学習計画ではない。
    projected = proxy["total_proxy_bytes"] - min(deltas) * jobs + bundle.stat().st_size
    cxx = "simulator/src/SimulationManager.cpp"
    with ZipFile(ROOT / "zip_data/simulator_dist_v1.1.0.zip") as archive:
        source = archive.read(cxx)
    start = source.decode().index("SimulationManager::reset(")
    if "eventHandlers.clear();" not in source.decode()[start:start + 4500]:
        raise ValueError("配布Manager.resetのhandler clearを確認できない")
    bound_env = "experiments/2026-10-20_reward-r1-main-retry2/job01/recovered/files/reward_r1_main_retry2_20261020T035154Z/repo/handyrl/envs/ASRC/ASRCAISim1.py"
    raw(bound_env)
    for relative in inputs["unchanged_files"]:
        raw(relative, inputs["unchanged_files"][relative]["sha256"])
    implementation = ["kaggle_nb/source_reference_notebook.py", "tests/terminal_probe_fixture.py",
                      "tests/test_shared_source.py", "tests/test_terminal_score_probe.py",
                      "tests/test_terminal_score_neutrality.py", "tests/test_score_probe_connection.py",
                      str(Path(__file__).relative_to(ROOT)), str((HERE / "check.py").relative_to(ROOT))]
    for relative in implementation:
        ast.parse(raw(relative), feature_version=(3, 10))
    report = dict(
        status="storage_prototype_verified_native_unreleased", historical_notebooks_reviewed=len(reviewed),
        shared_source_files=len(reference["files"]), original_common_source_bytes=source_bytes,
        source_bundle_bytes=bundle.stat().st_size, source_bundle_sha256=reference["archive"]["sha256"],
        source_bundle_relative_path=str(bundle.relative_to(ROOT)),
        per_output_reference_reserved_bytes=reference_bound,
        per_job_source_and_notebook_saving_min_bytes=min(deltas), jobs=reviewed,
        old_two_arm_43_job_proxy=dict(status="illustrative_only_not_a_resource_reservation",
            previous_total_bytes=proxy["total_proxy_bytes"], reference_method_proxy_bytes=projected,
            reference_method_proxy_gib=projected / 1024**3, cap_bytes=proxy["cap_bytes"],
            excess_bytes=max(0, projected - proxy["cap_bytes"]), fits=projected <= proxy["cap_bytes"],
            new_gpu_training_three_arm_evaluation_new_diagnostics_and_recent_records_included=False),
        original_fixed_and_case_bounds_reduced=False, originals_deleted_or_replaced=False,
        distribution_reset_reference=dict(member=cxx, sha256=hashlib.sha256(source).hexdigest(),
                                           handler_clear_statically_confirmed=True, native_checked=False),
        new_post_training_or_simulation=0, source_input_uploaded=False, seeds_reserved=False,
        native_neutrality_executed=False, launch_ready=False,
    )
    save(HERE / "storage_review.json", report)
    save(HERE / "source_manifest.json", pins)
    print(json.dumps({k: report[k] for k in ("status", "historical_notebooks_reviewed", "shared_source_files", "source_bundle_bytes",
                                          "per_job_source_and_notebook_saving_min_bytes", "old_two_arm_43_job_proxy")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
