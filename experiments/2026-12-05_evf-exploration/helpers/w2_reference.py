"""W2（支援機の弾温存）の純粋な判定。stdlibのみ。設計: experiments/2026-11-23_w2-design/design.md 1章。
S1の突破役でない機体（支援機）は、D2の迎撃担当でない間、自機の残り弾が RESERVE 発以下なら、
相手護衛と識別できる航跡でも侵入航跡（自陣側で自軍護衛対象機へ近づく航跡）でもない航跡への target を 0（撃たない）にする。
護衛の識別（s1_reference.is_escort_track）と侵入の判定（d2_reference.incoming）は呼び出し側から受け取る。
入力は自機の残り弾（合法観測の remMsls）、S1の役割、D2の担当の有無、土台の後の target 行動、航跡の位置・速度、自軍護衛対象機の位置だけ。"""
import math

RESERVE = 2          # 残り弾がこれ以下なら、護衛でも侵入航跡でもない航跡へは撃たない


def decide(own_name, nn_target, strikers, assigned, own_ammo, enemies, max_enemy, escort_p, is_escort_track, incoming):
    """戻り値 dict(applied, applied_target, ammo, escort_track, incoming_track, reason)。applied のときは target を 0 にする。
    own_name：自機の名前。nn_target：土台の後の target 行動（0は撃たない、k>=1は航跡一覧のk-1番）。
    strikers：S1の突破役の名前の並び（Noneは役割なし）。assigned：D2の担当が出ているか（True/False、Noneは不明）。
    own_ammo：自機の残り弾（非負の整数）。enemies：[(p, v), ...]（Agentの航跡一覧と同じ順、自チーム座標）。
    max_enemy：target行動で指定できる航跡の数（maxEnemyNum）。escort_p：自軍護衛対象機の位置（自チーム座標）。
    is_escort_track：(p, v) -> bool。incoming：(p, v, escort_p) -> bool。"""
    if isinstance(nn_target, bool) or int(nn_target) != nn_target or nn_target < 0:
        raise ValueError('target action must be a non-negative integer')
    nn_target = int(nn_target)
    if isinstance(max_enemy, bool) or int(max_enemy) != max_enemy or max_enemy < 1:
        raise ValueError('maxEnemyNum must be a positive integer')
    if isinstance(own_ammo, bool) or int(own_ammo) != own_ammo or own_ammo < 0:
        raise ValueError('own ammunition must be a non-negative integer')
    keep = lambda reason, escort=None, inc=None: dict(applied=False, applied_target=nn_target, ammo=int(own_ammo), escort_track=escort,
                                                      incoming_track=inc, reason=reason)
    if strikers is None:
        return keep('no S1 roles')
    if own_name in strikers:
        return keep('striker')
    if assigned is None:
        return keep('unknown D2 assignment')
    if assigned:
        return keep('D2 assigned')
    if own_ammo > RESERVE:
        return keep('ammo above reserve')
    if nn_target == 0:
        return keep('no target')
    if nn_target > min(len(enemies), int(max_enemy)):
        return keep('target outside the track list')
    p, v = enemies[nn_target - 1]
    if not all(math.isfinite(float(x)) for x in (*p, *v)):
        return keep('non-finite target track')
    p = tuple(float(x) for x in p); v = tuple(float(x) for x in v)
    if is_escort_track(p, v):
        return keep('escort track', True)
    if incoming(p, v, escort_p):
        return keep('incoming track', False, True)
    return dict(applied=True, applied_target=0, ammo=int(own_ammo), escort_track=False, incoming_track=False,
                reason='hold fire for incoming tracks and the escort')
