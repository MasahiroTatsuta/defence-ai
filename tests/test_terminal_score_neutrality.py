import copy
import gzip
import hashlib
import json
from pathlib import Path
import random
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from terminal_probe_fixture import FROZEN, Fighter, Generator, StubEnvironment, sha
from src.terminal_score_probe import execute_with_probe, probed_environment_class
from kaggle_nb.shared_source import build_bundle, install_bundle, proof
from kaggle_nb.check_terminal_score_neutrality import SCHEMA, check_pair, check_recovered_pair, write_case_manifest, _json_native


class NeutralityTests(unittest.TestCase):
    def fixture(self, root):
        ref = build_bundle({"project/src/terminal_score_probe.py": ROOT / "src/terminal_score_probe.py"}, root / "input.zip")
        binding = dict(seed=17, color="Red", opponent="H4", source_bundle_sha256=ref["archive"]["sha256"],
                       agent_zip_sha256="62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13",
                       protocol_sha256=hashlib.sha256((ROOT / "kaggle_nb/check_terminal_score_neutrality.py").read_bytes()).hexdigest(),
                       environment_source_sha256=hashlib.sha256(FROZEN.read_bytes()).hexdigest())
        measured = probed_environment_class(StubEnvironment, fighter_type=Fighter, weapon_from_json=lambda x: x)
        manifests, pins = {}, {}
        for mode in ("normal", "measured"):
            case = root / mode
            case.mkdir()
            install_bundle(root / "input.zip", ref, root / (mode + "_code"), case / "source_reference.json")
            random.seed(17)
            generator = Generator(StubEnvironment({}) if mode == "normal" else measured(dict(terminal_score_probe=True)))
            episode = generator.execute() if mode == "normal" else execute_with_probe(
                generator, probe_path=case / "terminal_score_probe.json")
            common = generator.common
            for name, rows in (("common.jsonl.gz", common), ("trace.jsonl.gz", generator.env.physics),
                               ("truth_events.jsonl.gz", generator.env.env.manager.events)):
                self.write_stream(case / name, rows)
            m = dict(schema=SCHEMA, mode=mode, completed=True, error=None, binding=binding, kaggle_native=False,
                     resources=dict(python_version=[3, 10, 13], python_executable="stub-python310", internet_enabled=False,
                         model_warmup=False, cpu_affinity=[0, 1, 2, 3], cpu_identity={"model": "stub"}, worker_session="stub",
                         max_action_seconds=.1, factory_plus_first_seconds=.2, peak_rss_bytes=1024**2),
                     legacy_outcome=episode["outcome"], legacy_manager_score=episode["score"], reward_total=episode["reward_total"],
                     raw_winner="Red", end_reason="ELIMINATION", initial_rng=common[0]["rng"], final_rng=sha(random.getstate()))
            manifests[mode] = case / "manifest.json"
            write_case_manifest(manifests[mode], environment=generator.env, episode=episode,
                                binding=binding, resources=m["resources"], initial_rng=m["initial_rng"],
                                final_rng=m["final_rng"], allow_stub=True)
            pins[mode] = proof(manifests[mode].read_bytes())["sha256"]
        return dict(normal_manifest=manifests["normal"], measured_manifest=manifests["measured"],
                    binding=binding, manifest_sha256=pins, source_bundle=root / "input.zip", native_required=False)

    @staticmethod
    def write_stream(path, rows):
        data = b"".join((json.dumps(r, sort_keys=True, allow_nan=False) + "\n").encode() for r in rows)
        path.write_bytes(gzip.compress(data, mtime=0))

    @staticmethod
    def refresh(path, manifest):
        manifest["files"] = {p.name: proof(p.read_bytes()) for p in path.parent.iterdir()
                             if p.is_file() and p.name != "manifest.json"}
        path.write_text(json.dumps(manifest, sort_keys=True, allow_nan=False) + "\n")

    def test_stub_contract_with_independent_trace_recalculation(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.fixture(Path(directory))
            result = check_pair(**args)
            self.assertEqual(result["status"], "passed_stub_only")
            self.assertTrue(result["zero_tolerance_streams"])
            self.assertTrue(result["official_score_recomputed_from_independent_trace"])
            incomplete = copy.deepcopy(args)
            del incomplete["binding"]["agent_zip_sha256"]
            with self.assertRaisesRegex(ValueError, "binding"):
                check_pair(**incomplete)
            args["native_required"] = True
            with self.assertRaisesRegex(ValueError, "stub"):
                check_pair(**args)

    def test_hidden_or_reward_change_or_resource_violation_is_rejected(self):
        for mutation in ("hidden", "reward", "resource", "missing"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                args = self.fixture(Path(directory))
                path = args["measured_manifest"]
                m = json.loads(path.read_text())
                if mutation == "hidden":
                    stream = path.parent / "common.jsonl.gz"
                    with gzip.open(stream, "rt") as f:
                        rows = [json.loads(line) for line in f]
                    next(row for row in rows if row["kind"] == "policy")["hidden_after"] = "a" * 64
                    self.write_stream(stream, rows)
                elif mutation == "reward":
                    m["reward_total"]["0"] += .1
                elif mutation == "resource":
                    m["resources"]["max_action_seconds"] = 3.0
                else:
                    (path.parent / "trace.jsonl.gz").unlink()  # fixtureだけの欠損注入。原票には行わない。
                self.refresh(path, m)
                args["manifest_sha256"]["measured"] = proof(path.read_bytes())["sha256"]
                with self.assertRaises((ValueError, KeyError)):
                    check_pair(**args)

    def test_identically_missing_hits_in_both_streams_still_fail_independent_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.fixture(Path(directory))
            for mode in ("normal", "measured"):
                path = args[mode + "_manifest"]
                m = json.loads(path.read_text())
                stream = path.parent / "truth_events.jsonl.gz"
                with gzip.open(stream, "rt") as f:
                    rows = [r for line in f if (r := json.loads(line))["kind"] != "Hit"]
                self.write_stream(stream, rows)
                self.refresh(path, m)
                args["manifest_sha256"][mode] = proof(path.read_bytes())["sha256"]
            with self.assertRaisesRegex(ValueError, "Hit"):
                check_pair(**args)

    def test_changed_evidence_without_recovery_pin_update_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.fixture(Path(directory))
            path = args["measured_manifest"].parent / "terminal_score_probe.json"
            path.write_bytes(path.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "evidence"):
                check_pair(**args)

    def test_identical_nan_forward_evidence_is_never_a_successful_pair(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.fixture(Path(directory))
            for mode in ("normal", "measured"):
                path = args[mode + "_manifest"]
                m = json.loads(path.read_text())
                stream = path.parent / "common.jsonl.gz"
                with gzip.open(stream, "rt") as f:
                    rows = [json.loads(line) for line in f]
                next(row for row in rows if row["kind"] == "policy")["forward"]["counts"]["nan"] = 1
                self.write_stream(stream, rows)
                self.refresh(path, m)
                args["manifest_sha256"][mode] = proof(path.read_bytes())["sha256"]
            with self.assertRaisesRegex(ValueError, "NaN"):
                check_pair(**args)

    def test_native_manifest_writer_rejects_unfinished_episode(self):
        with tempfile.TemporaryDirectory() as directory:
            env = StubEnvironment({})
            env.reset()
            with self.assertRaises(ValueError):
                write_case_manifest(Path(directory) / "manifest.json", environment=env, episode=None,
                                    binding={}, resources={}, initial_rng="a" * 64, final_rng="b" * 64,
                                    allow_stub=True)

    def test_generator_zero_reward_scalar_is_serialized_without_ml_import_or_mutation(self):
        # 実Generatorはnp.sumを使い、全0時にnp.int64を返し得る。scalar境界だけをスタブする。
        scalar_type = type("int64", (), dict(__module__="numpy", ndim=0, item=lambda self: 0))
        scalar = scalar_type()
        episode = dict(reward_total={0: scalar})
        normalized = _json_native(episode)
        self.assertEqual(json.loads(json.dumps(normalized)), {"reward_total": {"0": 0}})
        self.assertIs(episode["reward_total"][0], scalar)

    def recovered_fixture(self, root):
        args = self.fixture(root)
        recovered = root / "recovered"
        recovered.mkdir()
        for mode in ("normal", "measured"):
            shutil.copytree(root / mode, recovered / mode)
        metadata = dict(ref="stub/notebook", currentVersionNumber=1, isPrivate=True, enableGpu=False,
                        enableInternet=False, dockerImage="stub-image", machineShape="stub-cpu4",
                        kernelDataSources=[], datasetDataSources=[])
        cells = [dict(cell_type="code", source=f"# fixture cell {i}\n") for i in range(4)]
        files = {"notebook.ipynb": dict(cells=cells), "metadata.json": metadata,
                 "status.json": dict(status="complete", hasFailureMessage=False, failureMessage=""),
                 "kernel-log.json": {}, "output-list.json": {}}
        for name, data in files.items():
            (recovered / name).write_text(json.dumps(data) + "\n")
        self.inventory(recovered)
        return dict(recovered=recovered, inventory_sha256=proof((recovered / "inventory.json").read_bytes())["sha256"],
                    expected_metadata=metadata, expected_cell_sha256=[hashlib.sha256(c["source"].encode()).hexdigest() for c in cells],
                    normal_manifest_name="normal/manifest.json", measured_manifest_name="measured/manifest.json",
                    binding=args["binding"], source_bundle=args["source_bundle"], native_required=False)

    @staticmethod
    def inventory(root):
        data = {str(p.relative_to(root)): proof(p.read_bytes()) for p in root.rglob("*")
                if p.is_file() and p.name != "inventory.json"}
        (root / "inventory.json").write_text(json.dumps(data) + "\n")

    def test_complete_api_archive_contract_and_saved_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.recovered_fixture(Path(directory))
            result = check_recovered_pair(**args)
            self.assertEqual(result["status"], "passed_stub_only")
            self.assertTrue(result["saved_metadata_and_four_cells_match"])
            args["expected_cell_sha256"][0] = "0" * 64
            with self.assertRaisesRegex(ValueError, "セル"):
                check_recovered_pair(**args)

    def test_running_saved_version_is_rejected_even_with_consistent_new_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.recovered_fixture(Path(directory))
            path = args["recovered"] / "status.json"
            path.write_text(json.dumps(dict(status="running", hasFailureMessage=False, failureMessage="")))
            self.inventory(args["recovered"])
            args["inventory_sha256"] = proof((args["recovered"] / "inventory.json").read_bytes())["sha256"]
            with self.assertRaisesRegex(ValueError, "終端"):
                check_recovered_pair(**args)


if __name__ == "__main__":
    unittest.main()
