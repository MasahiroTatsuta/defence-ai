"""L1のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「守り役の turn を守りの位置へ向ける差し替え（L1）が設計どおりにだけ起き、その前の土台Q1（D2の担当2機・W1・W2・Q1、N1の記録なし）もQ1の規則どおり」かを再計算で確かめる。

行の形は Q1 と同じ（q1_verify.py の説明）。L1で増えるのは decision['l1']=dict(applied, guard, station, distance, armed_supports, bearing, reason,
nn_turn, applied_turn[, body_relative_bearing]) だけ。
- nn_turn は土台（S1・P1/D2）の後の turn。L1が掛かる行（守り役・D2の担当でない・自機MWSなし）では、NNの turn と一致しなければならない。
- applied_action['turn'] は、L1の記録の applied_turn と一致しなければならない（L1が掛からない行は土台のまま）。
- 方位から機体基準への変換と turn 表の選択は s1_check が記録した基底で独立に確かめる（P1と同じ）。
- 土台Q1の検査（q1_verify.check_match(·,'Q1')）は、turn を L1 の前の値へ戻した行に対して行う。
守り役の比較（守りの位置への距離がほぼ同点）とひもの長さ15kmの丸め範囲（相対1e-9）の行だけ、参照との食い違いを「境界」として受け入れる。
境界でない食い違いは違反。距離は相対1e-12、方位は2e-12以内を要求する。
仕組みの確認(2)の値：300秒以降のフレーム（時刻ごと。弾のある支援機が1機以上）で、守りの位置に最も近い弾のある支援機までの距離（mに丸めた整数）の一覧。
両腕とも同じ定義で数える（Q1は比較用、判定に使うのはL1だけ）。"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'l1_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('l1_reference.py must sit next to l1_verify.py or in helpers/')
import l1_reference as l1
import q1_verify
import verify_reference as vr

Violation = vr.Violation
_need = vr._need
_near = vr._near
STATION_FROM_S = 300.0
L1_KEYS = ('l1_records', 'l1_applied', 'l1_same_turn', 'l1_guard_rows', 'l1_within_leash', 'l1_not_guard', 'l1_assigned_guard', 'l1_mws_guard',
           'l1_no_armed', 'l1_guard_launch_rows', 'l1_guard_changes', 'l1_invalid', 'l1_boundary')


def _assigned(decision):
    p1 = decision.get('p1')
    if p1 is None or str(p1.get('reason')).startswith('invalid'):
        return None
    return bool(p1['applied'])


def station_distances(rows):
    """300秒以降の各時刻（最初の行の合法入力）で、守りの位置に最も近い弾のある支援機までの距離（m、整数に丸め）。"""
    seen = set()
    out = []
    for row in rows:
        inp = row['input']
        t = inp['t']
        if t in seen:
            continue
        seen.add(t)
        strikers = row['decision'].get('strikers')
        if t < STATION_FROM_S or strikers is None:
            continue
        _, _, d, n = l1.guard_of([(f['name'], f['p'], f['ammo']) for f in inp['friends']], strikers, inp['escort']['p'])
        if n:
            out.append(int(round(d)))
    return out


def _boundary(inp, strikers):
    """守り役の比較（守りの位置への距離）とひもの長さが、丸め誤差の範囲で同点になりうる行か。"""
    s = l1.station(inp['escort']['p'])
    ds = sorted(l1.horizontal(f['p'], s) for f in inp['friends'] if f['name'] not in strikers and f['ammo'] >= 1)
    return any(_near(d, l1.LEASH_M) for d in ds) or any(_near(a, b) for a, b in zip(ds, ds[1:]))


def check_match(rows, arm):
    """1試合ぶんの行を検査する。arm は 'Q1'（土台：L1の記録が無く turn は土台のまま）か 'L1'。違反があれば Violation。
    戻り値は土台Q1の集計（q1_verify.check_match(·,'Q1')）にL1の集計と station_distances を足したもの。"""
    if arm not in ('Q1', 'L1'):
        raise ValueError(arm)
    rows = list(rows)
    out = dict.fromkeys(L1_KEYS, 0)
    base_rows = []
    last_guard = None
    for row in rows:
        inp, applied, decision = row['input'], row['applied_action'], row['decision']
        own = inp['own']
        record = decision.get('l1')
        if arm == 'Q1':
            _need(record is None, 'l1 record in the Q1 baseline', row)
            base_rows.append(row)
            continue
        _need(record is not None, 'missing l1 record', row)
        out['l1_records'] += 1
        before = record['nn_turn']
        _need(applied['turn'] == record['applied_turn'], 'applied turn differs from the l1 record', row)
        _need(decision['applied_turn'] == record['applied_turn'], 'decision applied_turn differs from the l1 record', row)
        # target ほかの照合は土台Q1の検査（q1_verify・w2_verify・verify_reference）が行う。L1が変えるのは turn だけ
        strikers = decision.get('strikers')
        if str(record['reason']).startswith('invalid'):
            out['l1_invalid'] += 1
            _need(not record['applied'] and record['applied_turn'] == before, 'invalid L1 evaluation must keep the base turn', row)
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
                _need(strikers is not None and _boundary(inp, strikers), 'L1 record differs from the pure reference: %r vs %r' % (record, expected), row)
                out['l1_boundary'] += 1
            if record['applied']:
                _need(strikers is not None and own not in strikers, 'guard turn outside a support fighter', row)
                _need(record['guard'] == own and assigned is False and inp.get('own_mws') is False, 'guard turn while assigned, under MWS or not the guard', row)
                _need(record['distance'] > l1.LEASH_M or _near(record['distance'], l1.LEASH_M), 'guard turn within the leash', row)
                _need(before == row['nn_action']['turn'], 'guard turn must start from the NN turn', row)
                out['l1_applied'] += 1
                out['l1_same_turn'] += record['applied_turn'] == before
            else:
                _need(record['applied_turn'] == before, 'turn changed without L1', row)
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
        # 土台Q1の検査は、L1の前の turn に戻した行で行う
        base_rows.append(dict(row, applied_action=dict(applied, turn=before), decision=dict(decision, applied_turn=before)))
    result = dict(q1_verify.check_match(base_rows, 'Q1'), **out)
    result['station_distances_t300'] = station_distances(rows)
    return result
