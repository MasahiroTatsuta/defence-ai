"""L1（自軍護衛の前方に1機を留める）の純粋な判定。stdlibのみ。設計: experiments/2026-11-25_l1-design/design.md 1章。
守りの位置 S＝自軍護衛の位置＋(STATION_AHEAD_M, 0)（自チーム座標、+x は相手側）。
弾のある支援機（S1の突破役でなく ammo≥1）のうち S に水平距離で最も近い1機（同じ距離なら名前の順）を守り役とする。
守り役が S から水平 LEASH_M より離れていて、D2の担当でなく（assigned が False）、自機MWSが無い（own_mws が False）なら、
turn を自機から S への水平方位へ向ける（方位を返す。機体基準への変換と turn 表の選択は adapter）。target・pitch・射撃設定は変えない。
入力は自軍の合法観測（味方の名前・位置・残弾、自軍護衛の位置）、S1の役割、D2の担当の有無、自機MWSだけ。相手の航跡は使わない。"""
import math

STATION_AHEAD_M = 40000.0   # 守りの位置：自軍護衛の前方（自チーム座標 +x）の距離
LEASH_M = 15000.0           # 守り役が守りの位置からこれより離れたら戻す（ちょうどは戻さない）


def _finite(values):
    return all(math.isfinite(float(x)) for x in values)


def horizontal(a, b):
    return math.hypot(float(a[0]) - float(b[0]), float(a[1]) - float(b[1]))


def station(escort_p):
    """守りの位置（自チーム座標の水平2要素）。"""
    return (float(escort_p[0]) + STATION_AHEAD_M, float(escort_p[1]))


def guard_of(friends, strikers, escort_p):
    """守り役の名前と、守りの位置・守り役までの距離・弾のある支援機の数。弾のある支援機が無ければ名前は None。
    friends：[(name, p, ammo), ...] 生存している自軍戦闘機（自機を含む）。strikers：S1の突破役の名前の並び。"""
    s = station(escort_p)
    armed = [(horizontal(p, s), str(name)) for name, p, ammo in friends if name not in strikers and int(ammo) >= 1]
    if not armed:
        return None, s, None, 0
    d, name = min(armed)
    return name, s, d, len(armed)


def decide(own_name, friends, escort_p, strikers, assigned, own_mws):
    """戻り値 dict(applied, guard, station, distance, bearing, armed_supports, reason)。applied のときは turn を bearing へ向ける。
    own_name：自機の名前。friends：[(name, p, ammo), ...]（自チーム座標）。escort_p：自軍護衛の位置。
    strikers：S1の突破役の名前の並び（Noneは役割なし）。assigned：D2の担当か（Noneは不明）。own_mws：自機のミサイル警報（Noneは不明）。"""
    keep = lambda reason, guard=None, s=None, d=None, n=None: dict(applied=False, guard=guard, station=None if s is None else list(s), distance=d,
                                                                   bearing=None, armed_supports=n, reason=reason)
    if strikers is None:
        return keep('no S1 roles')
    if own_name in strikers:
        return keep('striker')
    names = [str(name) for name, _, _ in friends]
    if names.count(own_name) != 1 or len(set(names)) != len(names):
        raise ValueError('own fighter not unique in the friendly list')
    for name, p, ammo in friends:
        if isinstance(ammo, bool) or int(ammo) != ammo or ammo < 0:
            raise ValueError('invalid ammunition value')
        if len(p) != 3 or not _finite(p):
            raise ValueError('non-finite friendly position')
    if len(escort_p) != 3 or not _finite(escort_p):
        raise ValueError('non-finite escort position')
    guard, s, d, n = guard_of(friends, strikers, escort_p)
    if guard is None:
        return keep('no armed support', None, s, None, 0)
    if guard != own_name:
        return keep('not the guard', guard, s, d, n)
    if assigned is None:
        return keep('unknown D2 assignment', guard, s, d, n)
    if assigned:
        return keep('D2 assigned', guard, s, d, n)
    if own_mws is None:
        return keep('unknown own MWS', guard, s, d, n)
    if own_mws:
        return keep('own MWS', guard, s, d, n)
    if not d > LEASH_M:
        return keep('within the leash', guard, s, d, n)
    me = next(p for name, p, _ in friends if name == own_name)
    bearing = math.atan2(s[1] - float(me[1]), s[0] - float(me[0]))
    return dict(applied=True, guard=guard, station=list(s), distance=d, bearing=bearing, armed_supports=n, reason='return to the station')
