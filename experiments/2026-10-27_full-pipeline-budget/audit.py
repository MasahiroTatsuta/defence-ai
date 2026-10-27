"""現存量の全件snapshot、COW共有計画/適用、全工程予算。外部API/MLは起動しない。"""
import argparse
from collections import defaultdict
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from kaggle_nb.cow_retention import clone_identical, sha
from kaggle_nb.full_pipeline_budget import full_budget, plan_three_arm_jobs


def save(path, data):
    encoded = (json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
    if path.suffix == ".gz":
        encoded = gzip.compress(encoded, compresslevel=9, mtime=0)
    with path.open("xb") as stream:
        stream.write(encoded)


def read(path):
    data = path.read_bytes()
    if path.suffix == ".gz":
        data = gzip.decompress(data)
    return json.loads(data)


def study_roots():
    return sorted(p for p in (ROOT/"experiments").iterdir() if p.is_dir() and p != HERE
                  and p.name[:4] == "2026" and p.name[:10] >= "2026-10-19")


def snapshot():
    started = time.monotonic()
    records, links, roots, project_total = {}, {}, study_roots(), 0
    # 全履歴も別集計。従来のR0/R1 study scopeと取り違えない。
    for parent, dirs, names in os.walk(ROOT/"experiments"):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in names:
            p = Path(parent)/name
            if p.is_file() and not p.is_symlink():
                project_total += p.stat().st_size
    paths = []
    for top in roots:
        for parent, dirs, names in os.walk(top):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for name in names:
                p = Path(parent)/name
                if p.is_symlink():
                    links[str(p.relative_to(ROOT))] = os.readlink(p)
                elif p.is_file():
                    paths.append(p)
    # 提出ZIPを都合よく選別しない。全submissions ZIPと対応するDesktopコピーを算入。
    for p in sorted((ROOT/"submissions").glob("*.zip")):
        paths.append(p)
        other = Path.home()/"Desktop"/p.name
        if other.is_file():
            paths.append(other)
    groups = defaultdict(list)
    for p in sorted(set(paths)):
        name = str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else "@Desktop/"+p.name
        info = dict(bytes=p.stat().st_size, sha256=sha(p))
        records[name] = info
        if p.is_relative_to(ROOT):
            rel = p.relative_to(ROOT)
            if "recovered" in rel.parts and p.name != "inventory.json" and info["bytes"] >= 4096:
                groups[(info["bytes"], info["sha256"])].append(name)
    actions = []
    for (size, digest), names in sorted(groups.items()):
        if len(names) < 2:
            continue
        source = names[0]
        for target in names[1:]:
            s = (ROOT/target).stat()
            if getattr(s, "st_flags", 0) or s.st_nlink != 1:
                continue
            actions.append(dict(source=source, target=target, bytes=size, sha256=digest))
    snap = dict(schema="retention-census-v1", roots=[str(p.relative_to(ROOT)) for p in roots],
                files=records, symlinks=links, own_new_evidence_excluded_and_separately_reserved=True,
                all_experiment_history_logical_bytes=project_total,
                scope="all experiments dated 2026-10-19 onward, all submissions ZIPs, matching Desktop ZIPs; no cache",
                logical_bytes=sum(v["bytes"] for v in records.values()), file_count=len(records),
                elapsed_seconds=time.monotonic()-started)
    save(HERE/"census.json.gz", snap)
    save(HERE/"cow_plan.json.gz", dict(schema="cow-plan-v1", actions=actions,
                                     target_bytes=sum(a["bytes"] for a in actions), target_count=len(actions),
                                     logical_saving_bytes=0, all_original_paths_preserved=True))
    print(json.dumps(dict(status="census_and_plan_saved", files=len(records), logical_bytes=snap["logical_bytes"],
                          candidate_cow_files=len(actions), candidate_cow_bytes=sum(a["bytes"] for a in actions))))


def apply():
    plan = read(HERE/"cow_plan.json.gz")
    if (HERE/"cow_receipt.json").exists():
        raise ValueError("適用済み。旧証拠を保持する")
    before = shutil.disk_usage(ROOT).free
    started = time.monotonic()
    count = total = 0
    with (HERE/"cow_journal.jsonl").open("x") as journal:
        for action in plan["actions"]:
            source, target = ROOT/action["source"], ROOT/action["target"]
            source.resolve().relative_to(ROOT)
            target.resolve().relative_to(ROOT)
            report = clone_identical(source, target, action["sha256"], prepared_directory=HERE/"prepared")
            journal.write(json.dumps(dict(target=action["target"], **report), sort_keys=True) + "\n")
            count += 1
            total += action["bytes"]
        journal.flush()
        os.fsync(journal.fileno())
    save(HERE/"cow_receipt.json", dict(status="all_planned_clones_content_and_attributes_verified", files=count,
        bytes_of_targets_now_sharing_source_data=total, logical_bytes_saved=0,
        data_files_removed=0, file_paths_changed=0, hardlinks_created=0,
        free_disk_before=before, free_disk_after=shutil.disk_usage(ROOT).free,
        free_disk_delta_is_not_an_exact_dedup_measurement=True, elapsed_seconds=time.monotonic()-started))
    print(json.dumps(dict(status="cow_applied_verified", files=count, target_bytes=total, logical_saving=0)))


def complete_census():
    """API原本に含まれるbytecodeは再生成cacheと区別し、初回snapshotへ補完する。"""
    snap = read(HERE/"census.json.gz")
    additional, inventories = {}, []
    for top in snap["roots"]:
        for parent, dirs, names in os.walk(ROOT/top):
            for name in names:
                p = Path(parent)/name
                rel = str(p.relative_to(ROOT))
                if ("recovered" in p.parts and "__pycache__" in p.parts and p.is_file()
                        and not p.is_symlink() and rel not in snap["files"]):
                    additional[rel] = dict(bytes=p.stat().st_size, sha256=sha(p))
    combined = {**snap["files"], **additional}
    for top in snap["roots"]:
        for p in (ROOT/top).rglob("inventory.json"):
            if p.parent.name != "recovered":
                continue
            entries = read(p)
            for name, pin in entries.items():
                f = (p.parent/name).resolve()
                rel = str(f.relative_to(ROOT))
                if rel not in combined or combined[rel] != pin:
                    raise ValueError("API原票が計上されていない/固定SHA不一致: " + rel)
            inventories.append(dict(path=str(p.relative_to(ROOT)), sha256=sha(p), files=len(entries)))
    save(HERE/"raw_bytecode_supplement.json.gz", dict(files=additional, bytes=sum(v["bytes"] for v in additional.values()),
        api_inventory_coverage=inventories, original_snapshot_preserved=True,
        original_downloaded_bytecode_included=True, regenerable_local_caches_outside_recovered_excluded=True))
    print(json.dumps(dict(status="all_api_originals_included", additional_files=len(additional),
                          additional_bytes=sum(v["bytes"] for v in additional.values()), inventories=len(inventories))))


def verify_and_budget():
    snap = read(HERE/"census.json.gz")
    supplement = read(HERE/"raw_bytecode_supplement.json.gz")
    combined = {**snap["files"], **supplement["files"]}
    for name, pin in combined.items():
        path = Path.home()/"Desktop"/name.removeprefix("@Desktop/") if name.startswith("@Desktop/") else ROOT/name
        if not path.is_file() or path.stat().st_size != pin["bytes"] or sha(path) != pin["sha256"]:
            raise ValueError("適用後の原本SHA/bytes不一致: " + name)
    for name, target in snap["symlinks"].items():
        if os.readlink(ROOT/name) != target:
            raise ValueError("symlink原本が変化")
    old = ROOT/"experiments/2026-10-26_d1-fair-comparison"
    gate = read(old/"pilot_resource_gate.json")
    jobs = plan_three_arm_jobs(read(old/"full_design_jobs.json"), gate["bounds"], gate["fixed_with_protocol_bound_bytes"])
    budget = full_budget(snap["logical_bytes"]+supplement["bytes"], jobs, free_bytes=shutil.disk_usage(ROOT).free)
    own = sum(p.stat().st_size for p in HERE.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    if own > budget["components"]["new_inventory_and_protocol_metadata"]:
        raise ValueError("今回の計測/予算証拠が予約容量を超過")
    save(HERE/"three_arm_jobs.json", dict(status="resource_templates_only_no_seeds_assigned", jobs=jobs))
    save(HERE/"budget_report.json", budget)
    save(HERE/"verification.json", dict(status="all_original_bytes_verified_and_budget_calculated",
        checked_files=len(combined), checked_symlinks=len(snap["symlinks"]),
        before_census_sha256=sha(HERE/"census.json.gz"), cow_plan_sha256=sha(HERE/"cow_plan.json.gz"),
        raw_bytecode_supplement_sha256=sha(HERE/"raw_bytecode_supplement.json.gz"),
        api_inventory_count=len(supplement["api_inventory_coverage"]),
        original_paths_and_content_unchanged=True, new_simulation_training_or_api_posts=0,
        current_5gib_cap_changed=False, launch_ready=False, new_own_evidence_bytes=own,
        inherited_fixed_per_cpu_job_bytes=gate["fixed_with_protocol_bound_bytes"],
        inherited_case_bounds_unchanged=True,
        budget_sources_sha256={name:sha(old/name) for name in ("full_design_jobs.json", "pilot_resource_gate.json")},
        implementation_sha256={str(p.relative_to(ROOT)):sha(p) for p in (
            ROOT/"kaggle_nb/cow_retention.py", ROOT/"kaggle_nb/full_pipeline_budget.py", Path(__file__))}))
    print(json.dumps(dict(status=budget["status"], total_gib=budget["total_reserved_gib"],
                          proposed_gib=budget["proposed_cap_gib"], stages=budget["stages"],
                          free_space_fits=budget["local_free_and_recovery_space_fit"], originals_verified=len(combined))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("snapshot", "apply", "complete-census", "verify-budget"))
    args = parser.parse_args()
    {"snapshot": snapshot, "apply": apply, "complete-census": complete_census, "verify-budget": verify_and_budget}[args.mode]()
