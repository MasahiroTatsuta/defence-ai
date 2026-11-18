"""F1（射撃規律）の純粋な判定。stdlibのみ。設計: experiments/2026-11-18_f1-design/design.md 2章。
味方の誘導弾がすでに向かっている相手戦闘機の航跡には、新たに撃たない（target行動を0にする）。
相手護衛かもしれない航跡（自チーム座標で x>=90km、相手陣地の奥）は例外として何もしない。
入力は自軍の合法観測（自チーム座標の航跡位置）と、飛行中の味方の弾ごとの「選んだ航跡と同じ対象か」（公式の Track3D.isSame の結果）だけ。"""
import math

EXEMPT_X_MIN_M = 90000.0


def possible_escort(p):
    """自チーム座標の航跡位置 p が相手陣地の奥（x>=90km）なら真。非有限なら真（何も変えない側に倒す）。"""
    x = float(p[0])
    if not math.isfinite(x):
        return True
    return x >= EXEMPT_X_MIN_M


def decide(nn_target, enemies, same_flags):
    """戻り値 (veto, track_index, reason)。
    nn_target：NNのtarget行動（0は撃たない、k>=1は航跡一覧のk-1番）。
    enemies：自チーム座標の航跡 [(p, v), ...]（Agentの航跡一覧と同じ順）。
    same_flags：飛行中（isAlive かつ hasLaunched）の味方の弾ごとに、その弾の目標が選んだ航跡と同じ対象か。"""
    if isinstance(nn_target, bool) or int(nn_target) != nn_target:
        raise ValueError('target action must be an integer')
    k = int(nn_target) - 1
    if k < 0:
        return False, None, 'no target'
    if k >= len(enemies):
        return False, None, 'target beyond the track list'
    if possible_escort(enemies[k][0]):
        return False, k, 'possible escort exempt'
    if any(bool(x) for x in same_flags):
        return True, k, 'friendly missile already in flight to this track'
    return False, k, 'no friendly missile in flight to this track'
