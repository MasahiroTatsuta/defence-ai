"""HR（速攻型を見たら、突破役を高く・遠くから）の純粋な判定。mathのみ。設計: experiments/2026-12-11_lcr-design/design.md 1章。
HG の引き金（hg_reference.step、機体〈Agent〉ごとの状態）が働いていて、その時刻が DEADLINE_S（240秒）以下の機体を「gate」と呼ぶ。
gate の行だけ、S3 の突破役の2つの規則（experiments/2026-12-01_s3-design）を当てる。
 (a) S1 が介入している突破役（STRIKE・SEARCH）の pitch を、高度12,000m保持の指令にする（s3_reference.decide_hold、S3(a) と同じ）。
 (b) 相手護衛と識別できる航跡を狙う target の距離の上限を、自機の高度が HIGH_ALTITUDE_M 以上なら HIGH_RANGE_M、未満なら E2 の上限（30km）にする
     （判定は s3_reference.decide_escort、上限だけをここで決める）。突破役・支援機・守り役のどれにも当てる（S3(b) と同じ）。
gate でない機体・行は LCH と同じ（(a) は当てず、(b) の上限は E2 の30km）。
入力は、この行の HG の引き金の記録（adapter の decision['hg']）と自機の高度だけ。
LCD（experiments/2026-12-13_lcd-design）：(a) を、この機体の引き金の時刻＋CLIMB_DELAY_S（60秒）以降の行（ちょうどを含む）だけに当てる（climb_ready）。
それより前の gate の行では、(a) が当たるはずの突破役の行でも pitch を変えない（相手の高い突破役がすれ違う間は上がらない）。(b) は変えない。"""
import math

DEADLINE_S = 240.0         # 引き金の時刻がこれ以下（ちょうどを含む）の機体だけ gate
HIGH_ALTITUDE_M = 10000.0  # (b) 自機の高度がこれ以上（ちょうどを含む）なら上限を HIGH_RANGE_M に（s3_reference.HIGH_ALTITUDE_M と同じ値）
HIGH_RANGE_M = 60000.0     # (b) 高い自機の上限（s3_reference.HIGH_RANGE_M と同じ値）
CLIMB_DELAY_S = 60.0       # LCD：(a) は引き金の時刻＋これ以降の行だけ（ちょうどを含む）
GATE_FIELDS = ('gated', 'trigger_time', 'deadline', 'reason')


def gate(hg_record, deadline_s=DEADLINE_S):
    """この行の gate。hg_record：dict(active, trigger_time, ...)（hg_reference.step の記録、または評価に失敗した行の記録）。
    戻り値 dict(gated, trigger_time, deadline, reason)。記録の形が正しくなければ ValueError（呼び出し側は gate でない扱いにする）。"""
    if isinstance(deadline_s, bool) or not isinstance(deadline_s, (int, float)) or not math.isfinite(deadline_s):
        raise ValueError('invalid deadline')
    if not isinstance(hg_record, dict):
        raise ValueError('no raid trigger record')
    active = hg_record.get('active')
    trigger_time = hg_record.get('trigger_time')
    if not isinstance(active, bool):
        raise ValueError('raid trigger active flag must be a bool')
    if trigger_time is not None:
        if isinstance(trigger_time, bool) or not isinstance(trigger_time, (int, float)) or not math.isfinite(trigger_time):
            raise ValueError('non-finite raid trigger time')
        trigger_time = float(trigger_time)
    if active != (trigger_time is not None):
        raise ValueError('raid trigger active flag differs from its time')
    if trigger_time is None:
        return dict(gated=False, trigger_time=None, deadline=float(deadline_s), reason='trigger not active')
    if not trigger_time <= deadline_s:
        return dict(gated=False, trigger_time=trigger_time, deadline=float(deadline_s), reason='trigger after the deadline')
    return dict(gated=True, trigger_time=trigger_time, deadline=float(deadline_s), reason='trigger by the deadline')


def escort_limit(gated, altitude_m, base_range_m):
    """(b) の上限（m）。gated：この行の gate。altitude_m：自機の高度。base_range_m：E2 の上限（arm の ESCORT_RANGE_M）。
    gate でなければ base_range_m。gate で高度が非有限なら ValueError。"""
    if isinstance(base_range_m, bool) or not isinstance(base_range_m, (int, float)) or not math.isfinite(base_range_m) or base_range_m <= 0:
        raise ValueError('invalid base range')
    if gated is not True:
        return float(base_range_m)
    if isinstance(altitude_m, bool) or not isinstance(altitude_m, (int, float)) or not math.isfinite(altitude_m):
        raise ValueError('non-finite own altitude')
    return HIGH_RANGE_M if altitude_m >= HIGH_ALTITUDE_M else float(base_range_m)


def climb_ready(gate_record, t, delay_s=CLIMB_DELAY_S):
    """LCD の (a) をこの行で当ててよいか。gate_record：この行の gate（gate() の戻り値で gated が True のもの）。t：この行の経過時刻（秒）。
    t が引き金の時刻＋delay_s 以上（ちょうどを含む）なら True。gate でない記録・非有限の値なら ValueError（呼び出し側は (a) を当てない）。"""
    if isinstance(delay_s, bool) or not isinstance(delay_s, (int, float)) or not math.isfinite(delay_s) or delay_s < 0:
        raise ValueError('invalid climb delay')
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not math.isfinite(t):
        raise ValueError('non-finite elapsed time')
    if not isinstance(gate_record, dict) or gate_record.get('gated') is not True:
        raise ValueError('climb delay outside the gate')
    trigger_time = gate_record.get('trigger_time')
    if isinstance(trigger_time, bool) or not isinstance(trigger_time, (int, float)) or not math.isfinite(trigger_time):
        raise ValueError('non-finite raid trigger time')
    return float(t) >= float(trigger_time) + float(delay_s)
