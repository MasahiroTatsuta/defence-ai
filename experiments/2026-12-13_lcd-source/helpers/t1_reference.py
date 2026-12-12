"""T1（高い相手機が近い間だけ突破役を降ろす）の純粋な判定。mathのみ。
設計: experiments/2026-12-05_v3-design/design.md 1章（診断: experiments/2026-12-04_s3-weakness-diagnostic/result.md 3章の「F1」。既存のF1〈射撃規律〉と名前が重なるのでT1と呼ぶ）。
S3(a)の高度保持が当たった行（S1の突破役でS1が介入している行。adapter が decision['s3'] の applied で渡す）だけを見る。
自機から見える航跡（合法の観測航跡）のうち、相手護衛と識別できない航跡（s1_reference.is_escort_track が偽）で、
3次元距離が THREAT_RANGE_M 以下かつ高度（−z）が THREAT_ALTITUDE_M 以上のものが1本でもあれば、
pitch を「高度 DESCENT_ALTITUDE_M を保つ」指令の pitchTable の番号にする（e＝目標−高度：＞1,500m→+10°、＞250m→+5°、|e|≤250m→0°、≥−1,500m→−5°、それ未満→−30°）。
条件が無ければS3(a)の指令（12,000m保持）のまま。航跡の位置・速度が非有限なら、その航跡は数えない。
pitchTable に一意に無い・自機の高度が非有限なら変えない。turn・target・射撃設定は変えない。
入力は自機の位置（合法観測の自機の行）、S3(a)の適用の有無、行動の番号、航跡の位置・速度、pitchTable の数値だけ。IRSTの元の順序・内部オブジェクトは使わない。"""
import math

THREAT_RANGE_M = 80000.0      # この3次元距離以内の
THREAT_ALTITUDE_M = 6000.0    # この高度以上の、相手護衛と識別できない航跡を「高い相手機」とみなす
DESCENT_ALTITUDE_M = 6000.0   # 降りる先の保持高度
BAND_SMALL_M = 250.0          # |目標−高度| がこれ以下なら水平（0°）
BAND_LARGE_M = 1500.0         # 上り：これを超えたら +10°、間は +5°。下り：これを超えたら −30°、間は −5°
PITCH_SMALL_DEG = 5.0
PITCH_LARGE_UP_DEG = 10.0
PITCH_LARGE_DOWN_DEG = 30.0
TABLE_TOLERANCE = 1e-9


def _finite(x):
    return not isinstance(x, bool) and isinstance(x, (int, float)) and math.isfinite(x)


def pitch_command_deg(altitude_m):
    """目標ピッチ角（度、上昇が正）。e＝降下の保持高度−高度。高度が非有限ならNone。"""
    if not _finite(altitude_m):
        return None
    e = DESCENT_ALTITUDE_M - altitude_m
    if e > BAND_LARGE_M:
        return PITCH_LARGE_UP_DEG
    if e > BAND_SMALL_M:
        return PITCH_SMALL_DEG
    if e >= -BAND_SMALL_M:
        return 0.0
    if e >= -BAND_LARGE_M:
        return -PITCH_SMALL_DEG
    return -PITCH_LARGE_DOWN_DEG


def pitch_index(pitch_table_rad, altitude_m):
    """pitchTable（ラジアン）の中で指令値と一致する番号。一意に無ければNone（pitchを変えない）。"""
    command = pitch_command_deg(altitude_m)
    if command is None:
        return None
    want = math.radians(command)
    hits = [i for i, value in enumerate(pitch_table_rad) if math.isfinite(value) and abs(value - want) <= TABLE_TOLERANCE]
    return hits[0] if len(hits) == 1 else None


def threats(own_p, enemies, is_escort_track):
    """高い相手機の一覧 [(航跡の番号1始まり, 3次元距離, 高度)]（距離の昇順、同じ距離なら番号順）。
    enemies：[(p, v)]（自チーム座標の3次元位置・速度）。非有限の航跡は数えない。自機の位置が非有限なら ValueError。"""
    if len(own_p) != 3 or not all(_finite(float(x)) for x in own_p):
        raise ValueError('non-finite own position')
    own = tuple(float(x) for x in own_p)
    found = []
    for i, (p, v) in enumerate(enemies, start=1):
        if len(p) != 3 or len(v) != 3:
            raise ValueError('non-3D track')
        if not all(math.isfinite(float(x)) for x in (*p, *v)):
            continue
        p = tuple(float(x) for x in p); v = tuple(float(x) for x in v)
        if is_escort_track(p, v):
            continue
        rng = math.sqrt(sum((p[j] - own[j]) ** 2 for j in range(3)))
        altitude = -p[2]
        if rng <= THREAT_RANGE_M and altitude >= THREAT_ALTITUDE_M:
            found.append((i, rng, altitude))
    return sorted(found, key=lambda x: (x[1], x[0]))


def decide(s3_applied, s3_pitch, own_p, enemies, is_escort_track, pitch_table_rad):
    """戻り値 dict(applied, applied_pitch, threats, nearest_range, nearest_altitude, altitude, command_deg, reason)。
    applied のときだけ pitch を applied_pitch にする（S3(a)の指令と同じ番号になることもある）。
    s3_applied：S3(a)がこの行の pitch を決めたか。s3_pitch：S3(a)の後の pitch 行動の番号。own_p：自機の位置（高度は −z）。"""
    if isinstance(s3_pitch, bool) or int(s3_pitch) != s3_pitch:
        raise ValueError('pitch action must be an integer')
    s3_pitch = int(s3_pitch)
    if not 0 <= s3_pitch < len(pitch_table_rad):
        raise ValueError('pitch action outside the pitch table')
    keep = lambda reason, **extra: dict(dict(applied=False, applied_pitch=s3_pitch, threats=None, nearest_range=None, nearest_altitude=None,
                                             altitude=None, command_deg=None, reason=reason), **extra)
    if s3_applied is not True:
        return keep('S3(a) not applied')
    found = threats(own_p, enemies, is_escort_track)
    altitude = -float(own_p[2])
    if not found:
        return keep('no high threat', threats=0, altitude=altitude)
    nearest = dict(threats=len(found), nearest_range=found[0][1], nearest_altitude=found[0][2], altitude=altitude)
    command = pitch_command_deg(altitude)
    if command is None:
        return keep('non-finite altitude', **nearest)
    index = pitch_index(pitch_table_rad, altitude)
    if index is None:
        return keep('no unique pitch table entry', command_deg=command, **nearest)
    return dict(applied=True, applied_pitch=index, command_deg=command, reason='striker descends under a high threat', **nearest)
