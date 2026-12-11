"""W2のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「支援機の target を 0 にする差し替え（W2）が設計どおりにだけ起き、その前の土台D2（担当2機・W1の弾温存、N1の記録なし）もD2の規則どおり」かを再計算で確かめる。

行の形は D2 と同じ（verify_reference.py・w1_verify.py の説明）。W2で増えるのは decision['w2']=dict(applied, nn_target, applied_target, ammo, escort_track, incoming_track, reason) だけ。
- nn_target は土台（S1・D2・W1）の後の target。W1の記録の applied_target と一致しなければならない。
- applied_action['target'] は、W2の記録の applied_target と一致しなければならない（W2が掛からない行は土台のまま）。
- D2の担当の有無は、記録した decision['p1']（D2の判定の記録）の applied から取る。その記録自体は土台の検査（w1_verify→verify_reference）が合法入力から再計算して確かめる。
- 土台D2の検査（n1_verify.check_match(·,'D2')）は、target を W2 の前の値へ戻した行に対して行う。
相手護衛の識別の閾値（w1_verify.near_escort_boundary）と、侵入航跡の閾値（x=0・接近速度150m/s）の丸め範囲（相対1e-9）の行だけ、
参照との食い違いを「境界」として受け入れる。境界でない食い違いは違反。
補助集計（判定に使わない）：D2の担当行の数と、そのうち担当機の残弾が0の行の数。"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'w2_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('w2_reference.py must sit next to w2_verify.py or in helpers/')
import w2_reference as w2
import d2_reference as d2
import n1_verify
import verify_reference as vr
from w1_verify import near_escort_boundary
from s1_reference import is_escort_track

Violation = vr.Violation
_need = vr._need
_near = vr._near
W2_KEYS = ('w2_records', 'w2_applied', 'w2_under_own_MWS', 'w2_escort_kept', 'w2_incoming_kept', 'w2_assigned_kept', 'w2_unknown_assignment',
           'support_low_ammo_rows', 'w2_invalid', 'w2_boundary', 'assigned_rows', 'assigned_zero_ammo_rows')


def near_incoming_boundary(p, v, escort_p):
    """侵入航跡の判定（x<0、接近速度>150m/s）が丸め誤差の範囲で同点になりうる航跡か。"""
    dx, dy = float(escort_p[0]) - float(p[0]), float(escort_p[1]) - float(p[1])
    d = math.hypot(dx, dy)
    if d <= 0.0:
        return True
    closing = (float(v[0]) * dx + float(v[1]) * dy) / d
    return _near(float(p[0]), d2.OWN_HALF_X_MAX_M) or _near(closing, d2.CLOSING_MIN_MPS)


def check_match(rows, arm):
    """1試合ぶんの行を検査する。arm は 'D2'（土台：W2の記録が無く target は土台のまま）か 'W2'。違反があれば Violation。
    戻り値は土台D2の集計（n1_verify.check_match(·,'D2')）にW2の集計を足したもの。"""
    if arm not in ('D2', 'W2'):
        raise ValueError(arm)
    rows = list(rows)
    out = dict.fromkeys(W2_KEYS, 0)
    base_rows = []
    for row in rows:
        inp, applied, decision = row['input'], row['applied_action'], row['decision']
        own = inp['own']
        mine = [f for f in inp['friends'] if f['name'] == own]
        _need(len(mine) == 1, 'own fighter not unique in the friendly list', row)
        ammo = mine[0]['ammo']
        p1 = decision.get('p1')
        _need(p1 is not None, 'missing p1 record', row)
        if p1['applied']:
            out['assigned_rows'] += 1
            out['assigned_zero_ammo_rows'] += ammo == 0
        record = decision.get('w2')
        if arm == 'D2':
            _need(record is None, 'w2 record in the D2 baseline', row)
            base_rows.append(row)
            continue
        _need(record is not None, 'missing w2 record', row)
        w1 = decision.get('w1')
        _need(w1 is not None, 'missing w1 record under W2', row)
        out['w2_records'] += 1
        before = w1['applied_target']
        _need(record['nn_target'] == before, 'w2 record does not hold the target after W1', row)
        _need(applied['target'] == record['applied_target'], 'applied target differs from the w2 record', row)
        strikers = decision.get('strikers')
        if str(record['reason']).startswith('invalid'):
            out['w2_invalid'] += 1
            _need(not record['applied'] and record['applied_target'] == before, 'invalid W2 evaluation must keep the base target', row)
        else:
            assigned = None if str(p1.get('reason')).startswith('invalid') else bool(p1['applied'])
            escort_p = inp['escort']['p']
            expected = w2.decide(own, before, strikers, assigned, ammo, inp['enemies'], vr.MAX_ENEMY, escort_p, is_escort_track, d2.incoming)
            got = {k: record[k] for k in ('applied', 'applied_target', 'ammo', 'escort_track', 'incoming_track', 'reason')}
            if got != expected:
                k = before - 1
                boundary = 0 <= k < len(inp['enemies']) and (near_escort_boundary(*inp['enemies'][k]) or near_incoming_boundary(*inp['enemies'][k], escort_p))
                _need(boundary, 'W2 record differs from the pure reference: %r vs %r' % (record, expected), row)
                out['w2_boundary'] += 1
            if record['applied']:
                k = before - 1
                _need(strikers is not None and own not in strikers and not p1['applied'] and ammo <= w2.RESERVE, 'hold fire outside a low-ammunition unassigned support fighter', row)
                _need(0 <= k < min(len(inp['enemies']), vr.MAX_ENEMY) and record['applied_target'] == 0, 'hold fire must set target 0 for a listed track', row)
                p, v = inp['enemies'][k]
                _need(not is_escort_track(p, v) or near_escort_boundary(p, v), 'hold fire on an escort track', row)
                _need(not d2.incoming(p, v, escort_p) or near_incoming_boundary(p, v, escort_p), 'hold fire on an incoming track', row)
                out['w2_applied'] += 1
                out['w2_under_own_MWS'] += bool(inp.get('own_mws'))
            else:
                _need(record['applied_target'] == before, 'target changed without W2', row)
            out['w2_escort_kept'] += record['reason'] == 'escort track'
            out['w2_incoming_kept'] += record['reason'] == 'incoming track'
            out['w2_assigned_kept'] += record['reason'] == 'D2 assigned'
            out['w2_unknown_assignment'] += record['reason'] == 'unknown D2 assignment'
            out['support_low_ammo_rows'] += strikers is not None and own not in strikers and ammo <= w2.RESERVE
        # 土台D2の検査は、W2の前の target に戻した行で行う
        base_rows.append(dict(row, applied_action=dict(applied, target=record['nn_target'])))
    return dict(n1_verify.check_match(base_rows, 'D2'), **out)
