"""Q2（突破役の接近速度の射撃規律）の純粋な判定。mathのみ。設計: experiments/2026-11-30_q2-design/design.md 1章。
S1の突破役の行で、土台（S1・P1/D2・W1・W2・Q1・E1）の後の target が相手護衛と識別できない航跡を指し、その航跡の接近速度
（自機と航跡の3次元の位置・速度から、距離が縮む速さ）が CLOSING_MIN_MPS m/s 未満なら target を 0（撃たない）にする。
Q1（支援機）と同じ規則・同じ閾値・同じ接近速度の式を、突破役に当てる。ちょうど CLOSING_MIN_MPS は撃てる。
護衛の識別（s1_reference.is_escort_track）は呼び出し側から受け取る。
入力は自機の位置・速度（合法観測の自機の行）、S1の役割、土台の後の target 行動、航跡の位置・速度だけ。"""
import math

CLOSING_MIN_MPS = 300.0   # 接近速度がこれ未満の航跡（護衛を除く）へは撃たない（Q1と同じ値）


def closing_speed(own_p, own_v, p, v):
    """距離が縮む速さ（m/s、負なら離れていく）。c = −(v−v_own)·(p−p_own)／‖p−p_own‖（3次元）。距離0は ValueError。
    q1_reference.closing_speed と同じ式（Q2の検査で一致を確かめる）。"""
    dx = [float(p[j]) - float(own_p[j]) for j in range(3)]
    rng = math.sqrt(sum(x * x for x in dx))
    if not rng > 0.0:
        raise ValueError('zero range to the target track')
    return -sum((float(v[j]) - float(own_v[j])) * dx[j] for j in range(3)) / rng


def decide(own_name, nn_target, strikers, own_p, own_v, enemies, max_enemy, is_escort_track):
    """戻り値 dict(applied, applied_target, closing, escort_track, reason)。applied のときは target を 0 にする。
    own_name：自機の名前。nn_target：土台の後の target 行動（0は撃たない、k>=1は航跡一覧のk-1番）。
    strikers：S1の突破役の名前の並び（Noneは役割なし）。own_p・own_v：自機の位置・速度（自チーム座標、3要素）。
    enemies：[(p, v), ...]（Agentの航跡一覧と同じ順、自チーム座標）。max_enemy：target行動で指定できる航跡の数（maxEnemyNum）。
    is_escort_track：(p, v) -> bool。"""
    if isinstance(nn_target, bool) or int(nn_target) != nn_target or nn_target < 0:
        raise ValueError('target action must be a non-negative integer')
    nn_target = int(nn_target)
    if isinstance(max_enemy, bool) or int(max_enemy) != max_enemy or max_enemy < 1:
        raise ValueError('maxEnemyNum must be a positive integer')
    keep = lambda reason, closing=None, escort=None: dict(applied=False, applied_target=nn_target, closing=closing, escort_track=escort, reason=reason)
    if strikers is None:
        return keep('no S1 roles')
    if own_name not in strikers:
        return keep('not a striker')
    if nn_target == 0:
        return keep('no target')
    if nn_target > min(len(enemies), int(max_enemy)):
        return keep('target outside the track list')
    p, v = enemies[nn_target - 1]
    if len(own_p) != 3 or len(own_v) != 3 or len(p) != 3 or len(v) != 3:
        raise ValueError('non-3D motion')
    if not all(math.isfinite(float(x)) for x in (*own_p, *own_v)):
        raise ValueError('non-finite own motion')
    if not all(math.isfinite(float(x)) for x in (*p, *v)):
        return keep('non-finite target track')
    p = tuple(float(x) for x in p); v = tuple(float(x) for x in v)
    if is_escort_track(p, v):
        return keep('escort track', None, True)
    closing = closing_speed(own_p, own_v, p, v)
    if closing >= CLOSING_MIN_MPS:
        return keep('closing fast enough', closing, False)
    return dict(applied=True, applied_target=0, closing=closing, escort_track=False, reason='hold fire on a slow-closing track')
