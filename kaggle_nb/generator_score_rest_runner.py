"""残りH4青/B26赤青。固定提出Policyを使う実学習Generatorの通常/計測。"""
import argparse
import bz2
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time


def fresh_episode_class(base_class):
    """未定義の初回報酬だけ0とする。Environment本体や保存済み報酬は書き換えない。"""
    class FreshEpisode(base_class):
        def action(self, player):
            if hasattr(self.env, "rewards"):
                return super().action(player)
            if not self.handles(player) or not self.session:
                raise ValueError("not a frozen player")
            name, _ = self.env.player_list[player]
            answer = self.session.step(self.env.observation(player), 0.0,
                bool(self.env.dones[player]), None, name, self.env.observation_space(player), self.env.action_space(player))
            self.calls += 1
            return answer

    return FreshEpisode


def main(options):
    if sys.platform != "linux" or sys.version_info[:2] != (3, 10) or not Path("/kaggle/input").is_dir():
        raise RuntimeError("実Generatorの実行はKaggle Linux Python3.10のみ")
    from evidence import Budget, Stream, read, save, sha, typed, rng
    from kaggle_nb.shared_source import verify_bundle
    from kaggle_nb.score_probe_connection import prepare_overlay
    from kaggle_nb.generator_score_rest_recorder import RestGenerationRecorder
    from kaggle_nb.check_terminal_score_neutrality import write_case_manifest
    from src.terminal_score_probe import execute_with_probe
    source, out, repo = options.source.resolve(), options.out.resolve(), options.repo.resolve()
    spec = read(options.spec)
    reference = read(options.reference)
    verify_bundle(options.bundle, reference)
    if sha(options.agent_zip) != spec["binding"]["agent_zip_sha256"]:
        raise ValueError("固定R0 ZIP不一致")
    for relative, pin in reference["files"].items():
        p = source / relative
        if p.stat().st_size != pin["bytes"] or sha(p) != pin["sha256"]:
            raise ValueError("共通Inputの展開後不一致: " + relative)
    out.mkdir()
    save(out / "source_reference.json", dict(schema="shared-source-input-v1", status="all_members_verified",
         reference=reference, source_output_copies=0, installed_directory=str(source),
         input_path=str(Path(options.bundle).resolve())))
    # 各caseは別process・別/tmp repo。通常群のPython classへ計測用overrideを混ぜない。
    shutil.copytree(source / "frozen/repo", repo)
    os.chdir(repo)
    sys.path.insert(0, str(repo))
    config = read(source / "frozen/config.json")
    binding = read(source / "frozen/binding.json")
    # 全13 memberはInput作成前にローカル原ZIPと照合済み。ここでもflat集合/SHAを照合する。
    from artifacts import extract_zip
    extract_zip(options.agent_zip, repo / "R0", spec["agent_members"], spec["binding"]["agent_zip_sha256"])
    if sha(repo / "R0/model.pth") != spec["weight_sha256"]:
        raise ValueError("固定重み不一致")
    if spec["binding"]["opponent"] == "B26":
        from projection import package
        projected = package(repo / "R0", repo / "B26", "B26", spec["opponent_binding"])
        save(out / "opponent_package.json", dict(label="B26", members=projected,
             certificate_sha256=spec["opponent_binding"]["packages"]["B26"]["certificate_sha256"]))
    os.environ.update(POOL_C0_WEIGHT=str(repo / "R0/model.pth"), POOL_ARM_DIR=str(out))
    import random
    import numpy as np
    import torch
    import ray
    import cloudpickle
    import psutil
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    if torch.cuda.is_available() or torch.__version__ != "2.7.0+cpu" or ray.__version__ != "2.46.0":
        raise RuntimeError("CPU指定版以外を拒否")
    affinity = sorted(os.sched_getaffinity(0))[:4]
    os.sched_setaffinity(0, affinity)
    import C0, H4, r8_contest_sample
    opponent = spec["binding"]["opponent"]
    enemy_policy = "H4" if opponent == "H4" else "FrozenL50"
    if opponent == "B26":
        import B26
    if not Path(r8_contest_sample.__file__).resolve().is_relative_to(source / "frozen/module"):
        raise ValueError("実学習時のReward/Agent moduleへ接続されていない")
    from ASRCAISim1.common import addPythonClass
    from ASRCAISim1.core import Entity, Fighter, Missile
    from ASRCAISim1.plugins.HandyRLUtility.distribution import getActionDistributionClass
    from ASRCAISim1.plugins.MatchMaker.TwoTeamCombatMatchMaker import (
        TwoTeamCombatMatchMonitor, managerConfigReplacer, factoryConfigReplacer)
    from pool_models import PoolStrictModel, PoolH4Model, PoolMatchMaker
    from training_adapter import marker_model_class, install_generator, install_audit, audit_moments
    from handyrl.generation import Generator
    from handyrl.environment import make_env
    from handyrl.model import ModelWrapper
    addPythonClass("Agent", "PoolLearnerAgent", C0.getUserAgentClass({}))
    addPythonClass("Agent", "PoolH4Agent", H4.getUserAgentClass({}))
    addPythonClass("Agent", "PoolFrozenL50Agent", (C0 if opponent == "H4" else B26).getUserAgentClass({}))
    # 凍結adapterそのものを使い、B26では提出Policyへの既存の直結経路を選択する。
    fixed_binding = dict(package="C0", members=binding["c0_members"]) if opponent == "H4" else dict(
        package="B26", members=spec["opponent_binding"]["packages"]["B26"]["members"])
    install_generator(Generator, fixed_binding,
                      binding["generator_source_sha256"])
    install_audit(Generator)
    classes = dict(TwoTeamCombatMatchMonitor=TwoTeamCombatMatchMonitor,
                   actionDistributionClassGetter=getActionDistributionClass)
    env_args = copy.deepcopy(config["env_args"])
    env_args.update(id=0, teams=["Blue", "Red"], policy_config=copy.deepcopy(config["policy_config"]))
    env_args["env_config"]["cwd"] = str(repo)
    if options.mode == "measured":
        env_args = prepare_overlay(repo, source, reference,
                    baseline_environment_sha256=spec["binding"]["environment_source_sha256"],
                    env_args=env_args)["env_args"]
    elif sha(repo / "handyrl/envs/ASRC/ASRCAISim1.py") != spec["binding"]["environment_source_sha256"]:
        raise ValueError("通常Environment不一致")
    env = make_env(env_args)
    original_set = env.setMatch

    def set_match(info):
        original_set(info)
        cfg = managerConfigReplacer(env.env.manager.getManagerConfig()(), info)
        cfg.update(seed=spec["binding"]["seed"], _pool_generation_seed=spec["binding"]["seed"])
        env.env.requestReconfigure(cfg, factoryConfigReplacer(env.env.manager.getFactoryModelConfig(True)(), info))

    env.setMatch = set_match
    # 既存PoolMatchMakerのidx 0=H4青、2=B26青、3=B26赤。中央seedと分布を維持する。
    index = spec["pool_index"]
    mm_config = copy.deepcopy(config["match_maker_args"])
    mm_config.update(policy_config=config["policy_config"], log_prefix=str(repo / "mm/matches"),
                     weight_pool=str(repo / "weights"), seed=spec["binding"]["seed"])
    mm_config["pool"].update(seed=spec["binding"]["seed"] - index, arm="B", mode="diagnostic", max_issued=index+1)
    mm = PoolMatchMaker(mm_config)
    mm.pool_issued = index
    match = mm.makeNextMatch("g", 0)
    color = spec["binding"]["color"]
    enemy_color = "Blue" if color == "Red" else "Red"
    if match["teams"][color]["Policy"] != "Learner" or match["teams"][enemy_color]["Policy"] != enemy_policy:
        raise ValueError("残条件の固定カードでない")
    for info in match["teams"].values():
        info["deterministic"] = False
    save(out / "match_info.json", match)
    models, factory = {}, {}
    for policy, cls in (("Learner", PoolStrictModel), (enemy_policy, PoolH4Model if opponent == "H4" else marker_model_class())):
        pc = env.policy_config[policy]
        mc = copy.deepcopy(pc.get("model_config", {}))
        mc.update(custom_classes=classes, auxiliary_task_truth_space=pc["auxiliary_task_truth_space"])
        started = time.perf_counter()
        models[policy] = ModelWrapper(cls(pc["observation_space"], pc["action_space"],
                                getActionDistributionClass(pc["action_space"]), mc))
        models[policy].eval()
        factory[policy] = time.perf_counter() - started
    from pool_models import equal_state
    count = equal_state(models["Learner"].model.state_dict(),
                        torch.load(repo / "R0/model.pth", map_location="cpu", weights_only=True))
    save(out / "weight_load.json", dict(strict_equal=True, finite_tensors=count, sha256=spec["weight_sha256"],
                                       factory_seconds=factory, warmup_forwards=0))
    budget = Budget(out, limit=192*1024**2)
    common = Stream(out / "common.jsonl.gz", budget)
    events = Stream(out / "truth_events.jsonl.gz", budget)
    from trace_io import Recorder

    class Truth:
        def __init__(self):
            self.recorder = Recorder(out, Fighter, Missile)

        def reset(self, manager, match_info):
            self.recorder.reset(manager, match_info)
            if manager.getManagerConfig()()["seed"] != spec["binding"]["seed"]:
                raise ValueError("実Manager seed不一致")
            accessor = manager.getRuler()().manager

            def shot(args):
                actor = Entity.from_json(args[0])
                fighter = actor if isinstance(actor, Fighter) else actor.parent()
                missile = fighter.missiles[fighter.nextMsl - 1]()
                row = dict(kind="Shot", time=float(manager.getElapsedTime()), team=fighter.getTeam(),
                           shooter=fighter.getFullName(), missile=missile.getFullName(),
                           target=str(fighter.target.truth))
                events.write(self.recorder.normalize(row))

            def hit(args):
                weapon, target = Entity.from_json(args["wpn"]), Entity.from_json(args["tgt"])
                events.write(dict(kind="Hit", time=float(manager.getElapsedTime()), team=weapon.getTeam(),
                                  missile=weapon.getFullName(), target=target.getFullName()))

            def crash(args):
                common.write(dict(kind="Crash", time=float(manager.getElapsedTime()),
                                  asset=Entity.from_json(args).getFullName()))

            accessor.addEventHandler("Shot", shot)
            accessor.addEventHandler("Hit", hit)
            accessor.addEventHandler("Crash", crash)

        def step(self, manager, actions, when):
            self.recorder.after_step(manager, actions, when)

    def summarize(result):
        policy = result["policy"]
        from nn_tree import encode, arrays, floats
        hidden = floats(encode(result["hidden"]))
        if policy.size != 37 or len(hidden) != 512 or not all(np.isfinite(x) for x in hidden):
            raise ValueError("実NN/hidden形状または有限値が不正")
        for key, value in result.items():
            if key not in ("policy", "hidden") and value is not None and not np.isfinite(value).all():
                raise ValueError("実NNのvalue/returnが非有限")
        counts = dict(finite=int(np.isfinite(policy).sum()), nan=int(np.isnan(policy).sum()),
                      negative_inf=int(np.isneginf(policy).sum()), positive_inf=int(np.isposinf(policy).sum()))
        if counts["nan"] or counts["positive_inf"]:
            raise ValueError("実NN logitsが不正")
        return dict(valid=True, hidden_elements=len(hidden), counts=counts)

    def progress(steps, elapsed):
        used = sum(p.stat().st_size for p in out.parent.rglob("*") if p.is_file())
        if used > spec["native_output_cap_bytes"]:
            raise RuntimeError("初回1対の全Output予約を超過")
        print("GENERATOR_PROGRESS", options.mode, steps, elapsed, flush=True)

    recorder = RestGenerationRecorder(env, opponent=opponent, stream=common, truth=Truth(), typed=typed, rng=rng,
                                  summarize=summarize, progress=progress).attach()
    models = {name: (model if name == "FrozenL50" else recorder.model(model, name, factory_seconds=factory[name]))
              for name, model in models.items()}
    if opponent == "B26":
        from native_hooks_profile import NativeHooks
        import training_adapter
        training_adapter.FrozenEpisode = fresh_episode_class(training_adapter.FrozenEpisode)
        original_make_frozen = training_adapter.make_frozen

        def loaded_state(model):
            state = torch.load(repo / "B26/model.pth", map_location="cpu", weights_only=True)
            tensors = equal_state(model.state_dict(), state)
            if tensors != 315:
                raise ValueError("B26の全state_dictが不足")
            save(out / "opponent_weight_load.json", dict(strict_equal=True, finite_tensors=tensors,
                 sha256=sha(repo / "B26/model.pth"), warmup_forwards=0))

        observed_factory = recorder.frozen_factory(B26, hooks_class=NativeHooks, check_loaded_state=loaded_state)

        def make_frozen(module_name, members, args=None, **kwargs):
            if module_name != "B26" or members != fixed_binding["members"] or "factory" in kwargs:
                raise ValueError("固定B26以外へのfactory差し替えを拒否")
            return original_make_frozen(module_name, members, args, factory=observed_factory, **kwargs)

        training_adapter.make_frozen = make_frozen
    train = copy.deepcopy(config["train_args"]["Learner"])
    train["custom_classes"] = classes
    gen = Generator(env, train)
    # 実Worker(wid=1)の最初の探索cycleと同じ式。両群で固定し、性能検査には使わない。
    ec = train["exploration_config"]
    eps = ec["eps_start"] ** (1 + ec["alpha"] / (ec["cycle"] * train["worker"]["num_parallel"] - 1))
    args = dict(match_info=match, match_type="g", deterministics={"Learner": False, enemy_policy: False},
                exploration={"Learner": eps, enemy_policy: None}, role="g", model_epoch=30)
    ray_tmp = tempfile.mkdtemp(prefix="o1_cpu_ray_", dir="/tmp")
    completed = False
    try:
        ray.init(address="local", num_cpus=4, num_gpus=0, include_dashboard=False,
                 object_store_memory=256*1024**2, _temp_dir=ray_tmp)
        save(out / "ray_resources.json", ray.cluster_resources())
        random.seed(spec["binding"]["seed"])
        np.random.seed(spec["binding"]["seed"])
        torch.manual_seed(spec["binding"]["seed"])
        initial_rng = rng()
        if options.mode == "measured":
            episode = execute_with_probe(gen, models, args, probe_path=out / "terminal_score_probe.json")
        else:
            episode = gen.execute(models, args)
        if episode is None or env.terminal() is not True:
            raise ValueError("途中episodeは成功扱いにしない")
        final_rng = rng()
        stats = recorder.finish()
        blocks = ray.get(episode["moment"])
        (out / "moments").mkdir()
        receipts = []
        steps = 0
        for index, blob in enumerate(blocks):
            rows = cloudpickle.loads(bz2.decompress(blob))
            audit_moments(episode, rows)
            steps += len(rows)
            path = out / "moments" / f"{index:04d}.bz2"
            path.write_bytes(blob)
            receipts.append(dict(file=path.name, bytes=len(blob), sha256=sha(path), steps=len(rows)))
        if steps != episode["steps"] or stats["steps"] != steps:
            raise ValueError("実Generatorの全momentが欠損")
        save(out / "episode.json", dict(steps=steps, outcome=episode["outcome"], score=episode["score"],
              reward_total=episode["reward_total"], policy_map=episode["policy_map"],
              adapter=episode["frozen_l50_adapter"], blocks=receipts, recorder=stats,
              record_hidden_in=train["record_hidden_in"], optimizer_updates=0))
        recorder.truth.recorder.close(True)
        common.close()
        events.close()
        cpu_identity = sorted(set(line.strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                                  if line.startswith(("model name", "vendor_id", "cpu family", "stepping"))))
        resources = dict(python_version=list(sys.version_info[:3]), internet_enabled=False,
             model_warmup=False, cpu_affinity=sorted(os.sched_getaffinity(0)), cpu_identity=cpu_identity,
             python_executable=sys.executable, worker_session=spec["worker_session"],
             max_action_seconds=stats["max_action_seconds"],
             factory_plus_first_seconds=stats["factory_plus_first_seconds"],
             peak_rss_bytes=psutil.Process().memory_info().rss, threads=torch.get_num_threads())
        # RSSは下のfinallyでRay全子孫のログを保存する前のprocess peakをresourceで取得する。
        import resource
        resources["peak_rss_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        write_case_manifest(out / "manifest.json", environment=env, episode=episode,
                            binding=spec["binding"], resources=resources,
                            initial_rng=initial_rng, final_rng=final_rng)
        completed = True
        print("GENERATOR_COMPLETE", options.mode, steps, flush=True)
    finally:
        if not completed:
            try:
                recorder.truth.recorder.close(False)
                common.close()
                events.close()
            except Exception:
                pass
        ray.shutdown()
        logs = Path(ray_tmp) / "session_latest/logs"
        if logs.is_dir():
            shutil.copytree(logs, out / "ray_logs", symlinks=False)
        save(out / "process_end.json", dict(completed=completed, mode=options.mode))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "out", "repo", "spec", "reference", "bundle", "agent-zip"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--mode", choices=("normal", "measured"), required=True)
    main(p.parse_args())
