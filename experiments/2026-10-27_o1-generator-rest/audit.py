"""全回収後の独立検査。ML/Rayをimportせず全moment・相手実体・旧版原票を照合する。"""
import bz2
from collections import Counter
import gzip
import hashlib
from pathlib import Path
import sys
from common import HERE, ROOT, read, save, sha
sys.path.insert(0, str(ROOT))
from kaggle_nb.check_terminal_score_neutrality import check_recovered_pair
from kaggle_nb.shared_source import verify_bundle


def episode_pair(normal, measured, spec):
    roots = [Path(normal), Path(measured)]
    episodes = [read(p / "episode.json") for p in roots]
    for key in ("steps", "outcome", "score", "reward_total", "policy_map", "adapter", "blocks", "record_hidden_in", "optimizer_updates"):
        assert episodes[0][key] == episodes[1][key], "実episode差: "+key
    for block in episodes[0]["blocks"]:
        a, b = [root / "moments" / block["file"] for root in roots]
        assert a.stat().st_size == b.stat().st_size == block["bytes"]
        assert sha(a) == sha(b) == block["sha256"]
        assert bz2.decompress(a.read_bytes()) == bz2.decompress(b.read_bytes())
    trace = [read(p / "trace_manifest.json") for p in roots]
    for key in ("frames", "steps", "trace_sha256", "initial_state_sha256", "config_sha256"):
        assert trace[0][key] == trace[1][key], "実物理/初期設定差: "+key
    b26 = spec["binding"]["opponent"] == "B26"
    counts = []
    for root, ep in zip(roots, episodes):
        stats, adapter = ep["recorder"], ep["adapter"]
        calls = Counter()
        cold, agents = 0, set()
        with gzip.open(root / "common.jsonl.gz", "rt") as stream:
            for line in stream:
                row = __import__("json").loads(line)
                if row["kind"] == "policy":
                    calls[row["policy"]] += 1
                    if row["policy"] == "FrozenL50":
                        cold += row["cold_model"] is True
                        agents.add(row["agent"])
        assert dict(calls) == stats["inference_calls"]
        assert stats["extra_forward_calls"] == stats["extra_sample_calls"] == ep["optimizer_updates"] == 0
        assert ep["record_hidden_in"] is False
        own = read(root / "weight_load.json")
        assert own["strict_equal"] is True and own["sha256"] == spec["weight_sha256"] and own["finite_tensors"] == 315
        assert own["warmup_forwards"] == 0
        if b26:
            assert Counter(ep["policy_map"]) == Counter(Learner=4, FrozenL50=4)
            item = spec["opponent_binding"]["packages"]["B26"]
            package, loaded = read(root / "opponent_package.json"), read(root / "opponent_weight_load.json")
            assert package["members"] == item["members"] and package["certificate_sha256"] == item["certificate_sha256"]
            assert loaded == dict(strict_equal=True, finite_tensors=315, sha256=item["members"]["model.pth"], warmup_forwards=0)
            assert stats["frozen_factories"] == stats["frozen_resets"] == cold == 1
            assert len(agents) == len(adapter["frozen_players"]) == 4
            assert stats["frozen_forward_calls"] == adapter["submitted_policy_calls"] == calls["FrozenL50"] > 0
            assert adapter["outer_model_inferences"] == adapter["outer_distribution_samples"] == 0
            assert adapter["shared_policy_instances"] == 1
            assert len(adapter["trainable_players"]) == 4
            assert adapter["replay_player_ids"] == adapter["trainable_players"]
        else:
            assert Counter(ep["policy_map"]) == Counter(Learner=4, H4=4)
            assert set(calls) == {"Learner", "H4"} and not adapter["frozen_players"]
            assert not stats["frozen_factories"] and not stats["frozen_forward_calls"]
        counts.append(dict(calls))
    assert counts[0] == counts[1]
    return dict(status="exact_episode_moments_and_fixed_policy_verified", moment_blocks=len(episodes[0]["blocks"]),
        steps=episodes[0]["steps"], inference_calls=counts[0], exact_uncompressed_moments=True,
        b26_single_policy_four_hidden_streams_verified=b26, additional_forward_and_sample=0)


def verify_all():
    completion = read(HERE / "completion.json")
    assert completion["status"] == "remaining_three_pairs_all_outputs_verified"
    records, total_files, total_bytes = [], 0, 0
    for entry in completion["all_attempts"]:
        attempt = HERE / "runs" / entry["attempt"]
        root = attempt / "job01/recovered"
        assert sha(root / "inventory.json") == entry["inventory_sha256"]
        inv = read(root / "inventory.json")
        assert {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file() and p != root / "inventory.json"} == set(inv)
        for name,pin in inv.items():
            p = root/name
            assert p.stat().st_size == pin["bytes"] and sha(p) == pin["sha256"]
        e, spec = read(attempt / "job01/execution.json"), read(attempt / "spec.json")
        status, meta, nb = read(root / "status.json"), read(root / "metadata.json"), read(root / "notebook.ipynb")
        assert status["status"] in ("complete", "error", "cancelAcknowledged")
        expected = dict(ref="masahirotatsuta/"+e["slug"], currentVersionNumber=1, isPrivate=True,
            enableGpu=False, enableInternet=False, dockerImage=spec["docker_image"], machineShape="None",
            datasetDataSources=[spec["dataset_input"]])
        assert all(meta[k] == value for k,value in expected.items())
        assert set(meta["kernelDataSources"]) == set(e["kernel_inputs"])
        assert len(nb["cells"]) == 4
        assert [hashlib.sha256("".join(c["source"]).encode()).hexdigest() for c in nb["cells"]] == e["cell_sha256"]
        size = sum(p["bytes"] for p in inv.values())+(root/"inventory.json").stat().st_size
        total_files += len(inv);total_bytes += size
        records.append(dict(attempt=entry["attempt"],status=status["status"],files=len(inv),bytes=size))
    conditions = {}
    for identity,gate in completion["accepted_conditions"].items():
        attempt = HERE / "runs" / gate["attempt"]
        root = attempt / "job01/recovered"
        spec,e = read(attempt/"spec.json"),read(attempt/"job01/execution.json")
        normal, = list((root/"files").rglob("normal/manifest.json"))
        measured, = list((root/"files").rglob("measured/manifest.json"))
        meta = read(root/"metadata.json")
        keys=("ref","currentVersionNumber","isPrivate","enableGpu","enableInternet","dockerImage","machineShape","kernelDataSources","datasetDataSources")
        check=check_recovered_pair(root,inventory_sha256=sha(root/"inventory.json"),expected_metadata={k:meta[k] for k in keys},
            expected_cell_sha256=e["cell_sha256"],normal_manifest_name=str(normal.relative_to(root)),
            measured_manifest_name=str(measured.relative_to(root)),binding=spec["binding"],source_bundle=Path(e["source_archive_path"]))
        deep=episode_pair(normal.parent,measured.parent,spec)
        probe=read(measured.parent/"terminal_score_probe.json")
        resources=[read(p/"manifest.json")["resources"] for p in (normal.parent,measured.parent)]
        conditions[identity]=dict(check=check,actual_generator=deep,official=probe["official"],
            max_action_seconds=max(r["max_action_seconds"] for r in resources),
            max_factory_plus_first_seconds=max(r["factory_plus_first_seconds"] for r in resources),
            max_peak_rss_bytes=max(r["peak_rss_bytes"] for r in resources))
    assert set(conditions)=={"H4_Blue","B26_Red","B26_Blue"}
    from build import initial_gate
    assert initial_gate()==completion["inherited_first_pair"]
    result=dict(status="passed_three_native_pairs_and_all_originals",conditions=conditions,
        all_attempts=records,all_api_original_files=total_files,all_api_original_bytes=total_bytes,
        inherited_first_pair=completion["inherited_first_pair"],new_native_matches=6,cumulative_native_matches=8,
        performance_samples_added=0,new_training_runs=0,cpp_internal_rng_captured=False,local_ml_ray_asrc_runs=0)
    save(HERE/"independent_verification.json",result)
    print(dict(status=result["status"],files=total_files,bytes=total_bytes,new_matches=6))


if __name__ == "__main__":
    verify_all()
