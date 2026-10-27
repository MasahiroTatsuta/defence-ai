"""承認済み予算と最初1対の準備票を作る。ML/Ray/ASRC/APIは実行しない。"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from kaggle_nb.full_pipeline_budget import GIB, MIB, full_budget
from kaggle_nb.score_probe_connection import prepare_overlay
from kaggle_nb.shared_source import install_bundle, verify_bundle

OLD = ROOT / "experiments/2026-10-27_full-pipeline-budget"
SOURCES = ROOT / "experiments/2026-10-27_source-reference-score-probe"
FROZEN = ROOT / ("experiments/2026-10-20_reward-r1-main-retry2/job01/recovered/files/"
                 "reward_r1_main_retry2_20261020T035154Z")


def load(path):
    return json.loads(path.read_text())


def pin(path):
    data = path.read_bytes()
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def write(path, value):
    with path.open("x") as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n")


def prepare(destination):
    approval = load(HERE / "approval.json")
    for name, expected in approval["approved_source_records"].items():
        if pin(ROOT / name) != expected:
            raise ValueError("承認対象の旧予算/工程契約が変更された")
    old_budget = load(OLD / "budget_report.json")
    jobs = load(OLD / "three_arm_jobs.json")["jobs"]
    free = shutil.disk_usage(ROOT).free
    budget = full_budget(old_budget["components"]["existing_study_and_submission_logical_bytes"],
                         jobs, free_bytes=free, retention_cap_bytes=approval["cap_bytes"],
                         cap_approval=approval)
    if budget["components"] != old_budget["components"] or not (
        budget["status"] == "full_plan_fits_current_cap"
        and budget["local_free_and_recovery_space_fit"] and budget["stage_forecasts_fit"]
    ):
        raise ValueError("承認枠内の全工程予約または空き容量が成立しない")
    budget.update(approval_record=pin(HERE / "approval.json"), scope=approval["scope"],
                  approved_cap_margin_bytes=approval["cap_bytes"] - budget["total_reserved_bytes"])
    contract = load(OLD / "execution_contract.json")
    contract.update(state="retention_cap_approved_native_preparation_only", current_retention_cap_gib=10,
                    proposed_cap_approved=True, approval_record=pin(HERE / "approval.json"))

    reference = load(SOURCES / "source_bundle_reference.json")
    archive = SOURCES / "bundles/shared_sources_e67677a2a2a53dc9.zip"
    verify_bundle(archive, reference)
    original_env = FROZEN / "repo/handyrl/envs/ASRC/ASRCAISim1.py"
    config = load(FROZEN / "smoke/R0/config.json")
    normal_args = copy.deepcopy(config["env_args"])
    with tempfile.TemporaryDirectory(prefix="o1-overlay-check-") as temporary:
        temporary = Path(temporary)
        source = temporary / "sources"
        install_bundle(archive, reference, source, receipt_path=temporary / "install.json")
        repo = temporary / "repo"
        target = repo / "handyrl/envs/ASRC/ASRCAISim1.py"
        target.parent.mkdir(parents=True)
        shutil.copyfile(original_env, target)
        overlay = prepare_overlay(repo, source, reference,
                                  baseline_environment_sha256=pin(original_env)["sha256"],
                                  env_args=normal_args)
        if pin(target) != pin(original_env) or normal_args != config["env_args"]:
            raise ValueError("旧Environmentまたは通常env設定が変化した")
        measured_args = overlay["env_args"]
        reduced = dict(measured_args)
        del reduced["terminal_score_probe"]
        reduced["env"] = normal_args["env"]
        if reduced != normal_args:
            raise ValueError("計測群へ計測env選択以外の変更が混入した")
        overlay_receipt = dict(status="static_overlay_placement_passed_not_native_execution",
                               source_bundle=pin(archive), source_members=len(reference["files"]),
                               original_environment=pin(original_env),
                               overlay_sha256=overlay["overlay_sha256"],
                               original_environment_unchanged=True, normal_arguments_unchanged=True,
                               no_extra_argument_changes=True, native_execution=False)

    paths = [FROZEN / p for p in (
        "repo/handyrl/envs/ASRC/ASRCAISim1.py", "repo/handyrl/generation.py",
        "repo/handyrl/train.py", "repo/handyrl/worker.py", "helpers/training_adapter.py",
        "helpers/pool_hooks.py", "helpers/pool_models.py", "helpers/launch_arm.py",
        "smoke/R0/config.json", "binding.json")]
    paths += [SOURCES / "source_bundle_reference.json", ROOT / "kaggle_nb/score_probe_connection.py",
              ROOT / "kaggle_nb/check_terminal_score_neutrality.py",
              ROOT / "submissions/learnerr0_e30_20261027_ready.zip"]
    bindings = {str(path.relative_to(ROOT)): pin(path) for path in paths}
    plan = dict(
        schema="o1-first-native-pair-preparation-v1", scope=approval["scope"],
        status="prepared_static_only_no_launch", opponent="H4", color="Red", variant="frozen_R0",
        ordered_cases=["normal", "measured"], seed=None, seed_reserved=False,
        model_weight_sha256="c4bf2f5d791814fd50f697bad49e3bee3588fcfd690ae33cfa547533d6de6b14",
        training=False, optimizer_updates=0, performance_credit=0,
        required_data_path="native training Environment and Generator.execute with fixed CPU models",
        separate_fresh_processes=True, require_same_cpu_identity=True, require_same_initial_and_final_rng=True,
        required_cpu_count=4, internet=False, torch_threads=1, model_warmup=False,
        official_action_seconds=3.0, memory_gib=7.5, source_binding=bindings,
        first_pair_raw_all_output_bytes_cap=64*MIB,
        first_pair_cap_is_subset_of_diagnostics_pool=True, diagnostics_pool_bytes=512*MIB,
        first_pair_wall_seconds_cap=4*3600,
        polling_seconds=30, saved_progress_nonresponse_seconds=300,
        unchanged_poll_success_does_not_reset_response_timer=True,
        automatic_retry_only_within_all_original_and_retry_reservations=True,
        old_versions_require_terminal_and_all_output_recovery=True,
        remaining_six_cases_require_first_pair_all_raw_recovered_and_native_check_passed=True,
        neutrality_checker="kaggle_nb.check_terminal_score_neutrality.check_recovered_pair",
        neutrality_tolerance=0, stub_may_satisfy_native_gate=False,
        source_input_live_published_and_version_verified=False,
        seed_ledger_audited=False, live_cpu_slots_verified=False,
        native_generator_stream_recorder_and_notebook_built=False,
        continuous_monitor_and_recovery_controller_connected=False,
        native_neutrality_passed=False, launch_ready=False,
    )
    destination.mkdir()
    write(destination / "budget_report.json", budget)
    write(destination / "execution_contract.json", contract)
    write(destination / "first_pair_plan.json", plan)
    write(destination / "env_overlay_preview.json", dict(normal=normal_args, measured=measured_args))
    write(destination / "overlay_placement_check.json", overlay_receipt)
    write(destination / "manifest.json", dict(schema="o1-static-preparation-v1",
          approval=pin(HERE / "approval.json"),
          files={p.name: pin(p) for p in sorted(destination.iterdir())},
          source_pins=bindings, launch_ready=False, local_ml_ray_asrc_runs=0, kaggle_posts=0))
    print(json.dumps(dict(status="prepared_static_only", cap_gib=10,
          total_reserved_gib=budget["total_reserved_gib"], launch_ready=False)))


def verify(destination):
    manifest = load(destination / "manifest.json")
    if pin(HERE / "approval.json") != manifest["approval"]:
        raise ValueError("承認記録が変化した")
    for name, expected in manifest["files"].items():
        if pin(destination / name) != expected:
            raise ValueError("準備票が変化した: " + name)
    for name, expected in manifest["source_pins"].items():
        if pin(ROOT / name) != expected:
            raise ValueError("凍結入力が変化した: " + name)
    for name, expected in load(HERE / "approval.json")["approved_source_records"].items():
        if pin(ROOT / name) != expected:
            raise ValueError("旧予算または工程契約が変化した")
    print(json.dumps(dict(status="preparation_pins_verified", launch_ready=False)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    (verify if args.verify else prepare)(HERE / "preparation")
