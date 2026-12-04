"""S3（高く速い突破役）の純粋な判定。mathのみ。設計: experiments/2026-12-01_s3-design/design.md 1章。
(a) 突破役の高度保持：S1の役割がある行で、自機がS1の突破役で、S1が介入している行（mode が STRIKE か SEARCH）だけ、
    pitch を「高度 HOLD_ALTITUDE_M を保つ」指令の pitchTable の番号にする。区切り・角度は S2・N1 と同じ（±250m で0°、±1500m までは±5°、その外は±10°）。
    pitchTable に一意に無い・高度が非有限なら変えない。turn・target・射撃設定は変えない。
(b) 相手護衛への距離の上限（E1の上限）を自機の高度で決める：高度が HIGH_ALTITUDE_M 以上なら HIGH_RANGE_M、未満なら LOW_RANGE_M（E1と同じ40km）。
    判定の形は e1_reference.decide と同じで、上限だけを引数で受け取る（e1_reference のbytesは変えない）。ちょうど上限は撃てる。
入力は自機の位置（高度は合法観測の自機の行の −z）、S1の役割と介入の有無、行動の番号、航跡の位置・速度、pitchTable の数値だけ。"""
import math

HOLD_ALTITUDE_M = 12000.0   # (a) 突破役の保持高度（S2aと同じ値）
BAND_SMALL_M = 250.0        # |目標−高度| がこれ以下なら水平（0°）
BAND_LARGE_M = 1500.0       # これを超えたら ±10°、間は ±5°
PITCH_SMALL_DEG = 5.0
PITCH_LARGE_DEG = 10.0
TABLE_TOLERANCE = 1e-9
INTERVENING_MODES = ('STRIKE', 'SEARCH')
HIGH_ALTITUDE_M = 10000.0   # (b) この高度以上なら上限を HIGH_RANGE_M にする
HIGH_RANGE_M = 60000.0
LOW_RANGE_M = 40000.0       # E1の HOLD_RANGE_M と同じ値


def pitch_command_deg(altitude_m):
    """目標ピッチ角（度、上昇が正）。e＝保持高度−高度。高度が非有限ならNone。"""
    if isinstance(altitude_m, bool) or not isinstance(altitude_m, (int, float)) or not math.isfinite(altitude_m):
        return None
    e = HOLD_ALTITUDE_M - altitude_m
    if e > BAND_LARGE_M:
        return PITCH_LARGE_DEG
    if e > BAND_SMALL_M:
        return PITCH_SMALL_DEG
    if e >= -BAND_SMALL_M:
        return 0.0
    if e >= -BAND_LARGE_M:
        return -PITCH_SMALL_DEG
    return -PITCH_LARGE_DEG


def pitch_index(pitch_table_rad, altitude_m):
    """pitchTable（ラジアン）の中で指令値と一致する番号。一意に無ければNone（pitchを変えない）。"""
    command = pitch_command_deg(altitude_m)
    if command is None:
        return None
    want = math.radians(command)
    hits = [i for i, value in enumerate(pitch_table_rad) if math.isfinite(value) and abs(value - want) <= TABLE_TOLERANCE]
    return hits[0] if len(hits) == 1 else None


def decide_hold(own_name, nn_pitch, strikers, mode, intervenes, altitude_m, pitch_table_rad):
    """(a)。戻り値 dict(applied, applied_pitch, command_deg, reason)。applied のときだけ pitch を applied_pitch にする。
    nn_pitch：土台の後の pitch 行動の番号（土台は pitch を変えないのでNNの値）。strikers：S1の突破役の名前の並び（Noneは役割なし）。
    mode・intervenes：S1の判断（自機MWS中・不明の行は介入しない）。altitude_m：自機の高度。pitch_table_rad：Agentの pitchTable の値。"""
    if isinstance(nn_pitch, bool) or int(nn_pitch) != nn_pitch:
        raise ValueError('pitch action must be an integer')
    nn_pitch = int(nn_pitch)
    if not 0 <= nn_pitch < len(pitch_table_rad):
        raise ValueError('pitch action outside the pitch table')
    keep = lambda reason, command=None: dict(applied=False, applied_pitch=nn_pitch, command_deg=command, reason=reason)
    if strikers is None:
        return keep('no S1 roles')
    if own_name not in strikers:
        return keep('not a striker')
    if intervenes is not True or mode not in INTERVENING_MODES:
        return keep('S1 not intervening')
    command = pitch_command_deg(altitude_m)
    if command is None:
        return keep('non-finite altitude')
    index = pitch_index(pitch_table_rad, altitude_m)
    if index is None:
        return keep('no unique pitch table entry', command)
    return dict(applied=True, applied_pitch=index, command_deg=command, reason='striker altitude hold')


def escort_range_limit(altitude_m):
    """(b)。自機の高度から決める相手護衛への距離の上限（m）。高度が非有限なら ValueError。"""
    if isinstance(altitude_m, bool) or not isinstance(altitude_m, (int, float)) or not math.isfinite(altitude_m):
        raise ValueError('non-finite own altitude')
    return HIGH_RANGE_M if altitude_m >= HIGH_ALTITUDE_M else LOW_RANGE_M


def decide_escort(nn_target, strikers, own_p, enemies, max_enemy, is_escort_track, limit_m):
    """(b)。e1_reference.decide と同じ判定で、上限 limit_m を引数で受け取る。戻り値 dict(applied, applied_target, range, escort_track, reason)。
    applied のときは target を 0 にする。突破役・支援機の両方。"""
    if isinstance(nn_target, bool) or int(nn_target) != nn_target or nn_target < 0:
        raise ValueError('target action must be a non-negative integer')
    nn_target = int(nn_target)
    if isinstance(max_enemy, bool) or int(max_enemy) != max_enemy or max_enemy < 1:
        raise ValueError('maxEnemyNum must be a positive integer')
    if isinstance(limit_m, bool) or not isinstance(limit_m, (int, float)) or not math.isfinite(limit_m) or limit_m <= 0:
        raise ValueError('invalid range limit')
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
    if not rng > limit_m:
        return keep('escort within range', rng, True)
    return dict(applied=True, applied_target=0, range=rng, escort_track=True, reason='hold fire on a distant escort track')
