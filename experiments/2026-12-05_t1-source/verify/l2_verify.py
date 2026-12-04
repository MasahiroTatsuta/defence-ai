"""L2のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「守り役の turn を守りの位置へ向ける差し替え（L1の規則）が試合の経過時刻630秒以降だけ・設計どおりにだけ起き、その前の土台Q1
（D2の担当2機・W1・W2・Q1、N1の記録なし）もQ1の規則どおり」かを再計算で確かめる。L1探索の l1_verify.py に時刻の条件を足したもの。
2026-12-03（G2）：切り替え時刻を check_match の引数 switch_time にした（既定はL2の630秒で、S3探索の l2_verify.py と同じ結果。V2の腕S3G・G2の土台は0.0）。

行の形は Q1 と同じ（q1_verify.py の説明）。L2で増えるのは decision['l1']=dict(applied, guard, station, distance, armed_supports, bearing, reason,
nn_turn, applied_turn[, body_relative_bearing]) と decision['l2']=dict(switch_time=630.0, active=t>=630)。
- 630秒より前の行：l1 の記録は l2_reference.keep()（reason='before the switch time'）と同じで、turn は土台のまま。差し替えは違反。
- 630秒以降の行：l1_reference.decide と照合（L1探索と同じ許容・境界）。
- nn_turn は土台（S1・P1/D2）の後の turn。applied_action['turn'] は l1 の記録の applied_turn と一致しなければならない。
- 方位から機体基準への変換と turn 表の選択は s1_check が記録した基底で独立に確かめる（P1と同じ）。
- 土台Q1の検査（q1_verify.check_match(·,'Q1')）は、turn を L2 の前の値へ戻した行に対して行う。
仕組みの確認の値（両腕とも同じ定義で数える。判定に使うのはL2だけ。judge.py の docstring と同じ定義）：
- l2_active：630秒以降の最初のフレームがあり、そのフレームに弾のある支援機がいる（守りが働く試合）。
- l2_closing_km：630秒以降の最初のフレームと、その90秒後以降の最初のフレームの両方に弾のある支援機がいるとき、守りの位置に最も近い
  弾のある支援機までの距離の (前 − 後)（km）。それ以外は None。
- フレームは時刻ごとの最初の行の合法入力（L1探索の station_distances と同じ）。"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'l1_reference.py').exists() and (_place/'l2_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('l1_reference.py and l2_reference.py must sit next to l2_verify.py or in helpers/')
import l1_reference as l1
import l2_reference as l2
import q1_verify
import verify_reference as vr

Violation = vr.Violation
_need = vr._need
_near = vr._near
SWITCH_TIME_S = 630.0
CLOSING_WINDOW_S = 90.0
L2_KEYS = ('l1_records', 'l1_applied', 'l1_same_turn', 'l1_guard_rows', 'l1_within_leash', 'l1_not_guard', 'l1_assigned_guard', 'l1_mws_guard',
           'l1_no_armed', 'l1_guard_launch_rows', 'l1_guard_changes', 'l1_invalid', 'l1_boundary', 'l2_before_rows', 'l2_after_rows', 'l2_applied_before_switch')
assert l2.SWITCH_TIME_S == SWITCH_TIME_S


def _assigned(decision):
    p1 = decision.get('p1')
    if p1 is None or str(p1.get('reason')).startswith('invalid'):
        return None
    return bool(p1['applied'])


def frames(rows):
    """時刻ごとの最初の行の (t, 守りの位置に最も近い弾のある支援機までの距離 m または None)。S1の役割が無い時刻は除く。"""
    seen = set()
    out = []
    for row in rows:
        inp = row['input']
        t = inp['t']
        if t in seen:
            continue
        seen.add(t)
        strikers = row['decision'].get('strikers')
        if strikers is None:
            continue
        _, _, d, n = l1.guard_of([(f['name'], f['p'], f['ammo']) for f in inp['friends']], strikers, inp['escort']['p'])
        out.append((float(t), d if n else None))
    return sorted(out)


def mechanism_values(rows):
    """(l2_active, l2_closing_km, 630秒以降の距離の一覧 m)。"""
    fr = frames(rows)
    first = next((x for x in fr if x[0] >= SWITCH_TIME_S), None)
    active = first is not None and first[1] is not None
    closing = None
    if active:
        later = next((x for x in fr if x[0] >= first[0] + CLOSING_WINDOW_S), None)
        if later is not None and later[1] is not None:
            closing = (first[1] - later[1]) / 1000.0
    return active, closing, [int(round(d)) for t, d in fr if t >= SWITCH_TIME_S and d is not None]


def _boundary(inp, strikers):
    """守り役の比較（守りの位置への距離）とひもの長さが、丸め誤差の範囲で同点になりうる行か。"""
    s = l1.station(inp['escort']['p'])
    ds = sorted(l1.horizontal(f['p'], s) for f in inp['friends'] if f['name'] not in strikers and f['ammo'] >= 1)
    return any(_near(d, l1.LEASH_M) for d in ds) or any(_near(a, b) for a, b in zip(ds, ds[1:]))


def check_match(rows, arm, switch_time=SWITCH_TIME_S):
    """1試合ぶんの行を検査する。arm は 'Q1'（土台：l1・l2の記録が無く turn は土台のまま）か 'L2'。違反があれば Violation。
    戻り値は土台Q1の集計（q1_verify.check_match(·,'Q1')）にL2の集計と仕組みの確認の値を足したもの。"""
    if arm not in ('Q1', 'L2'):
        raise ValueError(arm)
    if isinstance(switch_time, bool) or not isinstance(switch_time, float) or not math.isfinite(switch_time) or switch_time < 0:
        raise ValueError('switch time must be a finite non-negative float')
    rows = list(rows)
    out = dict.fromkeys(L2_KEYS, 0)
    base_rows = []
    last_guard = None
    for row in rows:
        inp, applied, decision = row['input'], row['applied_action'], row['decision']
        own = inp['own']
        record = decision.get('l1')
        if arm == 'Q1':
            _need(record is None and decision.get('l2') is None, 'l1/l2 record in the Q1 baseline', row)
            base_rows.append(row)
            continue
        _need(record is not None, 'missing l1 record', row)
        t = float(inp['t'])
        before_switch = l2.before_switch(t, switch_time)
        _need(decision.get('l2') == dict(switch_time=switch_time, active=not before_switch), 'l2 record differs from the elapsed time', row)
        out['l1_records'] += 1
        out['l2_before_rows' if before_switch else 'l2_after_rows'] += 1
        before = record['nn_turn']
        _need(applied['turn'] == record['applied_turn'], 'applied turn differs from the l1 record', row)
        _need(decision['applied_turn'] == record['applied_turn'], 'decision applied_turn differs from the l1 record', row)
        # target ほかの照合は土台Q1の検査（q1_verify・w2_verify・verify_reference）が行う。L2が変えるのは turn だけ
        strikers = decision.get('strikers')
        if record['applied'] and before_switch:
            out['l2_applied_before_switch'] += 1
        if str(record['reason']).startswith('invalid'):
            out['l1_invalid'] += 1
            _need(not record['applied'] and record['applied_turn'] == before, 'invalid L2 evaluation must keep the base turn', row)
        elif before_switch:
            want = dict(l2.keep(), nn_turn=before, applied_turn=before)
            _need(record == want and before == applied['turn'], 'L2 changed or recorded something before the switch time: %r' % (record,), row)
        else:
            assigned = _assigned(decision)
            friends = [(f['name'], tuple(f['p']), f['ammo']) for f in inp['friends']]
            expected = l1.decide(own, friends, tuple(inp['escort']['p']), strikers, assigned, inp.get('own_mws'))
            same = (record['applied'] == expected['applied'] and record['guard'] == expected['guard'] and record['reason'] == expected['reason']
                    and record['armed_supports'] == expected['armed_supports'] and record['station'] == expected['station'])
            for key, tol in (('distance', 1e-12), ('bearing', 2e-12)):
                a, b = record[key], expected[key]
                if (a is None) != (b is None):
                    same = False
                elif a is not None:
                    gap = abs(math.atan2(math.sin(a - b), math.cos(a - b))) if key == 'bearing' else abs(a - b)
                    same = same and gap <= tol * (1.0 if key == 'bearing' else max(1.0, abs(b)))
            if not same:
                _need(strikers is not None and _boundary(inp, strikers), 'L2 record differs from the pure reference: %r vs %r' % (record, expected), row)
                out['l1_boundary'] += 1
            if record['applied']:
                _need(strikers is not None and own not in strikers, 'guard turn outside a support fighter', row)
                _need(record['guard'] == own and assigned is False and inp.get('own_mws') is False, 'guard turn while assigned, under MWS or not the guard', row)
                _need(record['distance'] > l1.LEASH_M or _near(record['distance'], l1.LEASH_M), 'guard turn within the leash', row)
                _need(before == row['nn_action']['turn'], 'guard turn must start from the NN turn', row)
                out['l1_applied'] += 1
                out['l1_same_turn'] += record['applied_turn'] == before
            else:
                _need(record['applied_turn'] == before, 'turn changed without L2', row)
            out['l1_guard_rows'] += record['guard'] == own
            out['l1_within_leash'] += record['reason'] == 'within the leash'
            out['l1_not_guard'] += record['reason'] == 'not the guard'
            out['l1_assigned_guard'] += record['reason'] == 'D2 assigned'
            out['l1_mws_guard'] += record['reason'] == 'own MWS'
            out['l1_no_armed'] += record['reason'] == 'no armed support'
            out['l1_guard_launch_rows'] += record['guard'] == own and bool(row.get('launch_flag'))
            if record['guard'] is not None:
                out['l1_guard_changes'] += last_guard is not None and record['guard'] != last_guard
                last_guard = record['guard']
        # 土台Q1の検査は、L2の前の turn に戻した行で行う
        base_rows.append(dict(row, applied_action=dict(applied, turn=before), decision=dict(decision, applied_turn=before)))
    _need(out['l2_applied_before_switch'] == 0, 'L2 applied before the switch time', rows[0] if rows else {})
    result = dict(q1_verify.check_match(base_rows, 'Q1'), **out)
    active, closing, dist = mechanism_values(rows)
    result.update(l2_active=active, l2_closing_km=closing, station_distances_t630=dist)
    return result
