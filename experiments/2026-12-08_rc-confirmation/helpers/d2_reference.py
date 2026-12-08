"""D2（二重の迎撃）の純粋な判定。stdlibのみ。設計: experiments/2026-11-21_d2-design/design.md 2章。
P1（p1_reference.py）と同じ入力・同じ戻り値で、違いは担当の数だけ：侵入航跡ごとに、水平距離が近い順に ASSIGNEES 機（50km以内）の支援機を担当にする。
自陣側（自チーム座標で x<0）に入り、自軍の護衛対象機へ向かって近づいている相手機の航跡（「侵入航跡」）ごとに、
支援機（S1の突破役でない自軍戦闘機）のうち水平距離が最も近い1機を担当にする（50km以内のときだけ）。
担当の支援機は、自機のミサイル警報が鳴っていない間、target をその航跡にし、turn をその航跡の少し先（見越し点）へ向ける。
入力は自軍の合法観測（自チーム座標の味方・護衛対象機の位置と、航跡の位置・速度、S1の役割、自機MWSの有無）だけ。"""
import math

OWN_HALF_X_MAX_M = 0.0       # 航跡の x がこれより小さい（自陣側）
CLOSING_MIN_MPS = 150.0      # 自軍護衛対象機への水平の接近速度がこれより大きい
ENGAGE_RANGE_M = 50000.0     # 担当の支援機から航跡までの水平距離がこれ以下
LEAD_SPEED_MPS = 500.0       # 見越し時間＝距離÷500m/s（上限60秒）
LEAD_MAX_S = 60.0
ASSIGNEES = 2               # 侵入航跡ごとの担当の数（P1は1）


def _finite(values):
    return all(math.isfinite(float(x)) for x in values)


def incoming(p, v, escort_p):
    """航跡（位置p・速度v、自チーム座標）が自陣側で自軍護衛対象機へ近づいているか。非有限・同位置なら偽（何も変えない側）。"""
    if not (_finite(p[:2]) and _finite(v[:2]) and _finite(escort_p[:2])):
        return False
    dx, dy = float(escort_p[0]) - float(p[0]), float(escort_p[1]) - float(p[1])
    d = math.hypot(dx, dy)
    if d <= 0.0:
        return False
    closing = (float(v[0]) * dx + float(v[1]) * dy) / d
    return float(p[0]) < OWN_HALF_X_MAX_M and closing > CLOSING_MIN_MPS


def horizontal(a, b):
    return math.hypot(float(a[0]) - float(b[0]), float(a[1]) - float(b[1]))


def lead_bearing(me, p, v):
    """自機 me から航跡の見越し点（p＋v×τ、τ＝距離÷500m/s、上限60秒）への自チーム座標の水平方位。"""
    tau = min(LEAD_MAX_S, horizontal(me, p) / LEAD_SPEED_MPS)
    ax, ay = float(p[0]) + float(v[0]) * tau, float(p[1]) + float(v[1]) * tau
    return math.atan2(ay - float(me[1]), ax - float(me[0]))


def decide(own_name, nn_target, friends, escort_p, enemies, strikers, max_enemy, own_mws):
    """戻り値 dict(applied, applied_target, track_index, bearing, reason)。applied のときは target と turn（bearing）を差し替える。
    own_name：自機の名前。nn_target：NNのtarget行動（0は撃たない、k>=1は航跡一覧のk-1番）。
    friends：[(name, p), ...] 生存している自軍戦闘機（自機を含む）。escort_p：自軍護衛対象機の位置。
    enemies：[(p, v), ...]（Agentの航跡一覧と同じ順）。strikers：S1の突破役の名前の並び（Noneは役割なし）。
    max_enemy：target行動で指定できる航跡の数（maxEnemyNum）。own_mws：自機のミサイル警報（Noneは不明）。"""
    if isinstance(nn_target, bool) or int(nn_target) != nn_target:
        raise ValueError('target action must be an integer')
    nn_target = int(nn_target)
    if isinstance(max_enemy, bool) or int(max_enemy) != max_enemy or max_enemy < 1:
        raise ValueError('maxEnemyNum must be a positive integer')
    keep = lambda reason: dict(applied=False, applied_target=nn_target, track_index=None, bearing=None, reason=reason)
    if strikers is None:
        return keep('no S1 roles')
    if own_name in strikers:
        return keep('striker')
    if own_mws is None:
        return keep('unknown own MWS')
    if own_mws:
        return keep('own MWS')
    support = sorted((str(name), p) for name, p in friends if name not in strikers)
    mine = [p for name, p in support if name == own_name]
    if len(mine) != 1:
        raise ValueError('own fighter not unique in the friendly list')
    if not all(_finite(p[:2]) for _, p in support):
        return keep('non-finite friendly position')
    limit = min(len(enemies), int(max_enemy))
    tracks = [k for k in range(limit) if incoming(enemies[k][0], enemies[k][1], escort_p)]
    if not tracks:
        return keep('no incoming track')
    mine_assigned = []
    any_in_range = False
    for k in tracks:
        p = enemies[k][0]
        # 担当＝その航跡に水平距離が近い順に ASSIGNEES 機の支援機（同点は名前の順、50km以内）。味方どうしで同じ合法観測から同じ担当になる
        ranked = sorted((horizontal(q, p), n) for n, q in support)
        for d, name in ranked[:ASSIGNEES]:
            if d <= ENGAGE_RANGE_M:
                any_in_range = True
                if name == own_name:
                    mine_assigned.append((d, k))
    if not mine_assigned:
        return keep('assigned to another support fighter' if any_in_range else 'incoming track beyond engage range')
    d, k = min(mine_assigned)
    p, v = enemies[k]
    if not _finite(v[:2]):
        return keep('non-finite track velocity')
    return dict(applied=True, applied_target=k + 1, track_index=k, bearing=lead_bearing(mine[0], p, v),
                reason='engage the assigned incoming track')
