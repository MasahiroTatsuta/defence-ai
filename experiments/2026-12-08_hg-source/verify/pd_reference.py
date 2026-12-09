"""PD（撃ったら背を向ける：発射後のドラッグ）の純粋な判定。stdlibのみ。設計: experiments/2026-12-06_pd-design/design.md 1章。
支援機（S1の突破役でない機体）が、自機の撃った誘導弾のうち、生きていて飛翔時間が WINDOW_S 以下のものを持ち、
ほかの規則（S1・P1/D2・L1/L2）がこの行の turn を変えておらず、自機MWSが無いなら、turn を、いちばん新しい弾（飛翔時間が最小）の
推定目標から真後ろへ離れる水平方位へ向ける（方位を返す。機体基準への変換と turn 表の選択は adapter で、P1・L1と同じ nearest_turn）。
target・pitch・射撃設定は変えない。
入力は自機の合法観測だけ：自機の位置（自チーム座標）、自機が撃った誘導弾の飛翔時間と推定目標の位置（R0のAgentがNNの入力に使う
friend_missile と同じ値：manager の時刻−launchedT、Track3D(target) を local CRS へ移し現在時刻へ外挿した位置を自チーム座標へ）、
S1の役割、ほかの規則の介入の有無、自機MWS。相手の航跡・内部オブジェクト・IRSTの元の順序は使わない。
根拠：experiments/2026-12-05_guidance-mining/result.md（NNの乱択の自然実験。発射後9秒以内に背を向けた支援機は、
機首に目標を保った支援機より60秒以内の撃墜が約0.17〜0.23少なく、その弾の命中は約0.03〜0.07低い）。"""
import math

WINDOW_S = 15.0   # 発射からこの秒数以下（ちょうどを含む）の、生きている自機の弾があれば背を向ける


def _finite(values):
    return all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(float(x)) for x in values)


def latest(missiles):
    """飛翔時間が WINDOW_S 以下の弾のうち、いちばん新しいもの (flight_time, target_p)。無ければ None。
    missiles：[(flight_time_s, target_p), ...]（自機の撃った、生きている誘導弾。target_p は自チーム座標の3要素）。
    同じ飛翔時間なら推定目標の位置の辞書順で小さいほう（決まった1つを選ぶため）。不正な値は ValueError。"""
    recent = []
    for item in missiles:
        if len(item) != 2:
            raise ValueError('own missile must be (flight_time, target_p)')
        ft, tp = item
        if not _finite([ft]) or ft < 0:
            raise ValueError('invalid own missile flight time')
        if len(tp) != 3 or not _finite(tp):
            raise ValueError('invalid own missile target position')
        if float(ft) <= WINDOW_S:
            recent.append((float(ft), tuple(float(x) for x in tp)))
    return min(recent) if recent else None


def decide(own_name, own_p, missiles, strikers, turn_changed, own_mws):
    """戻り値 dict(applied, flight_time, target_p, bearing, reason)。applied のときは turn を bearing（自チーム座標の水平方位）へ向ける。
    own_name：自機の名前。own_p：自機の位置（自チーム座標）。missiles：latest と同じ。
    strikers：S1の突破役の名前の並び（Noneは役割なし）。turn_changed：ほかの規則がこの行の turn を変えたか（Noneは不明）。
    own_mws：自機のミサイル警報（Noneは不明）。"""
    keep = lambda reason, ft=None, tp=None: dict(applied=False, flight_time=ft, target_p=None if tp is None else list(tp), bearing=None, reason=reason)
    if strikers is None:
        return keep('no S1 roles')
    if own_name in strikers:
        return keep('striker')
    if len(own_p) != 3 or not _finite(own_p):
        raise ValueError('non-finite own position')
    got = latest(missiles)
    if got is None:
        return keep('no recent own launch')
    ft, tp = got
    if turn_changed is None:
        return keep('unknown other rules', ft, tp)
    if turn_changed:
        return keep('turn set by another rule', ft, tp)
    if own_mws is None:
        return keep('unknown own MWS', ft, tp)
    if own_mws:
        return keep('own MWS', ft, tp)
    dx, dy = tp[0] - float(own_p[0]), tp[1] - float(own_p[1])
    if math.hypot(dx, dy) <= 1e-6:
        return keep('target above own position', ft, tp)
    bearing = math.atan2(-dy, -dx)   # 推定目標から真後ろへ離れる向き
    return dict(applied=True, flight_time=ft, target_p=list(tp), bearing=bearing, reason='drag after own launch')
