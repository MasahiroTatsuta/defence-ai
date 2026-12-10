"""EV1（前から来た誘導弾には、機首側へ寄せて回避する）の純粋な判定。mathのみ。
根拠: experiments/2026-12-04_random-trial-mining/result.md 結果1（乱択の自然実験：前方から来た区間で、回避のずらしを機首側へ寄せるほど
60秒以内に落ちる割合が下がる。22実験すべてで同じ向き。陣営試合の勝ち +.016/区間、t 3.06）。

自機MWSが作動している行（deploy が「誘導弾を背にする方位」＋evasion_turnTable[turn] へ向ける行）だけを見る。
- 背にする方位（away）＝ wrap(atan2(−Σy, −Σx) − 自機の機首の方位)。Σは自機MWSの航跡の方向（ローカル座標の単位ベクトル）の和。
  deploy の dstAz＝atan2(−dr[1], −dr[0])＋deltaAz と同じ式（dr の正規化は向きを変えない）。右が正、wrap は [−π, π)。
- |away| ≥ FRONT_DEG（誘導弾が機首の±45°以内から来た）なら、turn を evasion_turnTable の −sign(away)×OFFSET_DEG の番号にする
  （背にする方位から機首側へ45°寄せた方位。sign(0)＝+1）。それ以外（側方・後方）・自機MWSが無い行は変えない。
- evasion_turnTable にその値が一意に無い、方向の和が退化（水平成分がほぼ0）・非有限なら変えない。
入力は自機のMWS航跡の方向・自機の機首の方位・行動の番号・evasion_turnTable の数値だけ。IRSTの元の順序・内部オブジェクトは使わない。"""
import math

FRONT_DEG = 135.0         # |背にする方位| がこれ以上（＝誘導弾が機首の±45°以内から来た）なら当てる
OFFSET_DEG = 45.0         # 背にする方位から機首側へ寄せる角度（evasion_turnTable の端の値）
TABLE_TOLERANCE = 1e-9
DEGENERATE = 1e-12


def _finite(x):
    return not isinstance(x, bool) and isinstance(x, (int, float)) and math.isfinite(x)


def wrap(angle):
    """[−π, π) へ。"""
    return (angle + math.pi) % (2.0 * math.pi) - math.pi


def away_bearing(mws_directions, body_yaw):
    """誘導弾を背にする方位（機首からの相対、右が正、[−π, π)）。方向の和が退化・非有限なら None。"""
    if not _finite(body_yaw):
        return None
    x = 0.0
    y = 0.0
    for d in mws_directions:
        if len(d) < 2 or not _finite(d[0]) or not _finite(d[1]):
            return None
        x += float(d[0])
        y += float(d[1])
    if not (math.isfinite(x) and math.isfinite(y)) or math.hypot(x, y) <= DEGENERATE:
        return None
    return wrap(math.atan2(-y, -x) - float(body_yaw))


def offset_index(evasion_table_rad, away):
    """away に対して機首側へ寄せるずらし（−sign(away)×OFFSET_DEG）の evasion_turnTable の番号。一意に無ければ None。"""
    want = math.radians(-OFFSET_DEG if away >= 0.0 else OFFSET_DEG)
    hits = [i for i, value in enumerate(evasion_table_rad) if _finite(value) and abs(value - want) <= TABLE_TOLERANCE]
    return hits[0] if len(hits) == 1 else None


def decide(mws_directions, body_yaw, turn, evasion_table_rad):
    """戻り値 dict(applied, applied_turn, away, tracks, reason)。turn は差し替え前の turn の番号。"""
    if isinstance(turn, bool) or not isinstance(turn, int) or not 0 <= turn < len(evasion_table_rad):
        raise ValueError('turn index outside the evasion table')
    tracks = len(mws_directions)
    out = dict(applied=False, applied_turn=turn, away=None, tracks=tracks, reason=None)
    if tracks == 0:
        return dict(out, reason='no own MWS')
    away = away_bearing(mws_directions, body_yaw)
    if away is None:
        return dict(out, reason='degenerate MWS direction')
    out['away'] = away
    if abs(away) < math.radians(FRONT_DEG):
        return dict(out, reason='missile not from the front')
    index = offset_index(evasion_table_rad, away)
    if index is None:
        return dict(out, reason='no unique evasion table entry')
    return dict(out, applied=True, applied_turn=index, reason='front missile: evade toward the nose')
