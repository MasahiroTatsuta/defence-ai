"""配布形式のJSONテキストを標準ライブラリだけで検査する。"""
import csv
import hashlib
import json
from collections import Counter
from decimal import Decimal, localcontext
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCES = {
    "H4": ("h4_20261013_candidate.txt", "3061585e476763b76ac30c65e157e9f38b73e5caeb6a5fa6b6aeabe54166fe7f", "1534.045063115587", "1487.4176625675454"),
    "L50": ("learner50_20261014_candidate.txt", "b3846f4ba287d0b55fbfaddcab2e9199bf866c7c0782f2b2dff32a7267636a42", "1507.98901450388", "1524.6623664045276"),
}


def reject_constant(value):
    raise ValueError(f"Nonfinite JSON constant: {value}")


def counts(items):
    found = Counter(item["result"] for item in items)
    return {name: found[name] for name in ("Win", "Lose", "Draw")}


def analyze(agent, source):
    name, expected_sha, previous, reported = source
    raw = (ROOT / "recovered" / name).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == expected_sha
    data = json.loads(raw, parse_float=Decimal, parse_constant=reject_constant)
    assert isinstance(data, list) and len(data) > 1
    header, matches = data[0], data[1:]
    assert header["score"] == Decimal(reported)
    scores, rows = [], []
    for index, match in enumerate(matches, 1):
        own, result, detail = match["own"], match["result"], match["detail"]
        assert own in ("Red", "Blue") and result in ("Win", "Lose", "Draw")
        assert isinstance(detail["error"], bool)
        values = {team: Decimal(value) for team, value in detail["scores"].items()}
        assert all(value.is_finite() and 0 <= value <= 1 for value in values.values())
        assert abs(sum(values.values()) - 1) < Decimal("1e-14")
        score = values[own]
        assert (result == "Win" and score > Decimal("0.5")) or (result == "Lose" and score < Decimal("0.5")) or (result == "Draw" and score == Decimal("0.5"))
        logs = detail["logs"]
        assert isinstance(logs, dict)
        lengths = {key: len(logs[key]) if key in logs else None for key in ("observations", "actions", "infos")}
        rows.append({"agent": agent, "detail_index": index, "own": own, "result": result, "own_score": str(score), "endReason": detail["endReason"], "error": detail["error"], "finishedTime_as_logged": str(detail["finishedTime"]), "step_count": detail["step_count"], **{key + "_entries": value for key, value in lengths.items()}})
        scores.append(score)
    n = len(scores)
    mean = sum(scores) / n
    se = (sum((value - mean) ** 2 for value in scores) / (n * (n - 1))).sqrt()
    counter = counts(matches)
    comparable = {"win": counter["Win"], "loss": counter["Lose"], "draw": counter["Draw"], "nocontest": 0}
    error_count = sum(match["detail"]["error"] for match in matches)
    return {
        "raw_path": "recovered/" + name, "source_path": "/Users/masahiro/Downloads/" + name,
        "raw_bytes": len(raw), "raw_sha256": expected_sha,
        "public_score": header["score"], "previous_public_score": previous,
        "public_score_change": header["score"] - Decimal(previous),
        "header_record": header["record"], "header_record_total": sum(header["record"].values()),
        "detail_count": n, "detail_results": counter,
        "header_matches_detail_counts": error_count == 0 and header["record"] == comparable,
        "detail_results_by_color": {color: counts([match for match in matches if match["own"] == color]) for color in ("Red", "Blue")},
        "detail_mean_score": mean, "detail_score_sample_se": se,
        "detail_errors": error_count,
        "detail_end_reasons": dict(Counter(match["detail"]["endReason"] for match in matches)),
        "empty_step_logs": sum(not match["detail"]["logs"] for match in matches),
        "present_log_components_have_equal_lengths": all(row["observations_entries"] == row["actions_entries"] == row["infos_entries"] for row in rows if row["actions_entries"] is not None),
        "logged_action_entries": sum(row["actions_entries"] or 0 for row in rows),
        "details_with_fewer_logged_actions_than_global_steps": sum(row["actions_entries"] is not None and row["actions_entries"] < row["step_count"] for row in rows),
        "all_present_log_lengths_equal_step_count": all(all(row[key + "_entries"] == row["step_count"] for key in ("observations", "actions", "infos")) for row in rows if row["actions_entries"] is not None) if any(row["actions_entries"] is not None for row in rows) else None,
        "step_log_length_check_applicable_details": sum(row["actions_entries"] is not None for row in rows),
    }, rows


def main():
    with localcontext() as context:
        context.prec = 60
        agents, all_rows = {}, []
        for agent, source in SOURCES.items():
            agents[agent], rows = analyze(agent, source)
            all_rows.extend(rows)
        report = {
            "status": "recovered_with_header_detail_record_discrepancy",
            "batch_label": "2026-10-15 21:00 (user-reported)",
            "batch_timestamp_embedded_in_raw": False,
            "agents": agents,
            "L50_minus_H4_public_score": agents["L50"]["public_score"] - agents["H4"]["public_score"],
            "total_agent_match_details": len(all_rows),
            "unique_match_count_verifiable": False,
            "opponent_ids_or_common_seeds_available": False,
            "header_record_discrepancy_cause": "unknown; do not merge header and detail counts",
            "action_timeout_or_memory_limit_verified_by_raw": False,
            "new_simulator_runs": 0,
            "remote_mutations": 0,
            "controlled_benchmark_sample_increment": 0,
        }
        (ROOT / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n")
        with (ROOT / "matches.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(all_rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(all_rows)
        print(json.dumps({"status": report["status"], "details": len(all_rows), "agents": {key: {field: value[field] for field in ("public_score_change", "header_record", "detail_results", "detail_mean_score", "detail_score_sample_se", "detail_errors", "empty_step_logs")} for key, value in agents.items()}, "L50_minus_H4": report["L50_minus_H4_public_score"]}, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
