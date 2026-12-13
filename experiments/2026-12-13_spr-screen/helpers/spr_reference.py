"""SPR（突破役を最初から高く速く、高く速い相手を避けて相手護衛へ向ける）の純粋な判定。mathのみ。
設計: experiments/2026-12-13_spr-design/design.md。
- 働く行（phase）：HR の gate の行（速攻型の相手を見た機体。引き金240秒以内）は 'race'。gate でない行は、経過時刻が DECIDE_S 未満なら 'early'。ほかは働かない。
- 突破役：S1 の順位の上から STRIKERS 機（s1_reference.StrikerSwitch(STRIKERS) の判断で、S1 が介入している行＝STRIKE・SEARCH だけ）。
- turn：S1 の会合点の方位に、避ける角度（choose_offset）を足す。
- pitch：高度12,000mの保持（s3_reference.decide_hold）。'race' で HR の上昇の遅れの間は、HIGH_M 以上の機体だけ保持する（低い機体は遅れを守る）。
入力は自チーム座標の合法の観測（自機の位置・速度、航跡の位置・速度）と経過時刻だけ。IRSTの元の順序・内部オブジェクトは使わない。"""
import math

DECIDE_S = 200.0            # gate でない行は、この時刻（ちょうどを含まない）より前だけ働く
STRIKERS = 2                # SPR の突破役の数（S1 の順位の上から）
HIGH_M = 10000.0            # 'race' の上昇の遅れの間でも、この高度以上（ちょうどを含む）なら保持する
THREAT_ALT_M = 10500.0      # 避ける航跡：高度の下限（ちょうどを含む。HG の高い速い航跡と同じ）
THREAT_SPEED_MPS = 400.0    # 避ける航跡：速さ（3成分）の下限（ちょうどを含む。HG と同じ）
THREAT_RANGE_M = 100000.0   # 避ける航跡：自機からの3次元距離の上限（ちょうどを含む）
HORIZON_S = 90.0            # 最接近の時刻の上限（秒）
CPA_M = 30000.0             # 最接近の水平距離をこれ以上（ちょうどを含む）にしたい
PRESS_M = 70000.0           # S1 の目標点までの水平距離がこれ以下（ちょうどを含む）なら避けない（押し込む）
MAGNITUDES_DEG = (0.0, 15.0, 30.0, 45.0)   # 避ける角度の大きさ（小さい順）
MIN_SPEED_MPS = 300.0       # 自機の水平の速さの下限（S1 の会合点と同じ）
TIE_M = 1.0                 # 最接近の距離の差がこれ以下（ちょうどを含む）なら同点（計算の丸めで左右が入れ替わらないように）
FIELDS = ('offset_deg', 'min_cpa', 'cpa_by_offset', 'reason')


def _finite(values):
    return all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(float(x)) for x in values)


def active_phase(t, gated):
    """'race'・'early'・None。t：経過時刻（秒）。gated：HR の gate（True のときだけ gate）。"""
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not math.isfinite(t):
        raise ValueError('non-finite elapsed time')
    if gated is True:
        return 'race'
    if t < DECIDE_S:
        return 'early'
    return None


def threat_tracks(own_p, enemies, is_escort):
    """避ける航跡：相手護衛と識別されない航跡で、高度 THREAT_ALT_M 以上・速さ THREAT_SPEED_MPS 以上・3次元距離 THREAT_RANGE_M 以内。
    値が有限でない航跡は数えない。並びは入力の順（結果は順に依らない）。"""
    if len(own_p) != 3 or not _finite(own_p):
        raise ValueError('invalid own position')
    out = []
    for p, v in enemies:
        if len(p) != 3 or len(v) != 3:
            raise ValueError('non-3D track')
        if not _finite(p) or not _finite(v):
            continue
        if is_escort(p, v):
            continue
        altitude = -float(p[2])
        speed = math.sqrt(sum(float(x) * float(x) for x in v))
        if altitude >= THREAT_ALT_M and speed >= THREAT_SPEED_MPS and math.dist(own_p, p) <= THREAT_RANGE_M:
            out.append((tuple(float(x) for x in p), tuple(float(x) for x in v)))
    return out


def cpa_distance(own_p, own_vh, p, v):
    """自機が水平速度 own_vh で、航跡（p, v）がそのまま進むときの、0〜HORIZON_S 秒の最接近の水平距離。"""
    rx, ry = p[0] - own_p[0], p[1] - own_p[1]
    vx, vy = v[0] - own_vh[0], v[1] - own_vh[1]
    vv = vx * vx + vy * vy
    tau = 0.0 if vv <= 1e-9 else max(0.0, min(HORIZON_S, -(rx * vx + ry * vy) / vv))
    return math.hypot(rx + vx * tau, ry + vy * tau)


def choose_offset(own_p, own_v, bearing, target_distance, threats):
    """S1 の方位 bearing（自チーム座標のラジアン）に足す角度（度）。戻り値 dict(offset_deg, min_cpa, cpa_by_offset, reason)。
    - 目標点まで PRESS_M 以内：0（'press'）。避ける航跡が無い：0（'no threat'）。
    - 大きさ 0・15・30・45 の順に、＋と−のうち最接近の距離（航跡すべての最小）が大きい側（差が TIE_M 以内なら同点で＋）を候補にし、
      それが CPA_M 以上なら採る（0 なら 'clear'、ほかは 'avoid'）。どれも届かなければ、最接近の距離が最大の角度（差が TIE_M 以内なら同点で、
      大きさの小さいほう、さらに同じなら＋）（'best effort'）。
    cpa_by_offset：[(角度, 最小の最接近距離), ...]（0, +15, -15, +30, -30, +45, -45 の順）。"""
    for x in (bearing, target_distance):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
            raise ValueError('non-finite bearing or distance')
    if len(own_v) != 3 or not _finite(own_v):
        raise ValueError('invalid own velocity')
    if target_distance <= PRESS_M:
        return dict(offset_deg=0.0, min_cpa=None, cpa_by_offset=None, reason='press')
    if not threats:
        return dict(offset_deg=0.0, min_cpa=None, cpa_by_offset=None, reason='no threat')
    speed = max(math.hypot(own_v[0], own_v[1]), MIN_SPEED_MPS)
    scores = []
    for magnitude in MAGNITUDES_DEG:
        for sign in ((1.0,) if magnitude == 0.0 else (1.0, -1.0)):
            offset = sign * magnitude
            b = bearing + math.radians(offset)
            u = (speed * math.cos(b), speed * math.sin(b))
            scores.append((offset, min(cpa_distance(own_p, u, p, v) for p, v in threats)))
    for magnitude in MAGNITUDES_DEG:
        side = [s for s in scores if abs(s[0]) == magnitude]
        top = max(s[1] for s in side)
        best = max((s for s in side if s[1] >= top - TIE_M), key=lambda s: s[0])
        if best[1] >= CPA_M:
            return dict(offset_deg=best[0], min_cpa=best[1], cpa_by_offset=[list(s) for s in scores], reason='clear' if magnitude == 0.0 else 'avoid')
    top = max(s[1] for s in scores)
    best = min((s for s in scores if s[1] >= top - TIE_M), key=lambda s: (abs(s[0]), -s[0]))
    return dict(offset_deg=best[0], min_cpa=best[1], cpa_by_offset=[list(s) for s in scores], reason='best effort')
