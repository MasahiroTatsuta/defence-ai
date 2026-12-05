"""E1（相手護衛への遠距離射撃の禁止）の純粋な判定。mathのみ。設計: experiments/2026-11-28_e1-design/design.md 1章。
S1の役割がある行で、土台の後の target が相手護衛と識別できる航跡を指し、自機からその航跡までの3次元距離が HOLD_RANGE_M を越えるなら、
target を 0（撃たない）にする。突破役・支援機の両方。ちょうど HOLD_RANGE_M は撃てる。護衛の識別（s1_reference.is_escort_track）は呼び出し側から受け取る。
入力は自機の位置（合法観測の自機の行）、S1の役割、土台の後の target 行動、航跡の位置・速度だけ。"""
import math

HOLD_RANGE_M = 40000.0   # 相手護衛の航跡までの3次元距離がこれを越える間は撃たない


def decide(nn_target, strikers, own_p, enemies, max_enemy, is_escort_track):
    """戻り値 dict(applied, applied_target, range, escort_track, reason)。applied のときは target を 0 にする。
    nn_target：土台の後の target 行動（0は撃たない、k>=1は航跡一覧のk-1番）。strikers：S1の突破役の名前の並び（Noneは役割なし）。
    own_p：自機の位置（自チーム座標、3要素）。enemies：[(p, v), ...]（Agentの航跡一覧と同じ順、自チーム座標）。
    max_enemy：target行動で指定できる航跡の数（maxEnemyNum）。is_escort_track：(p, v) -> bool。"""
    if isinstance(nn_target, bool) or int(nn_target) != nn_target or nn_target < 0:
        raise ValueError('target action must be a non-negative integer')
    nn_target = int(nn_target)
    if isinstance(max_enemy, bool) or int(max_enemy) != max_enemy or max_enemy < 1:
        raise ValueError('maxEnemyNum must be a positive integer')
    keep = lambda reason, rng=None, escort=None: dict(applied=False, applied_target=nn_target, range=rng, escort_track=escort, reason=reason)
    if strikers is None:
        return keep('no S1 roles')
    if nn_target == 0:
        return keep('no target')
    if nn_target > min(len(enemies), int(max_enemy)):
        return keep('target outside the track list')
    p, v = enemies[nn_target - 1]
    if len(own_p) != 3 or len(p) != 3 or len(v) != 3:
        raise ValueError('non-3D motion')
    if not all(math.isfinite(float(x)) for x in own_p):
        raise ValueError('non-finite own position')
    if not all(math.isfinite(float(x)) for x in (*p, *v)):
        return keep('non-finite target track')
    p = tuple(float(x) for x in p); v = tuple(float(x) for x in v)
    if not is_escort_track(p, v):
        return keep('not an escort track', None, False)
    rng = math.sqrt(sum((p[j] - float(own_p[j])) ** 2 for j in range(3)))
    if not rng > HOLD_RANGE_M:
        return keep('escort within range', rng, True)
    return dict(applied=True, applied_target=0, range=rng, escort_track=True, reason='hold fire on a distant escort track')
