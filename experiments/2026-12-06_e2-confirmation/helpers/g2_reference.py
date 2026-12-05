"""G2H（守り役の高度保持）の純粋な判定。mathのみ。設計: experiments/2026-12-03_g2-design/design.md 1章。
L1の規則の守り役（弾のある支援機のうち自軍護衛＋(40km,0)に最も近い1機。adapter が L1 の判定の記録から渡す）で、自機MWSが無い行だけ、
pitch を「高度 HOLD_ALTITUDE_M を保つ」指令の pitchTable の番号にする。L2の切り替え時刻より前（L1が守り役を決めない行）は変えない。
指令と番号は S3(a)（s3_reference の pitch_command_deg・pitch_index）と同じ（±250m で0°、±1500m までは±5°、その外は±10°）。
pitchTable に一意に無い・高度が非有限なら変えない。turn・target・射撃設定は変えない。
入力は自機の名前、守り役の名前（L1の判定）、自機のミサイル警報、自機の高度（合法観測の自機の行の −z）、行動の番号、pitchTable の数値だけ。"""
import math

HOLD_ALTITUDE_M = 12000.0   # 守り役の保持高度（S3(a)の突破役と同じ値）
BAND_SMALL_M = 250.0        # |目標−高度| がこれ以下なら水平（0°）
BAND_LARGE_M = 1500.0       # これを超えたら ±10°、間は ±5°
PITCH_SMALL_DEG = 5.0
PITCH_LARGE_DEG = 10.0
TABLE_TOLERANCE = 1e-9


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


def decide_hold(own_name, nn_pitch, guard, own_mws, altitude_m, pitch_table_rad):
    """戻り値 dict(applied, applied_pitch, command_deg, reason)。applied のときだけ pitch を applied_pitch にする。
    nn_pitch：土台の後の pitch 行動の番号（S3(a)は突破役だけなので、支援機ではNNの値）。guard：L1の判定の守り役の名前（Noneは守り役なし・切り替え前）。
    own_mws：自機のミサイル警報（Noneは不明）。altitude_m：自機の高度。pitch_table_rad：Agentの pitchTable の値。"""
    if isinstance(nn_pitch, bool) or int(nn_pitch) != nn_pitch:
        raise ValueError('pitch action must be an integer')
    nn_pitch = int(nn_pitch)
    if not 0 <= nn_pitch < len(pitch_table_rad):
        raise ValueError('pitch action outside the pitch table')
    keep = lambda reason, command=None: dict(applied=False, applied_pitch=nn_pitch, command_deg=command, reason=reason)
    if guard is None:
        return keep('no guard')
    if guard != own_name:
        return keep('not the guard')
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
    return dict(applied=True, applied_pitch=index, command_deg=command, reason='guard altitude hold')
