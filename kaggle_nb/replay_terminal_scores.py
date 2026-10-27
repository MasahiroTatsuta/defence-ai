"""保存済みv1.1.0原票の得点再計算。標準ライブラリのみ、外部API/ML起動なし。"""
import hashlib
import json
import math
from pathlib import Path

from src.official_terminal_score import TEAMS, score_terminal


def _close(actual, expected, label):
    if (type(actual) not in (int, float) or not math.isfinite(actual)
            or not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-15)):
        raise ValueError(f"{label}: 保存値と再計算値が不一致")


def replay_validation_result(result: dict) -> dict:
    """成功した単一対戦の原票だけを再計算し、保存済みの内訳とも照合する。

    原票には初期弾数/残弾の個別値がないので、保存されたlaunched_missilesを
    使用する。初期弾数を逆算して作らず、将来のManager計測検証とは区別する。
    """
    if result["status"] != "success" or result["own"] not in TEAMS:
        raise ValueError("成功した単一対戦の原票が必要")
    counts = [result[k] for k in ("win", "loss", "draw")]
    if any(type(v) is not int or v not in (0, 1) for v in counts) or sum(counts) != 1:
        raise ValueError("単一対戦の勝敗フラグが不正")
    if not isinstance(result["details"], dict) or len(result["details"]) != 1:
        raise ValueError("detailsは1試合分が必要")
    detail, = result["details"].values()
    if (detail["error"] is not False or detail["red_error_message"] != ""
            or detail["blue_error_message"] != ""):
        raise ValueError("エラー原票は再計算しない")
    d = detail["diagnostics"]
    if (d["schema"] != "v1.1.0-hit-events-v1" or d["distribution_version"] != "1.1.0"
            or d["score_basis"] != "hit_events/all_fighters_remaining_missiles"):
        raise ValueError("公式計数と異なるschema/version/basis")
    own = result["own"]
    other = "Blue" if own == "Red" else "Red"
    winner = own if result["win"] else other if result["loss"] else "Draw"
    recomputed = score_terminal(
        winner=winner, end_reason=detail["endReason"], spent_time=d["spent_time"],
        hit_counts=d["hit_counts"], launched_missiles=d["launched_missiles"], error=False,
    )
    if set(detail["scores"]) != set(TEAMS) or set(d["hit_rates"]) != set(TEAMS):
        raise ValueError("両陣営の得点・命中率が必要")
    for team in TEAMS:
        _close(detail["scores"][team], recomputed["scores"][team], f"scores.{team}")
        _close(d["hit_rates"][team], recomputed["hit_rates"][team], f"hit_rates.{team}")
    _close(d["time_bonus"], recomputed["time_bonus"], "time_bonus")
    _close(d["winner_hit_rate"], recomputed["hit_rates"].get(winner, 0.0), "winner_hit_rate")
    if any(not -1 <= u <= 1 for u in recomputed["utilities"].values()):
        raise ValueError("教師値候補が範囲外")
    _close(sum(recomputed["utilities"].values()), 0.0, "utilities.sum")
    if (result["draw"] == 1) != (not recomputed["decisive"]):
        raise ValueError("終了理由・勝敗フラグが矛盾")
    return recomputed


def audit_campaign(root: Path, binding: dict, manifest: dict) -> dict:
    """完了票が選んだcanonicalのみを読む。再試行の重複を追加しない。"""
    root = root.resolve()
    campaign = root / binding["path"]

    def read(path, expected=None):
        path = path.resolve()
        relative = path.relative_to(root).as_posix()
        data = path.read_bytes()
        proof = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        if expected and any(proof[k] != v for k, v in expected.items()):
            raise ValueError(f"SHA/bytes不一致: {relative}")
        manifest[relative] = proof
        return json.loads(data)

    completion = read(campaign / "completion.json", {"sha256": binding["completion_sha256"]})
    if completion["canonical_match_errors"] != 0 or completion["running_or_recovery_pending"] != 0:
        raise ValueError("エラーまたは回収待ちのあるcampaign")
    rows = read(campaign / "verified_rows_all.json", {"sha256": completion["rows_sha256"]})
    if len(rows) != binding["matches"] or len({r["card_id"] for r in rows}) != len(rows):
        raise ValueError("検証済みカード数/一意性が不一致")
    checked = []
    visited = set()
    jobs = set()
    for canonical in completion["canonical"]:
        job = canonical["job_id"]
        if job in jobs:
            raise ValueError("canonical job重複")
        jobs.add(job)
        attempt = (campaign / canonical["attempt"]).resolve()
        attempt.relative_to(campaign.resolve())
        receipt = read(attempt / "job01/recovery_report.json", {"sha256": canonical["report_sha256"]})
        if receipt["status"] != "api_and_all_files_verified" or receipt["job_id"] != job:
            raise ValueError("全回収票が不正")
        recovered = attempt / "job01/recovered"
        inventory = read(recovered / "inventory.json", {"sha256": receipt["archive_inventory_sha256"]})
        selected = [r for r in rows if r["job_id"] == job]
        if len(selected) != canonical["verified_matches"] or len(selected) != receipt["verified_matches"]:
            raise ValueError("canonical/全回収票/行の件数不一致")
        for row in selected:
            card = row["card_id"]
            if row["verified"] is not True or row["error"] is not None or card in visited:
                raise ValueError("失敗/未検証/重複カード")
            visited.add(card)
            suffix = f"/run/{card}/0/validation_results.json"
            names = [name for name in inventory if name.endswith(suffix)]
            if len(names) != 1:
                raise ValueError("原票の欠損または重複")
            raw_path = (recovered / names[0]).resolve()
            raw_path.relative_to(recovered.resolve())
            result = read(raw_path, inventory[names[0]])
            if result["own"] != row["color"]:
                raise ValueError("カードと原票の陣営が不一致")
            recomputed = replay_validation_result(result)
            _close(row["score"], recomputed["scores"][row["color"]], "verified_row.score")
            checked.append({
                "card_id": card, "job_id": job, "stage": row["stage"], "color": row["color"],
                "variant": row["variant"], "seed": row["seed"], "opponent": row["opponent"],
                "source": raw_path.relative_to(root).as_posix(),
                "end_reason": recomputed["end_reason"], "scores": recomputed["scores"],
                "utilities": recomputed["utilities"],
            })
    if len(checked) != len(rows) or visited != {r["card_id"] for r in rows}:
        raise ValueError("canonicalと検証済み行の集合不一致")
    return {"campaign": binding["path"], "status": "passed", "matches": len(checked), "rows": checked}
