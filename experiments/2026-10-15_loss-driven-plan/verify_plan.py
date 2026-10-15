"""カード・予約seed・固定入力と計画の整合性を標準ライブラリで検査する。"""
import ast
import hashlib
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pairs(cards, expected_n):
    grouped = defaultdict(list)
    for card in cards:
        grouped[(card["pair_id"], card["opponent"], card["color"])].append(card)
    assert len(grouped) == expected_n
    assert all(len(group) == 2 for group in grouped.values())
    return grouped


def main():
    manifest = read(HERE / "source_manifest.json")
    schedule = read(HERE / "schedule.json")
    hypotheses = read(HERE / "hypotheses.json")
    cases = read(HERE / "cases.json")
    ledger = read(HERE / "seed_ledger.json")
    for name, expected in manifest["sources_sha256"].items():
        assert sha(ROOT / name) == expected, name
    for name, metadata in manifest["archives"].items():
        path = ROOT / metadata["path"]
        assert sha(path) == metadata["sha256"] and path.stat().st_size == metadata["bytes"]
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None
            assert {member: hashlib.sha256(archive.read(member)).hexdigest() for member in archive.namelist()} == metadata["members"]
    assert manifest["fixed_weight_sha256"] == "0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d"
    for name in ("phase1_cold_prefix", "phase1_neutrality"):
        assert len(schedule[name]) == 12
        grouped = pairs(schedule[name], 6)
        assert all({row["variant"] for row in group} == {"reference", "recorded"} for group in grouped.values())
        first = schedule[name][0]
        assert (first["focal"], first["opponent"], first["color"]) == ("L50", "BenchMark", "Red")
        assert {row["seed"] for row in schedule[name]} == {26101501}
    assert len(schedule["phase1_known_diagnosis"]) == 8
    assert len(cases["known_diagnostic_cases"]) == 4
    for case in cases["known_diagnostic_cases"]:
        path = ROOT / case["raw_path"]
        assert sha(path) == case["raw_sha256"]
        raw = read(path)
        detail, = raw["details"].values()
        assert raw["own"] == case["color"] and detail["config"]["seed"] == case["seed"]
        if case["opponent"] == "H4":
            assert raw["loss"] == 1 and detail["endReason"] == "ELIMINATION" and detail["numAlives"][case["color"]] >= 3
        else:
            assert raw["draw"] == 1 and detail["endReason"] == "TIMEUP"
    assert len(schedule["phase2_pilot"]) == 8
    assert all(card["seed"] is None for card in schedule["phase2_pilot"])
    assert schedule["pilot_binding"]["secondary_cases_seed"] == 26101502
    assert "binding.json" in schedule["pilot_binding"]["before_first_pilot_post"]
    assert len(schedule["phase5_final_zip"]) == 4
    assert {card["seed"] for card in schedule["phase5_final_zip"]} == {26101503}
    assert len(schedule["phase5_li1_selfplay"]) == 1
    assert schedule["phase5_li1_selfplay"][0]["conditional_on"] == "LI1"
    for key, n in (("phase3_exploration", 20), ("phase4_confirmation", 50)):
        cards = schedule[key]
        assert len(cards) == n * 8
        grouped = pairs(cards, n * 4)
        assert len({card["seed"] for card in cards}) == n
        assert len({(card["seed"], card["opponent"], card["color"], card["variant"]) for card in cards}) == len(cards)
        first_variants = Counter()
        for group in grouped.values():
            assert {row["variant"] for row in group} == {"L50", "selected_candidate"}
            first_variants[(group[0]["opponent"], group[0]["color"], group[0]["variant"])] += 1
        assert len(first_variants) == 8 and set(first_variants.values()) == {n // 2}
        assert set(Counter(card["seed"] for card in cards).values()) == {8}
    assert not set(schedule["exploration_seeds"]) & set(schedule["confirmation_seeds"])
    assert not set(ledger["known_replay_seeds_not_performance"]) & set(schedule["exploration_seeds"] + schedule["confirmation_seeds"])
    assert ledger["new_seed_count"] == len(set(ledger["new_reserved_seeds"])) == 73
    assert ledger["overlap"] == []
    prior = set(ledger["preserved_prior_NR1_reservations"]) | set(range(26100630, 26100650))
    for name, data in ledger["prior_sources"].items():
        assert sha(ROOT / name) == data["sha256"], name
        prior.update(data["seeds"])
    assert len(prior) == ledger["prior_seed_count"] == 360
    assert not prior & set(ledger["new_reserved_seeds"])
    assert schedule["limits"]["action_seconds"] == 3.0 and schedule["limits"]["memory_gib"] == 7.5
    assert schedule["limits"]["cpu_vcpus"] == 4 and schedule["limits"]["max_parallel"] == 2
    assert schedule["limits"]["offline"] and schedule["limits"]["private"] and not schedule["limits"]["warmup"]
    assert schedule["selected_candidate"] is None and schedule["new_jobs_started"] == schedule["new_posts"] == 0
    assert not schedule["auto_adopt"] and schedule["old_samples_or_public_records_added_to_performance"] == 0
    assert hypotheses["LI1"]["fixed_parameters"]["radius_m"] == 60000
    assert hypotheses["LI1"]["fixed_parameters"]["horizon_seconds"] == 120
    assert not hypotheses["LI1"]["fixed_parameters"]["parameter_sweep"]
    assert hypotheses["NR1"]["rule_change"] is False
    stats = read(HERE / "statistics_spec.json")
    assert stats["primary_by_candidate"] == {"LI1": "H4", "NR1": "BenchMark"}
    assert stats["secondary_by_candidate"] == {"LI1": "BenchMark", "NR1": "H4"}
    shadow = read(HERE / "h4_shadow_support.json")
    assert [(row["detail_index"], row["result"]) for row in shadow["details"] if row["first_possible_triggers"]] == [(4, "Win")]
    for path in HERE.glob("*.py"):
        ast.parse(path.read_text())
    full_matches = sum(len(schedule[key]) for key in ("phase1_neutrality", "phase1_known_diagnosis", "phase2_pilot", "phase3_exploration", "phase4_confirmation", "phase5_final_zip", "phase5_li1_selfplay"))
    assert full_matches == 593
    report = dict(status="design_and_cards_static_verified_not_implemented_or_started", full_matches_max=full_matches,
        cold_prefixes=12, phase1_full_matches=20, phase2_pilot=8, exploration_matches=160, exploration_seed_units=20,
        confirmation_matches=400, confirmation_seed_units=50, final_zip_common_matches=4, final_LI1_selfplay_matches=1,
        prior_fixed_or_reserved_seed_count=360, new_reserved_seed_count=73, seed_overlap=0,
        candidate_selection=None, pilot_binding_pending=True, h4_shadow_loss_intervention_opportunities=0,
        source_inputs_checked=len(manifest["sources_sha256"]), source_archive_crc_and_member_sha_checked=True,
        native_or_model_load=False, new_matches_started=0, new_external_posts=0, can_launch_jobs_without_implementation=False,
        plan_files_sha256={path.name: sha(path) for path in HERE.iterdir() if path.is_file() and path.name not in ("verification.json", "seal.json")})
    (HERE / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    for path in HERE.glob("*.md"):
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
            if not target.startswith(("https:", "http:", "#")):
                assert (path.parent / target.split("#")[0]).resolve().exists(), target
    print(json.dumps({key: value for key, value in report.items() if key != "plan_files_sha256"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
