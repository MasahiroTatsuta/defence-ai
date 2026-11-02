"""解析をimportせず原票・CSV・旧原本・手元ZIPを照合する。stdlibのみ。"""
import csv
import hashlib
import json
import math
import statistics
from collections import Counter
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = HERE.parent / "2026-10-29_public-ready28-rcap-night"


def write(name, data):
    (HERE / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def digest(path):
    raw = path.read_bytes()
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def semantic(row):
    copy = json.loads(json.dumps(row))
    copy["detail"].pop("finishedTime")
    return json.dumps(copy, sort_keys=True)


def main():
    current = json.loads((HERE / "summary.json").read_text())
    previous = json.loads((OLD / "summary.json").read_text())
    rows = list(csv.DictReader((HERE / "matches.csv").open()))
    assert len(rows) == 20
    comparison = {}
    for source in previous["sources"]:
        assert digest(OLD / source["saved"]) == {k: source[k] for k in ("bytes", "sha256")}
    for source in current["sources"]:
        path = HERE / source["saved"]
        assert path.read_bytes() == Path(source["source"]).read_bytes()
        assert digest(path) == {k: source[k] for k in ("bytes", "sha256")}
        raw = json.loads(path.read_bytes())
        decimal_raw = json.loads(path.read_bytes(), parse_float=Decimal)
        label = source["agent"]
        agent = current["agents"][label]
        assert str(decimal_raw[0]["score"]) == agent["public_rating"]
        assert raw[0]["record"] == agent["header_record"]
        assert sum(raw[0]["record"].values()) == agent["header_record_total"]
        assert len(raw[1:]) == agent["detail_count"] == 10
        assert dict(Counter(m["result"] for m in raw[1:])) == agent["detail_record"]
        scores = [m["detail"]["scores"][m["own"]] for m in raw[1:]]
        assert math.isclose(statistics.mean(scores), float(agent["mean_own_score"]), abs_tol=1e-14)
        assert math.isclose(statistics.stdev(scores)/math.sqrt(len(scores)), float(agent["descriptive_se"]), abs_tol=1e-14)
        assert all(m["detail"]["error"] is False and m["detail"]["logs"] == {} for m in raw[1:])
        assert dict(Counter(m["detail"]["endReason"] for m in raw[1:])) == agent["end_reasons"]
        assert dict(Counter(str(m["detail"]["numAlives"][m["own"]]) for m in raw[1:] if m["result"] == "Lose")) == agent["loss_own_alives"]
        for side in ("Red", "Blue"):
            assert dict(Counter(m["result"] for m in raw[1:] if m["own"] == side)) == agent["sides"][side]
        selected = [r for r in rows if r["agent"] == label]
        assert len(selected) == 10
        for i, (row, match) in enumerate(zip(selected, raw[1:]), 1):
            detail = match["detail"]
            own = match["own"]
            assert int(row["index"]) == i and row["own"] == own and row["result"] == match["result"]
            assert float(row["own_score"]) == detail["scores"][own]
            assert float(row["own_alives"]) == detail["numAlives"][own]
            assert float(row["opponent_alives"]) == detail["numAlives"]["Blue" if own == "Red" else "Red"]
            assert row["end_reason"] == detail["endReason"] and int(row["step_count"]) == detail["step_count"]
            assert float(row["finished_time"]) == detail["finishedTime"] and row["error"] == "False"
        prior_source = next(s for s in previous["sources"] if s["agent"] == label)
        prior = json.loads((OLD / prior_source["saved"]).read_bytes())
        same_name = Path(source["source"]).name == Path(prior_source["source"]).name
        comparison[label] = {
            "previous_file": prior_source["saved"],
            "public_rating": agent["public_rating"],
            "rating_difference_from_previous_reference": str(Decimal(agent["public_rating"])-Decimal(previous["agents"][label]["public_rating"])),
            "same_filename": same_name,
            "header_count_difference_reference_only": {k: raw[0]["record"][k]-prior[0]["record"][k] for k in raw[0]["record"]} if same_name else None,
            "same_semantic_detail_rows": sum(semantic(m) in {semantic(p) for p in prior[1:]} for m in raw[1:]),
            "same_submission_and_independent_new_matches_verified": False,
        }
    write("comparison.json", comparison)
    old_binding = json.loads((OLD / "local_zip_binding.json").read_text())["local_zip_verified"]
    bindings = {}
    for name, expected in old_binding.items():
        bindings[name] = digest(ROOT / "submissions" / name)
        assert bindings[name] == expected
    completed = json.loads((HERE.parent / "2026-10-29_o1-raw-cpu-plan/completion.json").read_text())["zip"]
    ready30 = Path(completed["path"])
    bindings[ready30.name] = digest(ready30)
    assert bindings[ready30.name] == {k: completed[k] for k in ("bytes", "sha256")}
    desktop = Path(completed["desktop_path"])
    desktop_present = desktop.exists()
    if desktop_present:
        assert ready30.read_bytes() == desktop.read_bytes()
    assert ready30.read_bytes() == (ROOT / "submissions/learnerr0_e30_20261028_ready.zip").read_bytes()
    write("local_zip_binding.json", {"local_zip_verified": bindings, "ready28_ready30_exact_bytes_equal": True, "desktop_ready30_present": desktop_present, "desktop_ready30_exact_bytes_equal": True if desktop_present else None, "server_zip_identity_verified": False})
    report = {
        "status": "passed", "new_raw_files": 2,
        "new_raw_bytes": sum(s["bytes"] for s in current["sources"]),
        "detail_count": 20, "detail_errors": 0,
        "old_raw_unchanged": True, "downloads_match": True,
        "decimal_float_and_csv_match": True, "local_zips_match_prior_sha": True,
        "public_rating_ready_minus_rcap": str(Decimal(current["agents"]["R0_ready"]["public_rating"])-Decimal(current["agents"]["Rcap"]["public_rating"])),
        "controlled_performance_samples_added": 0,
    }
    write("verification.json", report)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
