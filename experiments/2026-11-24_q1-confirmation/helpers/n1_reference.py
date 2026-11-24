"""N1（支援機の高度保持）の純粋な判定。stdlibのみ。設計: experiments/2026-11-22_n1-design/design.md 1章。
S1の突破役でない自軍戦闘機（支援機）は、自機のミサイル警報が鳴っていない間、pitch を「高度 HOLD_ALTITUDE_M を保つ」指令にする。
指令の区切り・角度は S2（experiments/2026-11-16_s2-source/helpers/s2_reference.py の pitch_command_deg / pitch_index）と同じ値。
turn・target・射撃設定は変えない。入力は自機の高度（自チーム座標の自機位置の −z）、pitchTable の数値、S1の役割、自機MWSの有無だけ。"""
import math

HOLD_ALTITUDE_M = 9000.0   # 目標高度（S2の9km腕と同じ）
BAND_SMALL_M = 250.0       # |目標−高度| がこれ以下なら水平（0°）
BAND_LARGE_M = 1500.0      # これを超えたら ±10°、間は ±5°
PITCH_SMALL_DEG = 5.0
PITCH_LARGE_DEG = 10.0
TABLE_TOLERANCE = 1e-9


def pitch_command_deg(altitude_m):
    """目標ピッチ角（度、上昇が正）。e＝目標高度−高度。高度が非有限ならNone。"""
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


def decide(own_name, nn_pitch, strikers, own_mws, altitude_m, pitch_table_rad):
    """戻り値 dict(applied, applied_pitch, command_deg, reason)。applied のときだけ pitch を applied_pitch にする。
    nn_pitch：土台（S1・D2・W1）の後の pitch 行動の番号（土台は pitch を変えないのでNNの値）。strikers：S1の突破役の名前の並び（Noneは役割なし）。
    own_mws：自機のミサイル警報（Noneは不明）。altitude_m：自機の高度。pitch_table_rad：Agentの pitchTable の値。"""
    if isinstance(nn_pitch, bool) or int(nn_pitch) != nn_pitch:
        raise ValueError('pitch action must be an integer')
    nn_pitch = int(nn_pitch)
    if not 0 <= nn_pitch < len(pitch_table_rad):
        raise ValueError('pitch action outside the pitch table')
    keep = lambda reason, command=None: dict(applied=False, applied_pitch=nn_pitch, command_deg=command, reason=reason)
    if strikers is None:
        return keep('no S1 roles')
    if own_name in strikers:
        return keep('striker')
    if own_mws is None:
        return keep('unknown own MWS')
    if own_mws:
        return keep('own MWS')
    command = pitch_command_deg(altitude_m)
    if command is None:
        return keep('non-finite altitude')
    index = pitch_index(pitch_table_rad, altitude_m)
    if index is None:
        return keep('no unique pitch table entry', command)
    return dict(applied=True, applied_pitch=index, command_deg=command, reason='altitude_hold')
