"""固定した既存原票だけで公式終局得点を照合。新規対戦/学習/POSTなし。"""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from kaggle_nb.replay_terminal_scores import audit_campaign


def main():
    inputs_bytes = (HERE / "inputs.json").read_bytes()
    inputs = json.loads(inputs_bytes)
    manifest = {}
    for name, expected in inputs["unchanged_files"].items():
        data = (ROOT / name).read_bytes()
        actual = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        if actual != expected:
            raise ValueError(f"変更しない評価/方策/ZIPのSHA不一致: {name}")
        manifest[name] = actual
    ref = inputs["reference"]
    with ZipFile(ROOT / ref["archive"]) as archive:
        source = archive.read(ref["member"])
    if hashlib.sha256(source).hexdigest() != ref["member_sha256"]:
        raise ValueError("配布物の得点参照ソースが不一致")
    reports = [audit_campaign(ROOT, binding, manifest) for binding in inputs["campaigns"]]
    count = sum(r["matches"] for r in reports)
    if count != 194:
        raise ValueError("固定した既存194試合と不一致")
    rows = [row for r in reports for row in r["rows"]]
    pinned_files_checked = len(manifest)
    for filename in ("src/official_terminal_score.py", "kaggle_nb/replay_terminal_scores.py",
                     "tests/test_official_terminal_score.py", str(Path(__file__).relative_to(ROOT)),
                     str((HERE / "check.py").relative_to(ROOT))):
        source = (ROOT / filename).read_bytes()
        ast.parse(source, feature_version=(3, 10))
        manifest[filename] = dict(bytes=len(source), sha256=hashlib.sha256(source).hexdigest())
    manifest[str((HERE / "inputs.json").relative_to(ROOT))] = dict(
        bytes=len(inputs_bytes), sha256=hashlib.sha256(inputs_bytes).hexdigest())
    verification = dict(
        status="passed_existing_score_replay_only", baseline_commit=inputs["baseline_commit"],
        existing_canonical_matches=count, campaigns_kept_separate=True,
        end_reasons=dict(Counter(row["end_reason"] for row in rows)),
        stages=dict(Counter(row["stage"] for row in rows)),
        input_files_fingerprinted=len(manifest),
        archived_evidence_and_unchanged_files_sha_verified=pinned_files_checked,
        scores_and_utilities_checked=True,
        archived_scores_absolute_tolerance=1e-15,
        unchanged_files=inputs["unchanged_files"],
        unchanged_distribution_reference=ref,
        initial_and_remaining_inventory_not_available_in_these_raw_results=True,
        new_performance_samples_added=0, new_matches_or_training=0,
        manager_probe_connected=False, native_neutrality_checked=False,
        teacher_values_or_agent_changed=False, new_zip_written=False,
        python_version=list(sys.version_info[:3]),
    )
    for filename, data in (("replay_report.json", reports), ("source_manifest.json", manifest),
                           ("verification.json", verification)):
        (HERE / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    print(json.dumps({k: verification[k] for k in (
        "status", "existing_canonical_matches", "end_reasons", "stages", "input_files_fingerprinted"
    )}, ensure_ascii=False))


if __name__ == "__main__":
    main()
