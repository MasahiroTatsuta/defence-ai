"""検証済み294のソースを固定し、新しいO1専用Input束を作る。ML実行なし。"""
import ast
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
from common import HERE, ROOT, read, save, sha

sys.path.insert(0, str(ROOT))
from kaggle_nb.shared_source import build_bundle
from kaggle_nb.o1_initial_binding import bind_initial_weight

FROZEN = ROOT / "experiments/2026-10-20_reward-r1-main-retry2/job01/recovered/files/reward_r1_main_retry2_20261020T035154Z"
R0_SHA = "c4bf2f5d791814fd50f697bad49e3bee3588fcfd690ae33cfa547533d6de6b14"
OVERLAY = ROOT / "simulator/sample/scripts/R8Contest/HandyRLSample/handyrl/envs/ASRC/ASRCAISim1ScoreProbe.py"
SEEDS = dict(smoke=26810000, main=26812000, smoke_replay=26816001, main_replay=26816002)


def prepare():
    if (HERE / "source_reference.json").exists():
        raise FileExistsError("準備済みInput原本の上書き禁止")
    raw_inventory = FROZEN.parent.parent / "inventory.json"
    prefix = "files/" + FROZEN.name + "/"
    inventory = {k.removeprefix(prefix): v for k, v in read(raw_inventory).items() if k.startswith(prefix)}
    selected = [n for n in inventory if n.startswith(("repo/", "helpers/", "module/"))
                or n in ("binding.json", "distribution.json", "constraints.txt", "training_spec.json",
                         "reference_train.py", "reward_factor.py", "model_recipe.py", "storage_policy.json")]
    selected = [n for n in selected if not n.endswith((".pyc", ".pth")) and "__pycache__" not in n]
    with tempfile.TemporaryDirectory(prefix="o1-learning-") as temp:
        stage = Path(temp)
        for name in selected:
            source = FROZEN / name
            pin = inventory[name]
            if sha(source) != pin["sha256"] or source.stat().st_size != pin["bytes"]:
                raise ValueError("凍結入力の不一致: " + name)
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        binding = read(stage / "binding.json")
        binding["initial_weight_sha256"] = R0_SHA
        save(stage / "binding.json", binding)
        original = (stage / "helpers/pool_hooks.py").read_text()
        anchor = "    install_environment_and_generation()\n    return classes"
        if original.count(anchor) != 1:
            raise ValueError("initialize接続位置が変更されている")
        changed = original.replace(anchor, "    install_environment_and_generation()\n"
            "    from kaggle_nb.terminal_teacher_hooks import install\n    install()\n    return classes")
        # 元replay監査を先に保存し、新しい照合をその前後に追加する。
        changed += "\n_original_replay_note = replay_note\ndef replay_note(replay, episode):\n"
        changed += "    from kaggle_nb.terminal_teacher_hooks import replay_note as checked\n"
        changed += "    return checked(replay, episode, _original_replay_note)\n"
        (stage / "helpers/pool_hooks.py").write_text(changed)
        retention = stage / "helpers/retention.py"
        text = retention.read_text()
        if text.count("CAP=1024**3") != 1:
            raise ValueError("保持上限の接続位置が変更されている")
        retention.write_text(text.replace("CAP=1024**3", "CAP=int(os.environ['POOL_STAGE_CAP_BYTES'])\nassert 0 < CAP <= 1024**3"))
        # 検証済みのfresh初回報酬補正を同じASTから抽出。既存の報酬は変更しない。
        source = ROOT / "kaggle_nb/generator_score_rest_runner.py"
        node, = [n for n in ast.parse(source.read_text()).body if isinstance(n, ast.FunctionDef) and n.name == "fresh_episode_class"]
        compatibility = ast.unparse(node)
        adapter = stage / "helpers/training_adapter.py"
        adapter.write_text(adapter.read_text() + "\n" + compatibility + "\nFrozenEpisode = fresh_episode_class(FrozenEpisode)\n")
        for name in ("src/official_terminal_score.py", "src/terminal_score_probe.py", "src/terminal_teacher.py",
                     "kaggle_nb/terminal_teacher_hooks.py", "kaggle_nb/score_probe_connection.py",
                     "overlays/ASRCAISim1ScoreProbe.py"):
            target = stage / "project" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(OVERLAY if name.startswith("overlays/") else ROOT / name, target)
        shutil.copyfile(OVERLAY, stage / "repo/handyrl/envs/ASRC/ASRCAISim1ScoreProbe.py")
        for name in ("run_native.py", "native_verify.py", "terminal_batch.py", "gpu_verify.py"):
            shutil.copyfile(HERE / name, stage / name)
        for original, deployed in (("gpu_environment_check.py", "environment_check.py"), ("environment_manifests.py", "environment_manifests.py")):
            shutil.copyfile(ROOT / "kaggle_nb" / original, stage / "helpers" / deployed)
        shutil.copyfile(ROOT / "kaggle_nb/o1_initial_binding.py", stage / "helpers/o1_initial_binding.py")
        shutil.copyfile(ROOT / "kaggle_nb/fixed_batch_numeric.py", stage / "helpers/fixed_batch_numeric.py")
        shutil.copyfile(ROOT / "kaggle_nb/fixed_batch_targets.py", stage / "helpers/fixed_batch_targets.py")
        shutil.copyfile(ROOT / "kaggle_nb/fixed_batch_replay.py", stage / "helpers/fixed_batch_replay.py")
        base = read(FROZEN / "main/R0/config.json")
        for mode in ("smoke", "main"):
            configs = []
            for arm in ("Ctrain", "O1"):
                cfg = copy.deepcopy(base)
                cfg["save_dir"] = "{OUT}/" + mode + "/" + arm + "/training"
                # frozen 294のruntime絶対パスを新しい一時repoへ束縛する。
                def paths(value):
                    if isinstance(value, dict): return {k: paths(v) for k, v in value.items()}
                    if isinstance(value, list): return [paths(v) for v in value]
                    if isinstance(value, str): return value.replace("/kaggle/working/" + FROZEN.name, "{RUNTIME}")
                    return value
                cfg = bind_initial_weight(paths(cfg))
                cfg["env_args"].update(env="handyrl.envs.ASRC.ASRCAISim1ScoreProbe", terminal_score_probe=True)
                seed = SEEDS[mode]
                cfg["pool"].update(mode=mode, seed=seed, seconds=1800 if mode == "smoke" else 10800,
                                   max_issued=4 if mode == "smoke" else 2048)
                cfg["match_maker_args"].update(seed=seed, pool=copy.deepcopy(cfg["pool"]))
                cfg["train_args"]["Learner"].update(seed=seed, actor_return_weight=1,
                    r1_capture_smoke=mode == "smoke", r1_replay_seed=SEEDS[mode + "_replay"])
                save(stage / mode / arm / "config.json", cfg)
                normalized = copy.deepcopy(cfg)
                normalized.pop("save_dir")
                configs.append(normalized)
            if configs[0] != configs[1]:
                raise ValueError("終局教師値以外の群間設定差")
        files = {str(p.relative_to(stage)): p for p in stage.rglob("*") if p.is_file()}
        for p in files.values():
            if p.suffix == ".py": ast.parse(p.read_text(), feature_version=(3, 10))
        reference = build_bundle(files, HERE / "bundles/o1_learning_sources.zip")
    save(HERE / "source_reference.json", reference)
    save(HERE / "preparation.json", dict(status="prepared_not_launched", initial_weight_sha256=R0_SHA,
         arms=["Ctrain", "O1"], actor_return_weight=1, gamma=0.997, record_hidden_in=False,
         seeds=SEEDS, source_inventory_sha256=sha(raw_inventory),
         source_reference_sha256=sha(HERE / "source_reference.json"),
         original_env_sha256=inventory["repo/handyrl/envs/ASRC/ASRCAISim1.py"]["sha256"],
         gpu_seconds_cap=28800, fresh_smoke_all_api_recovery_before_main=True,
         native_fixed_batch_verified=False, gpu_smoke_verified=False, main_training_started=False))
    print("O1 learning source bundle prepared", len(reference["files"]), "members; POST 0")


if __name__ == "__main__":
    prepare()
