"""FR1（完全ルール化）の純粋な判定。mathのみ。設計: experiments/2026-12-04_full-rule-prototype/design.md 2章。
G2Hの規則の後に、まだNNの乱択のまま残る次元（turn・pitch・target・shotInterval・shotThreshold）を、役割ごとの決定的な規則で決める。
G2Hの規則が決めた turn（S1の突破役の会合点・D2の見越し点）は保ち、それ以外は FR1 がすべて決める（同じ合法入力から同じ出力。NNの値は使わない）。
入力は自軍の合法観測（自チーム座標の味方の名前・位置・速度・残弾、自軍護衛の位置、観測航跡の位置・速度、自機MWSの有無）、
G2Hの規則の判断（S1の役割と介入、L1の守り役、D2の担当と航跡の番号）、行動の表の数値だけ。相手護衛の真値・航跡ID・IRST元順序・内部オブジェクトは使わない。
役割：突破役（S1）／守り役（L1）／D2の担当／空き支援機（弾あり：僚機1機＋前衛）／弾の無い機体（見張り）。"""
import math

# ---- 射撃（target・shotInterval・shotThreshold） ----
ESCORT_LOW_RANGE_M = 40000.0     # 相手護衛への3次元距離の上限（自機高度 < ESCORT_HIGH_ALTITUDE_M）。E1と同じ
ESCORT_HIGH_RANGE_M = 60000.0    # 同（自機高度 ≥ ESCORT_HIGH_ALTITUDE_M）。S3(b)と同じ
ESCORT_HIGH_ALTITUDE_M = 10000.0
CLOSING_MIN_MPS = 300.0          # 護衛でない航跡は接近速度がこれ以上のときだけ撃つ（Q1・Q2と同じ）
INCOMING_RANGE_M = 50000.0       # 侵入航跡（自陣側で自軍護衛へ近づく航跡）への3次元距離の上限
FIGHTER_RANGE_M = 30000.0        # その他の護衛でない航跡への3次元距離の上限（30〜40kmの命中.052の区分を撃たない）
RESERVE = 2                      # 残弾がこれ以下なら：突破役は護衛だけ（W1）、担当でない支援機は護衛と侵入航跡だけ（W2）
ESCORT_SHOT_INTERVAL_S = 10.0    # 同じ航跡への再発射の間隔：相手護衛（当たれば勝ちで終わるので早めの2発目を許す）
FIGHTER_SHOT_INTERVAL_S = 40.0   # 同：戦闘機（1発の飛翔の間は重ね撃ちしない）
SHOT_THRESHOLD = 0.5             # RNorm の閾値（表の最大。距離・接近速度の規則が先に効き、RNormは物理の安全側の関門として残す）
# ---- 機動（turn・pitch） ----
HOLD_ALTITUDE_M = 12000.0        # 突破役・守り役・空き支援機・見張りの保持高度（S3(a)・G2Hと同じ）
ASSIGNED_ALT_MIN_M = 3000.0      # D2の担当（守り役以外）は担当の航跡の高度を保つ（この範囲に丸める）
ASSIGNED_ALT_MAX_M = 12000.0
BAND_SMALL_M = 250.0             # |目標−高度| がこれ以下なら水平（0°）
BAND_LARGE_M = 1500.0            # これを超えたら ±10°、間は ±5°
PITCH_SMALL_DEG = 5.0
PITCH_LARGE_DEG = 10.0
EVADE_OFFSET_RAD = 0.0           # 自機MWS中：誘導弾を背にした方位から 0°（真後ろへ離れる）
EVADE_PITCH_DEG = 0.0            # 自機MWS中：水平
GUARD_STATION_AHEAD_M = 40000.0  # 守り役の位置：自軍護衛＋(40km,0)（L1と同じ）
WING_BEHIND_M = 20000.0          # 僚機の位置：突破役の後方20km（自チーム座標 −x）
WING_JOIN_M = 5000.0             # 僚機の位置から5km以内なら突破役と同じ向きへ
SCREEN_AHEAD_M = 80000.0         # 前衛の位置：自軍護衛の前方80km
SCREEN_CENTER_M = 30000.0        # 同：自軍護衛から戦場の中央（y=0）の側へ最大30km
PICKET_AHEAD_M = 20000.0         # 弾の無い機体（見張り）の位置：自軍護衛の前方20km
TABLE_TOLERANCE = 1e-9


def _finite(values):
    return all(math.isfinite(float(x)) for x in values)


def horizontal(a, b):
    return math.hypot(float(a[0]) - float(b[0]), float(a[1]) - float(b[1]))


def range3(a, b):
    return math.sqrt(sum((float(a[j]) - float(b[j])) ** 2 for j in range(3)))


def closing_speed(own_p, own_v, p, v):
    """距離が縮む速さ（m/s、負なら離れていく）。q1_reference.closing_speed と同じ式。距離0は ValueError。"""
    dx = [float(p[j]) - float(own_p[j]) for j in range(3)]
    rng = math.sqrt(sum(x * x for x in dx))
    if not rng > 0.0:
        raise ValueError('zero range to the target track')
    return -sum((float(v[j]) - float(own_v[j])) * dx[j] for j in range(3)) / rng


def incoming(p, v, escort_p):
    """d2_reference.incoming と同じ判定（自陣側 x<0 で、自軍護衛への水平の接近速度が150m/sより大きい）。"""
    if not (_finite(p[:2]) and _finite(v[:2]) and _finite(escort_p[:2])):
        return False
    dx, dy = float(escort_p[0]) - float(p[0]), float(escort_p[1]) - float(p[1])
    d = math.hypot(dx, dy)
    if d <= 0.0:
        return False
    return float(p[0]) < 0.0 and (float(v[0]) * dx + float(v[1]) * dy) / d > 150.0


def pitch_command_deg(target_altitude_m, altitude_m):
    """目標ピッチ角（度、上昇が正）。区切り・角度は S3(a)・G2H と同じ。非有限ならNone。"""
    for x in (target_altitude_m, altitude_m):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
            return None
    e = float(target_altitude_m) - float(altitude_m)
    if e > BAND_LARGE_M:
        return PITCH_LARGE_DEG
    if e > BAND_SMALL_M:
        return PITCH_SMALL_DEG
    if e >= -BAND_SMALL_M:
        return 0.0
    if e >= -BAND_LARGE_M:
        return -PITCH_SMALL_DEG
    return -PITCH_LARGE_DEG


def exact_index(table, value):
    """表（数値の並び）の中で value と一致する番号。一意に無ければNone。"""
    hits = [i for i, x in enumerate(table) if math.isfinite(float(x)) and abs(float(x) - value) <= TABLE_TOLERANCE]
    return hits[0] if len(hits) == 1 else None


def nearest_index(table, value):
    """表の中で value に最も近い番号（同じ近さなら小さい番号。NNの値には依らない）。"""
    if len(table) == 0 or not math.isfinite(value) or not _finite(table):
        raise ValueError('invalid table')
    errors = [abs(float(x) - value) for x in table]
    best = min(errors)
    return min(i for i, e in enumerate(errors) if abs(e - best) <= 1e-12)


def stations(friends, strikers, guard, escort_p):
    """空き支援機と弾の無い機体の位置。戻り値 {name: (role, (x, y), extra)}。friends：[(name, p, v, ammo), ...]。
    空き支援機＝弾のある機体のうち突破役でも守り役でもない機体。突破役に水平距離で最も近い1機が僚機（同じ距離なら名前の順）、残りは前衛。
    突破役がいなければ全員が前衛。弾の無い機体（突破役でない）は見張り。"""
    roles = {}
    striker = None
    if strikers:
        hits = [f for f in friends if f[0] == strikers[0]]
        striker = hits[0] if len(hits) == 1 else None
    free = sorted(str(n) for n, p, v, a in friends if n not in (strikers or ()) and n != guard and int(a) >= 1)
    centre_y = float(escort_p[1]) - math.copysign(min(SCREEN_CENTER_M, abs(float(escort_p[1]))), float(escort_p[1])) if float(escort_p[1]) != 0.0 else 0.0
    screen = (float(escort_p[0]) + SCREEN_AHEAD_M, centre_y)
    wing = None
    if striker is not None and free:
        sp = striker[1]
        wing = min(free, key=lambda n: (horizontal(next(f[1] for f in friends if f[0] == n), sp), n))
        roles[wing] = ('wingman', (float(sp[0]) - WING_BEHIND_M, float(sp[1])), striker)
    for n in free:
        if n != wing:
            roles[n] = ('screen', screen, None)
    for n, p, v, a in friends:
        if n not in (strikers or ()) and n != guard and int(a) < 1:
            roles[str(n)] = ('picket', (float(escort_p[0]) + PICKET_AHEAD_M, float(escort_p[1])), None)
    return roles


def choose_target(own_name, own_p, own_v, own_ammo, is_striker, assigned, assigned_index, enemies, max_enemy, escort_p, is_escort_track):
    """射撃の標的（0は撃たない、k>=1は航跡一覧のk-1番）と理由。
    優先：相手護衛（距離の上限は自機高度で40/60km）→（D2の担当なら担当の航跡だけ）→ 侵入航跡（50km）→ その他の戦闘機（30km）。
    護衛でない航跡は接近速度300m/s以上だけ。残弾2発以下なら、突破役は護衛だけ、担当でない支援機は護衛と侵入航跡だけ。同じ優先の中では3次元距離の近い順（同じなら番号の小さい順）。"""
    if own_ammo < 1:
        return 0, 'no ammunition'
    altitude = -float(own_p[2])
    escort_limit = ESCORT_HIGH_RANGE_M if altitude >= ESCORT_HIGH_ALTITUDE_M else ESCORT_LOW_RANGE_M
    limit = min(len(enemies), int(max_enemy))
    escorts, incomings, fighters, assigned_ok = [], [], [], []
    for k in range(limit):
        p, v = enemies[k]
        if len(p) != 3 or len(v) != 3 or not _finite((*p, *v)):
            continue
        p = tuple(float(x) for x in p); v = tuple(float(x) for x in v)
        rng = range3(own_p, p)
        if not rng > 0.0:
            continue
        if is_escort_track(p, v):
            if rng <= escort_limit:
                escorts.append((rng, k))
            continue
        closing = closing_speed(own_p, own_v, p, v)
        if closing < CLOSING_MIN_MPS:
            continue
        inc = incoming(p, v, escort_p)
        if assigned and assigned_index == k and rng <= INCOMING_RANGE_M:
            assigned_ok.append((rng, k))
        if inc and rng <= INCOMING_RANGE_M:
            incomings.append((rng, k))
        elif not inc and rng <= FIGHTER_RANGE_M:
            fighters.append((rng, k))
    if escorts:
        return min(escorts)[1] + 1, 'escort'
    if assigned:
        if assigned_ok:
            return min(assigned_ok)[1] + 1, 'assigned track'
        return 0, 'assigned track not yet eligible'
    if is_striker and own_ammo <= RESERVE:
        return 0, 'striker reserve for the escort'
    if incomings:
        return min(incomings)[1] + 1, 'incoming track'
    if not is_striker and own_ammo <= RESERVE:
        return 0, 'support reserve for incoming tracks and the escort'
    if fighters:
        return min(fighters)[1] + 1, 'closing fighter'
    return 0, 'no eligible track'


def decide(own_name, t, friends, escort_p, enemies, own_mws, strikers, intervenes, guard, assigned, assigned_index,
           turn_table, evasion_turn_table, pitch_table, interval_table, threshold_table, max_enemy, is_escort_track):
    """戻り値 dict(role, turn, pitch, target, shotInterval, shotThreshold, reasons…)。
    turn：('keep', None)＝G2Hの規則の値を保つ／('bearing', 方位rad、自チーム座標)＝adapterが機体基準の表へ変換／('index', 番号)＝そのまま。
    pitch・target・shotInterval・shotThreshold：番号、または None（G2Hの値を保つ）。
    friends：[(name, p, v, ammo), ...]（自チーム座標、自機を含む生存機）。escort_p：自軍護衛の位置。enemies：[(p, v), ...]（航跡一覧の順）。
    own_mws：自機のミサイル警報（Noneは不明）。strikers：S1の突破役の名前の並び（Noneは役割なし）。intervenes：S1が自機の turn を決めたか。
    guard：L1の守り役の名前（Noneは無し）。assigned：D2の担当か（Noneは不明）。assigned_index：担当の航跡の番号（0始まり）。"""
    if strikers is None:
        raise ValueError('no S1 roles')
    names = [str(f[0]) for f in friends]
    if names.count(own_name) != 1 or len(set(names)) != len(names):
        raise ValueError('own fighter not unique in the friendly list')
    for name, p, v, ammo in friends:
        if isinstance(ammo, bool) or int(ammo) != ammo or ammo < 0:
            raise ValueError('invalid ammunition value')
        if len(p) != 3 or len(v) != 3 or not _finite((*p, *v)):
            raise ValueError('non-finite friendly motion')
    if len(escort_p) != 3 or not _finite(escort_p):
        raise ValueError('non-finite escort position')
    if isinstance(max_enemy, bool) or int(max_enemy) != max_enemy or max_enemy < 1:
        raise ValueError('maxEnemyNum must be a positive integer')
    me = next(f for f in friends if f[0] == own_name)
    own_p, own_v, own_ammo = me[1], me[2], int(me[3])
    altitude = -float(own_p[2])
    is_striker = own_name in strikers
    roles = stations(friends, strikers, guard, escort_p)
    if is_striker:
        role = 'striker'
    elif guard == own_name:
        role = 'guard'
    else:
        role = roles.get(own_name, ('unassigned', None, None))[0]
    out = dict(role=role, assigned=bool(assigned) if assigned is not None else None)

    # ---- 射撃 ----
    target, why = choose_target(own_name, own_p, own_v, own_ammo, is_striker, bool(assigned) and not is_striker,
                                assigned_index, enemies, max_enemy, escort_p, is_escort_track)
    if target >= 1:
        p, v = enemies[target - 1]
        escort_target = is_escort_track(tuple(float(x) for x in p), tuple(float(x) for x in v))
    else:
        escort_target = False
    out.update(target=target, target_reason=why,
               shotInterval=nearest_index(interval_table, ESCORT_SHOT_INTERVAL_S if escort_target else FIGHTER_SHOT_INTERVAL_S),
               shotThreshold=nearest_index(threshold_table, SHOT_THRESHOLD))

    # ---- 機動 ----
    if own_mws is None:
        out.update(turn=('keep', None), turn_reason='unknown own MWS', pitch=None, pitch_reason='unknown own MWS')
        return out
    if own_mws:
        out.update(turn=('index', nearest_index(evasion_turn_table, EVADE_OFFSET_RAD)), turn_reason='evade: away from the missiles',
                   pitch=exact_index(pitch_table, math.radians(EVADE_PITCH_DEG)), pitch_reason='evade: level')
        if out['pitch'] is None:
            out['pitch_reason'] = 'evade: no unique level entry'
        return out
    hold, hold_kind = HOLD_ALTITUDE_M, 'hold 12000 m'
    if is_striker:
        out.update(turn=('keep', None), turn_reason='S1 intercept' if intervenes else 'striker without S1 bearing (kept)')
    elif assigned:
        out.update(turn=('keep', None), turn_reason='D2 lead')
        if guard != own_name and assigned_index is not None and 0 <= assigned_index < len(enemies):
            track_alt = -float(enemies[assigned_index][0][2])
            if math.isfinite(track_alt):
                hold, hold_kind = min(ASSIGNED_ALT_MAX_M, max(ASSIGNED_ALT_MIN_M, track_alt)), 'hold the assigned track altitude'
    elif role == 'guard':
        s = (float(escort_p[0]) + GUARD_STATION_AHEAD_M, float(escort_p[1]))
        out.update(turn=('bearing', math.atan2(s[1] - float(own_p[1]), s[0] - float(own_p[0]))), turn_reason='guard station',
                   station=list(s))
    elif role in ('wingman', 'screen', 'picket'):
        _, s, striker = roles[own_name]
        if role == 'wingman' and horizontal(own_p, s) <= WING_JOIN_M and math.hypot(float(striker[2][0]), float(striker[2][1])) > 1e-9:
            out.update(turn=('bearing', math.atan2(float(striker[2][1]), float(striker[2][0]))), turn_reason='wingman: striker heading', station=list(s))
        elif horizontal(own_p, s) > 1e-9:
            out.update(turn=('bearing', math.atan2(s[1] - float(own_p[1]), s[0] - float(own_p[0]))), turn_reason=role + ' station', station=list(s))
        else:
            out.update(turn=('bearing', 0.0), turn_reason=role + ': at the station, face the enemy side', station=list(s))
    else:
        out.update(turn=('keep', None), turn_reason='no role (kept)')
    command = pitch_command_deg(hold, altitude)
    index = None if command is None else exact_index(pitch_table, math.radians(command))
    out.update(pitch=index, pitch_reason=hold_kind if index is not None else 'no unique pitch entry', hold_altitude=hold,
               command_deg=command)
    return out
