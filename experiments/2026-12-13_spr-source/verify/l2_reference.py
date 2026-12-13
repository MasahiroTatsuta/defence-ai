"""L2（試合の時刻が切り替え時刻以降だけ、L1の守りを使う）の純粋な判定。stdlibのみ（mathだけ）。設計: experiments/2026-11-26_l2-design/design.md 1章。
切り替え時刻より前は何も変えない（applied=False、reason='before the switch time'、守り役も計算しない）。
切り替え時刻以降は呼び出し側（adapter・Host検査）が l1_reference.decide をそのまま呼ぶ（L1の規則のbytesは変えない）。入力は試合の経過時刻だけ。"""
import math

SWITCH_TIME_S = 630.0   # 設計の切り替え時刻（s1_arm の GUARD_AFTER_S と同じ値）
BEFORE = 'before the switch time'


def before_switch(t, switch_time):
    """t（試合の経過時刻、秒）が切り替え時刻より前なら True。ちょうどの時刻からL1の守りが働く。"""
    if isinstance(t, bool) or isinstance(switch_time, bool) or not math.isfinite(float(t)) or not math.isfinite(float(switch_time)):
        raise ValueError('non-finite time or switch time')
    return float(t) < float(switch_time)


def keep():
    """切り替え前の記録（l1_reference.decide の戻り値と同じ形）。"""
    return dict(applied=False, guard=None, station=None, distance=None, bearing=None, armed_supports=None, reason=BEFORE)
