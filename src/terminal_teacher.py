"""O1の唯一の介入点。完走したGeneratorのoutcomeだけをU=2S−1へ接続する。

環境・報酬・moment・match_maker_resultには書き込まない。ASRC/ML依存なし。
"""
import copy
import hashlib
import json
import math

from src.official_terminal_score import launched_from_inventory, score_terminal, TEAMS


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False,
                                    separators=(",", ":")).encode()).hexdigest()


def validate_probe(record):
    if (record.get("schema") != "terminal-score-probe-v1"
            or record.get("status") != "complete" or record.get("mode") != "measure_only"
            or record.get("teacher_values_unchanged") is not True):
        raise ValueError("完走した変更前の計測票が必要")
    initial, final = record["initial_fighters"], record["final_fighters"]
    if set(initial) != set(final) or len(initial) != 10:
        raise ValueError("護衛・死亡機を含む全10Fighterが必要")
    sums = {field: dict.fromkeys(TEAMS, 0) for field in ("initial", "remaining")}
    for name, before in initial.items():
        after = final[name]
        if (before["team"] not in TEAMS or after["team"] != before["team"]
                or before["initial_missiles"] != before["remaining_missiles"]
                or after["initial_missiles"] != before["initial_missiles"]):
            raise ValueError("初期・終局の機体計数が不一致")
        a, b = before["initial_missiles"], after["remaining_missiles"]
        if type(a) is not int or type(b) is not int or not 0 <= b <= a:
            raise ValueError("不正な残弾")
        sums["initial"][before["team"]] += a
        sums["remaining"][before["team"]] += b
    if any(sum(v["team"] == t for v in initial.values()) != 5 for t in TEAMS):
        raise ValueError("各陣営5Fighterが必要")
    if sums["initial"] != record["initial_missiles"] or sums["remaining"] != record["remaining_missiles"]:
        raise ValueError("全機体と陣営別弾数が不一致")
    shots = launched_from_inventory(sums["initial"], sums["remaining"])
    if shots != record["launched_missiles"]:
        raise ValueError("発射数が不一致")
    official = record["official"]
    winner = "Draw" if record["raw_winner"] in ("", "Draw") else record["raw_winner"]
    actual = score_terminal(winner=winner, end_reason=official["end_reason"],
                            spent_time=official["spent_time"], hit_counts=record["hit_counts"],
                            launched_missiles=shots, error=False)
    if actual != official:
        raise ValueError("公式得点の再計算不一致")
    teams = record["player_teams"]
    if not teams or any(t not in TEAMS for t in teams.values()):
        raise ValueError("player陣営が不正")
    if set(teams) != set(record["legacy_outcome"]) or set(teams) != set(record["legacy_manager_score"]):
        raise ValueError("player集合が不一致")
    for p, team in teams.items():
        old = 0 if record["raw_winner"] == "" else 1 if team == record["raw_winner"] else -1
        if type(record["legacy_outcome"][p]) is not int or record["legacy_outcome"][p] != old:
            raise ValueError("旧勝敗教師値が変更されている")
    utilities = {p: actual["utilities"][t] for p, t in teams.items()}
    if utilities != record["candidate_utility_by_player"]:
        raise ValueError("player教師値の配賦不一致")
    return utilities


def connect(episode, record, arm):
    """元episodeを保持し、Ctrainは同一物、O1はoutcomeのみを差替えた浅いcopy。"""
    if arm not in ("Ctrain", "O1") or episode is None:
        raise ValueError("群名またはepisodeが不正")
    utilities = validate_probe(record)
    if episode["outcome"] != record["legacy_outcome"] or episode["score"] != record["legacy_manager_score"]:
        raise ValueError("元episodeと計測票が不一致")
    if set(episode["outcome"]) != set(utilities):
        raise ValueError("教師値player集合が不一致")
    target = episode["outcome"] if arm == "Ctrain" else utilities
    if any(type(v) not in (int, float) or not math.isfinite(v) or not -1 <= v <= 1 for v in target.values()):
        raise ValueError("有限な範囲内教師値が必要")
    result = episode if arm == "Ctrain" else dict(episode, outcome=dict(target))
    receipt = dict(schema="terminal-teacher-v1", status="passed", arm=arm,
                   probe_sha256=digest(record), legacy_outcome=copy.deepcopy(episode["outcome"]),
                   teacher_outcome=dict(target), official_utility=dict(utilities),
                   changed_fields=[] if arm == "Ctrain" else ["outcome"],
                   dense_actor_return_weight=1, reward_and_moments_unchanged=True)
    return result, receipt
