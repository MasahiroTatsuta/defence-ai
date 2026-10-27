"""回収後だけの独立再検査。保存版全原票と実Generatorの全圧縮momentを照合する。"""
import bz2
import hashlib
from pathlib import Path
import sys
from common import HERE, ROOT, OWNER, read, save, sha
sys.path.insert(0, str(ROOT))
from kaggle_nb.check_terminal_score_neutrality import check_recovered_pair
from kaggle_nb.shared_source import verify_bundle


def audit():
    completion = read(HERE / "completion.json")
    assert completion["status"] == "first_native_pair_all_outputs_verified"
    all_files = all_bytes = 0
    statuses = []
    for entry in completion["all_attempts"]:
        attempt = HERE / "runs" / entry["attempt"]
        archive = attempt / "job01/recovered"
        assert sha(archive / "inventory.json") == entry["inventory_sha256"]
        inventory = read(archive / "inventory.json")
        actual = {str(p.relative_to(archive)) for p in archive.rglob("*") if p.is_file() and p != archive / "inventory.json"}
        assert actual == set(inventory)
        for name, pin in inventory.items():
            p = archive / name
            assert p.stat().st_size == pin["bytes"] and sha(p) == pin["sha256"], name
        e, spec = read(attempt / "job01/execution.json"), read(attempt / "spec.json")
        metadata, status, notebook = [read(archive / name) for name in ("metadata.json", "status.json", "notebook.ipynb")]
        expected = dict(ref=OWNER + "/" + e["slug"], currentVersionNumber=1, isPrivate=True,
            enableGpu=False, enableInternet=False, dockerImage=spec["docker_image"], machineShape="None",
            kernelDataSources=e["kernel_inputs"], datasetDataSources=[spec["dataset_input"]])
        for key, value in expected.items():
            if key == "kernelDataSources":
                assert set(metadata[key]) == set(value)
            else:
                assert metadata[key] == value, key
        assert len(notebook["cells"]) == 4
        assert [hashlib.sha256("".join(c["source"]).encode()).hexdigest() for c in notebook["cells"]] == e["cell_sha256"]
        assert status["status"] in ("complete", "error", "cancelAcknowledged")
        if e["kind"] == "sources" and status["status"] == "complete":
            bundle, = list((archive / "files").rglob("shared_generator_sources.zip"))
            verify_bundle(bundle, read(attempt / "source_input_reference.json"))
        all_files += len(inventory)
        size = sum(x["bytes"] for x in inventory.values()) + (archive / "inventory.json").stat().st_size
        all_bytes += size
        statuses.append(dict(attempt=entry["attempt"], status=status["status"], files=len(inventory), bytes=size))
    selected = HERE / "runs" / completion["selected_attempt"]
    e, spec = read(selected / "job01/execution.json"), read(selected / "spec.json")
    archive = selected / "job01/recovered"
    normal, = list((archive / "files").rglob("normal/manifest.json"))
    measured, = list((archive / "files").rglob("measured/manifest.json"))
    meta = read(archive / "metadata.json")
    expected = dict(ref=OWNER + "/" + e["slug"], currentVersionNumber=1, isPrivate=True,
        enableGpu=False, enableInternet=False, dockerImage=spec["docker_image"], machineShape="None",
        kernelDataSources=meta["kernelDataSources"], datasetDataSources=[spec["dataset_input"]])
    pair = check_recovered_pair(archive, inventory_sha256=sha(archive / "inventory.json"),
        expected_metadata=expected, expected_cell_sha256=e["cell_sha256"],
        normal_manifest_name=str(normal.relative_to(archive)), measured_manifest_name=str(measured.relative_to(archive)),
        binding=spec["binding"], source_bundle=Path(e["source_archive_path"]))
    assert pair["status"] == "passed_native"
    roots = [normal.parent, measured.parent]
    episodes = [read(p / "episode.json") for p in roots]
    for key in ("steps", "outcome", "score", "reward_total", "policy_map", "adapter", "blocks", "record_hidden_in", "optimizer_updates"):
        assert episodes[0][key] == episodes[1][key], "実Generator episode差: " + key
    blocks = episodes[0]["blocks"]
    for block in blocks:
        paths = [root / "moments" / block["file"] for root in roots]
        assert all(sha(p) == block["sha256"] and p.stat().st_size == block["bytes"] for p in paths)
        assert bz2.decompress(paths[0].read_bytes()) == bz2.decompress(paths[1].read_bytes())
    traces = [read(p / "trace_manifest.json") for p in roots]
    for key in ("frames", "steps", "trace_sha256", "initial_state_sha256", "config_sha256"):
        assert traces[0][key] == traces[1][key], "実物理/設定差: " + key
    manifests = [read(p / "manifest.json") for p in roots]
    probe = read(roots[1] / "terminal_score_probe.json")
    result = dict(status="passed_native_and_all_originals_reaudited", all_attempts=statuses,
        all_api_original_files=all_files, all_api_original_bytes=all_bytes, selected_pair=pair,
        exact_episode_and_all_moment_blocks_equal=True, matched_moment_blocks=len(blocks),
        matched_steps=episodes[0]["steps"], initial_config_and_physics_equal=True,
        inference_calls=episodes[0]["recorder"]["inference_calls"],
        official_scores=probe["official"]["scores"], official_utilities=probe["official"]["utilities"],
        hit_counts=probe["hit_counts"], launched_missiles=probe["launched_missiles"],
        raw_winner=probe["raw_winner"], end_reason=probe["official"]["end_reason"],
        record_hidden_in=episodes[0]["record_hidden_in"],
        max_action_seconds=max(x["resources"]["max_action_seconds"] for x in manifests),
        max_factory_plus_first_seconds=max(x["resources"]["factory_plus_first_seconds"] for x in manifests),
        max_peak_rss_bytes=max(x["resources"]["peak_rss_bytes"] for x in manifests),
        native_matches_accepted=2, performance_samples_added=0, new_training_runs=0,
        local_ml_ray_asrc_runs=0, cpp_internal_rng_captured=False)
    save(HERE / "independent_verification.json", result)
    print({k: result[k] for k in ("status", "all_api_original_files", "matched_steps", "matched_moment_blocks")})


if __name__ == "__main__":
    audit()
