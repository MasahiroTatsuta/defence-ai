"""共有Input・群間唯一差・旧学習ソース不変・4セルをstdlibで検査する。"""
import ast
import copy
from pathlib import Path
import subprocess
import sys
import tempfile
from common import HERE, ROOT, read, save, sha
sys.path.insert(0, str(ROOT))
from kaggle_nb.shared_source import verify_bundle, install_bundle
from kaggle_nb.o1_initial_binding import validate_initial_binding
from build import notebook
from prepare import FROZEN, R0_SHA, SEEDS


def check():
    reference = read(HERE / "source_reference.json")
    archive = HERE / "bundles/o1_learning_sources.zip"
    verify_bundle(archive, reference)
    with tempfile.TemporaryDirectory(prefix="o1-check-") as tmp:
        path = Path(tmp)
        install_bundle(archive, reference, path / "sources", path / "receipt.json")
        source = path / "sources"
        for name in ("repo/handyrl/train.py", "repo/handyrl/ReplayBuffer.py", "repo/handyrl/generation.py", "repo/handyrl/envs/ASRC/ASRCAISim1.py"):
            assert sha(source / name) == sha(FROZEN / name), name
        assert read(source / "binding.json")["initial_weight_sha256"] == R0_SHA
        for name in ("src/terminal_teacher.py", "kaggle_nb/terminal_teacher_hooks.py"):
            assert sha(source / "project" / name) == sha(ROOT / name)
        for name in ("gpu_verify.py", "terminal_batch.py", "run_native.py", "native_verify.py"):
            assert sha(source / name) == sha(HERE / name)
        # 元Trainerと同じNumPy→torch境界を両方の固定batchへ適用する。
        tree = ast.parse((source / "terminal_batch.py").read_text())
        converted = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                     and isinstance(n.func, ast.Name) and n.func.id == "map_r"
                     and n.args and isinstance(n.args[0], ast.Call)
                     and isinstance(n.args[0].func, ast.Name) and n.args[0].func.id == "make_batch"]
        assert len(converted) == 2
        expected = ast.parse("lambda v: to_torch(v) if isinstance(v, np.ndarray) else v", mode="eval").body
        assert all(ast.dump(n.args[1]) == ast.dump(expected) for n in converted)
        for original, deployed in (("gpu_environment_check.py", "environment_check.py"), ("environment_manifests.py", "environment_manifests.py")):
            assert sha(source / "helpers" / deployed) == sha(ROOT / "kaggle_nb" / original), "new verified Source Input required"
        assert sha(source / "helpers/o1_initial_binding.py") == sha(ROOT / "kaggle_nb/o1_initial_binding.py")
        assert sha(source / "helpers/fixed_batch_numeric.py") == sha(ROOT / "kaggle_nb/fixed_batch_numeric.py")
        assert sha(source / "helpers/fixed_batch_targets.py") == sha(ROOT / "kaggle_nb/fixed_batch_targets.py")
        assert sha(source / "helpers/fixed_batch_replay.py") == sha(ROOT / "kaggle_nb/fixed_batch_replay.py")
        assert sha(source / "helpers/saved_pair_input.py") == sha(HERE / "saved_pair_input.py")
        assert sha(source / "recheck_native.py") == sha(HERE / "recheck_native.py")
        for mode in ("smoke", "main"):
            left, right = [read(source / mode / arm / "config.json") for arm in ("Ctrain", "O1")]
            for cfg in (left, right): validate_initial_binding(cfg, "{RUNTIME}/initial/model.pth")
            assert left["save_dir"] != right["save_dir"]
            left.pop("save_dir");right.pop("save_dir")
            assert left == right
            args = left["train_args"]["Learner"]
            assert args["actor_return_weight"] == 1 and args["gamma"] == 0.997 and args["record_hidden_in"] is False
            assert left["pool"]["seed"] == SEEDS[mode] and left["pool"]["seconds"] == (1800 if mode == "smoke" else 10800)
            assert left["pool"]["max_issued"] == (4 if mode == "smoke" else 2048)
            assert left["env_args"]["terminal_score_probe"] is True
        for kind in ("sources", "smoke", "main"):
            dest = path / kind
            notebook(kind, dest, dict(mode=kind, run_name="check_only", lease_seconds=3600))
            cells = read(dest / "notebook.ipynb")["cells"]
            assert len(cells) == 4
            for cell in cells: ast.parse(cell["source"], feature_version=(3, 10))
        for name in reference["files"]:
            if name.endswith(".py"): ast.parse((source / name).read_text(), feature_version=(3, 10))
    subprocess.run([sys.executable, str(ROOT / "tests/test_terminal_teacher.py")], check=True)
    sources = [HERE / "full_pipeline_budget.json", HERE / "training_reference.json", HERE / "transfer_reference.json", ROOT / "kaggle_nb/gpu_reservation.py", ROOT / "kaggle_nb/gpu_environment_check.py", ROOT / "kaggle_nb/environment_manifests.py", ROOT / "src/terminal_teacher.py", ROOT / "kaggle_nb/terminal_teacher_hooks.py", ROOT / "tests/test_terminal_teacher.py", ROOT / "kaggle_nb/o1_initial_binding.py", ROOT / "tests/test_o1_initial_binding.py", ROOT / "kaggle_nb/fixed_batch_numeric.py", ROOT / "tests/test_fixed_batch_numeric.py", ROOT / "kaggle_nb/fixed_batch_targets.py", ROOT / "tests/test_fixed_batch_targets.py", ROOT / "kaggle_nb/fixed_batch_replay.py", ROOT / "tests/test_fixed_batch_replay.py", ROOT / "kaggle_nb/o1_gpu_recheck_budget.py", ROOT / "tests/test_o1_gpu_recheck.py", ROOT / "kaggle_nb/o1_retry_storage_transfer.py", ROOT / "tests/test_o1_dataset_recheck.py"] + sorted(HERE.glob("*.py"))
    save(HERE / "checks.json", dict(status="passed", native=False, gpu_started=False,
        source_reference_sha256=sha(HERE / "source_reference.json"),
        sources={str(p.relative_to(ROOT)):sha(p) for p in sources},
        checked_source_members=len(reference["files"]), parsed_notebook_cells=12,
        local_ray_or_native_inference_started=False))
    print("O1 source/config/12 cells and 5 teacher tests passed; native GPU pending")


if __name__ == "__main__": check()
