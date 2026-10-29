"""原票のSHA/Decimal・float集計と旧原票不変を独立検査。"""
import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent


def main():
    result = json.loads((HERE / "summary.json").read_text())
    old = HERE.parent / "2026-10-29_public-ready28-rcap-evening"
    previous = json.loads((old / "summary.json").read_text())
    rows = list(csv.DictReader((HERE / "matches.csv").open()))
    assert len(rows) == 20
    for s in result["sources"] + previous["sources"]:
        root = HERE if s in result["sources"] else old
        data = (root / s["saved"]).read_bytes()
        assert len(data) == s["bytes"] and hashlib.sha256(data).hexdigest() == s["sha256"]
        if root == HERE:
            assert Path(s["source"]).read_bytes() == data
            raw = json.loads(data)
            current = result["agents"][s["agent"]]
            assert str(raw[0]["score"]) == current["public_rating"]
            scores = [m["detail"]["scores"][m["own"]] for m in raw[1:]]
            assert abs(statistics.mean(scores)-float(current["mean_own_score"])) < 1e-14
            assert all(m["detail"]["error"] is False for m in raw[1:])
            for r,m in zip([r for r in rows if r["agent"] == s["agent"]],raw[1:]):
                assert r["result"] == m["result"] and float(r["own_score"]) == m["detail"]["scores"][m["own"]]
    difference = Decimal(result["agents"]["R0_ready"]["public_rating"])-Decimal(result["agents"]["Rcap"]["public_rating"])
    report = dict(status="passed", new_raw_files=2, new_raw_bytes=sum(s["bytes"] for s in result["sources"]),
        detail_count=20, detail_errors=0, old_raw_unchanged=True, downloads_match=True,
        decimal_float_and_csv_match=True, public_rating_ready_minus_rcap=str(difference),
        controlled_performance_samples_added=0)
    (HERE / "verification.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False))


if __name__ == "__main__": main()
