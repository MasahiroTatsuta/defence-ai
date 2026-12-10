"""Q1のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「支援機の target を 0 にする差し替え（Q1）が設計どおりにだけ起き、その前の土台W2（D2の担当2機・W1・W2の弾温存、N1の記録なし）もW2の規則どおり」かを再計算で確かめる。

行の形は W2 と同じ（w2_verify.py の説明）。Q1で増えるのは decision['q1']=dict(applied, nn_target, applied_target, closing, escort_track, reason) だけ。
- nn_target は土台（S1・D2・W1・W2）の後の target。W2の記録の applied_target と一致しなければならない。
- applied_action['target'] は、Q1の記録の applied_target と一致しなければならない（Q1が掛からない行は土台のまま）。
- 自機の位置・速度は、記録した合法入力の friends の自機の行（Agentが使った snapshot と同じ値）から取る。
- 土台W2の検査（w2_verify.check_match(·,'W2')）は、target を Q1 の前の値へ戻した行に対して行う。
相手護衛の識別の閾値（w1_verify.near_escort_boundary）と、接近速度の閾値300m/sの丸め範囲（相対1e-9）の行だけ、
参照との食い違いを「境界」として受け入れる。境界でない食い違いは違反。接近速度の記録値は参照と相対1e-12以内を要求する。
補助集計（判定に使わない）：支援機が target k≥1 を持っていた行の数、D2の担当の行での差し替え、自機MWS中の差し替え。"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'q1_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('q1_reference.py must sit next to q1_verify.py or in helpers/')
import q1_reference as q1
import w2_verify
import verify_reference as vr
from w1_verify import near_escort_boundary
from s1_reference import is_escort_track

Violation = vr.Violation
_need = vr._need
_near = vr._near
Q1_KEYS = ('q1_records', 'q1_applied', 'q1_under_own_MWS', 'q1_assigned_applied', 'q1_opening_applied', 'q1_escort_kept', 'q1_fast_kept',
           'q1_after_w2_hold', 'support_target_rows', 'q1_invalid', 'q1_boundary')


def check_match(rows, arm):
    """1試合ぶんの行を検査する。arm は 'W2'（土台：Q1の記録が無く target は土台のまま）か 'Q1'。違反があれば Violation。
    戻り値は土台W2の集計（w2_verify.check_match(·,'W2')）にQ1の集計を足したもの。"""
    if arm not in ('W2', 'Q1'):
        raise ValueError(arm)
    rows = list(rows)
    out = dict.fromkeys(Q1_KEYS, 0)
    base_rows = []
    for row in rows:
        inp, applied, decision = row['input'], row['applied_action'], row['decision']
        own = inp['own']
        record = decision.get('q1')
        if arm == 'W2':
            _need(record is None, 'q1 record in the W2 baseline', row)
            base_rows.append(row)
            continue
        _need(record is not None, 'missing q1 record', row)
        w2 = decision.get('w2')
        _need(w2 is not None, 'missing w2 record under Q1', row)
        out['q1_records'] += 1
        before = w2['applied_target']
        _need(record['nn_target'] == before, 'q1 record does not hold the target after W2', row)
        _need(applied['target'] == record['applied_target'], 'applied target differs from the q1 record', row)
        strikers = decision.get('strikers')
        support = strikers is not None and own not in strikers
        if str(record['reason']).startswith('invalid'):
            out['q1_invalid'] += 1
            _need(not record['applied'] and record['applied_target'] == before, 'invalid Q1 evaluation must keep the base target', row)
        else:
            mine = [f for f in inp['friends'] if f['name'] == own]
            _need(len(mine) == 1, 'own fighter not unique in the friendly list', row)
            expected = q1.decide(own, before, strikers, tuple(mine[0]['p']), tuple(mine[0]['v']), inp['enemies'], vr.MAX_ENEMY, is_escort_track)
            got = {k: record[k] for k in ('applied', 'applied_target', 'closing', 'escort_track', 'reason')}
            same_closing = (got['closing'] is None) == (expected['closing'] is None) and (
                got['closing'] is None or abs(got['closing'] - expected['closing']) <= 1e-12 * max(1.0, abs(expected['closing'])))
            if not same_closing or {k: v for k, v in got.items() if k != 'closing'} != {k: v for k, v in expected.items() if k != 'closing'}:
                k = before - 1
                boundary = 0 <= k < len(inp['enemies']) and (near_escort_boundary(*inp['enemies'][k])
                                                             or (expected['closing'] is not None and _near(expected['closing'], q1.CLOSING_MIN_MPS)))
                _need(boundary, 'Q1 record differs from the pure reference: %r vs %r' % (record, expected), row)
                out['q1_boundary'] += 1
            if record['applied']:
                k = before - 1
                _need(support, 'hold fire outside a support fighter', row)
                _need(0 <= k < min(len(inp['enemies']), vr.MAX_ENEMY) and record['applied_target'] == 0, 'hold fire must set target 0 for a listed track', row)
                p, v = inp['enemies'][k]
                _need(not is_escort_track(p, v) or near_escort_boundary(p, v), 'hold fire on an escort track', row)
                c = q1.closing_speed(tuple(mine[0]['p']), tuple(mine[0]['v']), p, v)
                _need(c < q1.CLOSING_MIN_MPS or _near(c, q1.CLOSING_MIN_MPS), 'hold fire on a fast-closing track', row)
                out['q1_applied'] += 1
                out['q1_under_own_MWS'] += bool(inp.get('own_mws'))
                out['q1_assigned_applied'] += bool((decision.get('p1') or {}).get('applied'))
                out['q1_opening_applied'] += c < 0
            else:
                _need(record['applied_target'] == before, 'target changed without Q1', row)
            out['q1_escort_kept'] += record['reason'] == 'escort track'
            out['q1_fast_kept'] += record['reason'] == 'closing fast enough'
            out['q1_after_w2_hold'] += bool(w2.get('applied')) and record['reason'] == 'no target'
            out['support_target_rows'] += support and before >= 1
        # 土台W2の検査は、Q1の前の target に戻した行で行う
        base_rows.append(dict(row, applied_action=dict(applied, target=record['nn_target'])))
    return dict(w2_verify.check_match(base_rows, 'W2'), **out)
