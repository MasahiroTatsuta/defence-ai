"""EVF（自機MWSが作動している間、回避の向きを1秒ごとの control で決め直す）の純粋な参照。mathのみ。
根拠: experiments/2026-12-05_evf-design/design.md 1章（R0の回避の向きは3秒ごとの deploy でしか決まらず、自機MWSが deploy の間に作動すると
最大2秒、回避を始めない。撃墜は自機MWSが deploy に初めて現れてから3〜9秒に集まる）。
R0の deploy の回避の式をそのまま使う：
- 誘導弾を背にする方位（ローカル座標）＝ atan2(−dr[1], −dr[0])。dr＝自機MWSの航跡の方向（ローカル座標の単位ベクトル）の和を3次元のノルムで割ったもの。
- 向ける方位 ＝ 背にする方位 ＋ evasion_turnTable[turn]、ピッチ p ＝ pitchTable[pitch]（no_vertical_maneuver なら0）。
- dstDir ＝ [cos(方位)·cos p, sin(方位)·cos p, −sin p]。
turn・pitch の番号の決め方（直前の deploy が回避していればその番号、していなければ自機MWSが作動した最初の control の行で NN の turn に EV1）は
adapter（s1_adapter.control_evasion）が持つ。方向の和の水平成分がほぼ0・非有限なら None（EVFは当てない。deploy 自体も3次元のノルムが0なら0除算になる）。
入力は自機のMWS航跡の方向・行動の番号・evasion_turnTable・pitchTable の数値だけ。IRSTの元の順序・内部オブジェクトは使わない。"""
import math
DEGENERATE = 1e-12   # 方向の和の水平成分（ev1_reference と同じ閾値）


def _finite(x):
    return not isinstance(x, bool) and isinstance(x, (int, float)) and math.isfinite(x)


def _index(value, table, what):
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value < len(table):
        raise ValueError('%s index outside the table' % what)
    x = table[value]
    if not _finite(x):
        raise ValueError('non-finite %s table entry' % what)
    return float(x)


def away_azimuth(directions):
    """誘導弾を背にする方位（ローカル座標、[−π, π]）。deploy と同じく方向の和を3次元のノルムで割ってから atan2(−y, −x)。
    航跡が無い・方向が3次元でない・非有限なら ValueError、方向の和の水平成分がほぼ0なら None。"""
    if not directions:
        raise ValueError('no own MWS track')
    s = [0.0, 0.0, 0.0]
    for d in directions:
        if len(d) != 3 or not all(_finite(x) for x in d):
            raise ValueError('MWS direction must be a finite 3-vector')
        for i in range(3):
            s[i] += float(d[i])
    if not all(math.isfinite(x) for x in s) or math.hypot(s[0], s[1]) <= DEGENERATE:
        return None
    n = math.sqrt(s[0] * s[0] + s[1] * s[1] + s[2] * s[2])
    return math.atan2(-(s[1] / n), -(s[0] / n))


def evasion_direction(directions, turn, pitch, evasion_table_rad, pitch_table_rad, vertical=True):
    """deploy の回避の式。戻り値 dict(away_azimuth, azimuth, pitch_rad, dst_dir)、方向の和が退化なら None。"""
    offset = _index(turn, evasion_table_rad, 'turn')
    p = _index(pitch, pitch_table_rad, 'pitch') if vertical else 0.0
    az = away_azimuth(directions)
    if az is None:
        return None
    dst = az + offset
    c = math.cos(p)
    return dict(away_azimuth=az, azimuth=dst, pitch_rad=p, dst_dir=[math.cos(dst) * c, math.sin(dst) * c, -math.sin(p)])
