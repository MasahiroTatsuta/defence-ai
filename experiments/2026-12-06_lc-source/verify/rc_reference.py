"""RC（低い相手戦闘機への遠い射撃の禁止）の純粋な判定。mathのみ。設計: experiments/2026-12-06_rc-design/design.md 1章。
deploy の行で、ほかの規則の後の target が相手護衛と識別できない航跡を指し、その航跡の高度（自チーム座標の −z）が ALT_MAX_M 未満で、
選んだ射撃閾値（shotThresholdTable の値＝射撃してよい RNorm の上限）が CAP より大きいなら、射撃閾値の番号を CAP の番号にする。
突破役・支援機・守り役のどれにも当てる。target・turn・pitch・射撃間隔は変えない。護衛の識別（s1_reference.is_escort_track）は呼び出し側から受け取る。
入力は target 行動、射撃閾値の行動、航跡の位置・速度（Agentの航跡一覧と同じ順、自チーム座標）、maxEnemyNum、shotThresholdTable の値だけ。"""
import math

CAP = 0.3             # 射撃閾値（RNorm）の上限。これより大きい値を選んだ行だけ、この値にする
ALT_MAX_M = 8000.0    # 標的の航跡の高度がこれ未満なら上限を当てる（ちょうど8,000mは当てない）
TABLE_TOLERANCE = 1e-9


def cap_index(table):
    """shotThresholdTable の中で CAP と一致する番号。一意に無ければ例外（呼び出し側は invalid として行動を変えない）。"""
    values = [float(x) for x in table]
    if not values or not all(math.isfinite(v) for v in values):
        raise ValueError('shotThresholdTable must be finite and non-empty')
    hits = [i for i, v in enumerate(values) if abs(v - CAP) <= TABLE_TOLERANCE]
    if len(hits) != 1:
        raise ValueError('shotThresholdTable must hold the cap exactly once')
    return hits[0]


def decide(target, threshold, enemies, max_enemy, table, is_escort_track):
    """戻り値 dict(applied, applied_threshold, altitude, escort_track, reason)。applied のときは射撃閾値の番号を applied_threshold にする。
    target：ほかの規則の後の target 行動（0は撃たない、k>=1は航跡一覧のk-1番）。threshold：射撃閾値の行動（shotThresholdTable の番号）。
    enemies：[(p, v), ...]（Agentの航跡一覧と同じ順、自チーム座標）。max_enemy：target行動で指定できる航跡の数（maxEnemyNum）。
    table：shotThresholdTable の値。is_escort_track：(p, v) -> bool。"""
    if isinstance(target, bool) or int(target) != target or target < 0:
        raise ValueError('target action must be a non-negative integer')
    target = int(target)
    values = [float(x) for x in table]
    if isinstance(threshold, bool) or int(threshold) != threshold or not 0 <= threshold < len(values):
        raise ValueError('shot threshold action outside the table')
    threshold = int(threshold)
    if isinstance(max_enemy, bool) or int(max_enemy) != max_enemy or max_enemy < 1:
        raise ValueError('maxEnemyNum must be a positive integer')
    cap = cap_index(values)
    keep = lambda reason, altitude=None, escort=None: dict(applied=False, applied_threshold=threshold, altitude=altitude, escort_track=escort, reason=reason)
    if target == 0:
        return keep('no target')
    if target > min(len(enemies), int(max_enemy)):
        return keep('target outside the track list')
    p, v = enemies[target - 1]
    if len(p) != 3 or len(v) != 3:
        raise ValueError('non-3D track')
    if not all(math.isfinite(float(x)) for x in (*p, *v)):
        return keep('non-finite target track')
    p = tuple(float(x) for x in p); v = tuple(float(x) for x in v)
    altitude = -p[2]
    if is_escort_track(p, v):
        return keep('escort track', altitude, True)
    if not altitude < ALT_MAX_M:
        return keep('high target', altitude, False)
    if not values[threshold] > CAP + TABLE_TOLERANCE:
        return keep('threshold within the cap', altitude, False)
    return dict(applied=True, applied_threshold=cap, altitude=altitude, escort_track=False, reason='cap the shot threshold on a low fighter track')
