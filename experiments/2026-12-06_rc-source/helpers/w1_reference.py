"""W1（突破役の弾温存）の純粋な判定。stdlibのみ。設計: experiments/2026-11-19_w1-design/design.md 2章。
S1の突破役（strikers）は、自機の残り弾が RESERVE 発以下のとき、相手護衛と識別できない航跡への target を 0（撃たない）にする。
護衛の識別は S1 と同じ合法識別（s1_reference.is_escort_track：自チーム座標の位置・高度・水平速度）を呼び出し側から受け取る。
入力は自機の残り弾（合法観測の remMsls）、S1の役割、NN（土台の後）の target 行動、航跡の位置・速度だけ。"""
import math

RESERVE = 2          # 残り弾がこれ以下なら、護衛と識別できない航跡へは撃たない


def decide(own_name, nn_target, strikers, own_ammo, enemies, max_enemy, is_escort_track):
    """戻り値 dict(applied, applied_target, ammo, escort_track, reason)。applied のときは target を 0 にする。
    own_name：自機の名前。nn_target：土台（S1a/P1）の後の target 行動（0は撃たない、k>=1は航跡一覧のk-1番）。
    strikers：S1の突破役の名前の並び（Noneは役割なし）。own_ammo：自機の残り弾（非負の整数）。
    enemies：[(p, v), ...]（Agentの航跡一覧と同じ順、自チーム座標）。max_enemy：target行動で指定できる航跡の数（maxEnemyNum）。
    is_escort_track：(p, v) -> bool。"""
    if isinstance(nn_target, bool) or int(nn_target) != nn_target or nn_target < 0:
        raise ValueError('target action must be a non-negative integer')
    nn_target = int(nn_target)
    if isinstance(max_enemy, bool) or int(max_enemy) != max_enemy or max_enemy < 1:
        raise ValueError('maxEnemyNum must be a positive integer')
    if isinstance(own_ammo, bool) or int(own_ammo) != own_ammo or own_ammo < 0:
        raise ValueError('own ammunition must be a non-negative integer')
    keep = lambda reason, escort=None: dict(applied=False, applied_target=nn_target, ammo=int(own_ammo), escort_track=escort, reason=reason)
    if strikers is None:
        return keep('no S1 roles')
    if own_name not in strikers:
        return keep('not striker')
    if own_ammo > RESERVE:
        return keep('ammo above reserve')
    if nn_target == 0:
        return keep('no target')
    if nn_target > min(len(enemies), int(max_enemy)):
        return keep('target outside the track list')
    p, v = enemies[nn_target - 1]
    if not all(math.isfinite(float(x)) for x in (*p, *v)):
        return keep('non-finite target track')
    if is_escort_track(tuple(float(x) for x in p), tuple(float(x) for x in v)):
        return keep('escort track', True)
    return dict(applied=True, applied_target=0, ammo=int(own_ammo), escort_track=False, reason='hold fire for the escort')
