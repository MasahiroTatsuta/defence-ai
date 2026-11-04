"""v1.1.0の終局対戦得点を計算する。ASRC/ML/乱数/入出力への依存なし。

Fight.runの代替としては接続しない。学習への接続前に得点再現を検証する部品。
命中数はHitイベント、発射数は護衛・死亡機を含む全Fighterの初期弾数−残弾。
経過時間にはシミュレーション秒を渡す。wall時間/step数は使用しない。
"""
import math
from collections.abc import Mapping


TEAMS = ("Red", "Blue")
SUPPORTED_END_REASONS = frozenset(("ELIMINATION", "PENALTY", "TIMEUP"))
SCORE_SCHEMA = "v1.1.0-official-terminal-score-v1"


def _counts(name: str, values: Mapping[str, int]) -> dict[str, int]:
    if not isinstance(values, Mapping) or set(values) != set(TEAMS):
        raise ValueError(f"{name}: Red/Blue両陣営の明示的な計数が必要")
    for team, count in values.items():
        if type(count) is not int or count < 0:
            raise ValueError(f"{name}.{team}: 0以上の整数が必要（bool不可）")
    return dict(values)


def launched_from_inventory(
    initial_missiles: Mapping[str, int], remaining_missiles: Mapping[str, int]
) -> dict[str, int]:
    """全Fighterの実計数を受け取る。死亡機や護衛の除外をここで補正しない。"""
    initial = _counts("initial_missiles", initial_missiles)
    remaining = _counts("remaining_missiles", remaining_missiles)
    if any(remaining[t] > initial[t] for t in TEAMS):
        raise ValueError("残弾が初期弾数を超えている")
    return {t: initial[t] - remaining[t] for t in TEAMS}


def score_terminal(
    *,
    winner: str,
    end_reason: str,
    spent_time: float,
    hit_counts: Mapping[str, int],
    launched_missiles: Mapping[str, int],
    error: bool,
) -> dict:
    """公式得点Sと候補教師値U=2S−1を返す。教師値への接続は行わない。

    欠損/エラー/非終局/未対応終了理由を引分や0点に変換せず拒否する。
    対応範囲はELIMINATION/PENALTY/TIMEUP。TIMEUPはwinnerにかかわらず.5。
    """
    if error is not False:
        raise ValueError("エラー試合またはerror未確認の試合は得点化しない")
    if winner not in (*TEAMS, "Draw"):
        raise ValueError("winnerはRed/Blue/Drawのいずれかが必要")
    if end_reason not in SUPPORTED_END_REASONS:
        raise ValueError("未対応または非終局のend_reason")
    if type(spent_time) not in (int, float) or not math.isfinite(spent_time) or spent_time < 0:
        raise ValueError("spent_timeは0以上の有限sim秒が必要")
    hits = _counts("hit_counts", hit_counts)
    shots = _counts("launched_missiles", launched_missiles)
    # Missile.behaveは各敵機についてHitを発火し、命中後も同じループを続ける。
    # 公式Fightもevent数/発射数をそのまま使い、率を1で切らない。
    # よってhits<=shotsやS/Uの範囲を公式得点計算側では仮定しない。
    rates = {t: hits[t] / shots[t] if shots[t] > 0 else 0.0 for t in TEAMS}
    # 配布Fight.runと演算順も同じにする。900秒以内は最大、1800秒以上は0。
    bonus = 0.1 * (1 if spent_time < 900.0 else max(0, 2.0 - spent_time / 900.0))
    scores = {t: 0.5 for t in TEAMS}
    decisive = end_reason in ("ELIMINATION", "PENALTY") and winner in TEAMS
    if decisive:
        loser = "Blue" if winner == "Red" else "Red"
        scores[winner] = 0.6 + 0.3 * rates[winner] + bonus
        scores[loser] = 1.0 - scores[winner]
    return {
        "schema": SCORE_SCHEMA,
        "winner": winner,
        "end_reason": end_reason,
        "spent_time": float(spent_time),
        "decisive": decisive,
        "hit_rates": rates,
        "time_bonus": bonus,
        "scores": scores,
        "utilities": {t: 2.0 * scores[t] - 1.0 for t in TEAMS},
    }
