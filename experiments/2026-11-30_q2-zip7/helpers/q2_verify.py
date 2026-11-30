"""Q2のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「突破役が、相手護衛でない航跡を接近300m/s未満で狙う target を 0 にする差し替え（Q2）が設計どおりにだけ起き、その前の土台E1（L2の規則＋相手護衛への遠距離射撃の禁止）も
E1の規則どおり」かを再計算で確かめる。

行の形は E1 と同じ（e1_verify.py の説明）。Q2で増えるのは decision['q2']=dict(applied, nn_target, applied_target, closing, escort_track, reason) だけ。
- nn_target は土台（S1・D2・W1・W2・Q1・E1）の後の target。E1の記録の applied_target と一致しなければならない。
- applied_action['target'] は、Q2の記録の applied_target と一致しなければならない（Q2が掛からない行は土台のまま）。
- 自機の位置・速度は、記録した合法入力の friends の自機の行（Agentが使った snapshot と同じ値）から取る。
- 土台E1の検査（e1_verify.check_match(·,'E1')）は、target を Q2 の前の値へ戻した行に対して行う。
相手護衛の識別の閾値（w1_verify.near_escort_boundary）と、接近速度300m/sの丸め範囲（verify_reference._near）の行だけ、参照との食い違いを「境界」として受け入れる。
境界でない食い違いは違反。接近速度の記録値は参照と相対1e-12以内（大きさ1未満は絶対1e-12）を要求する。"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'q2_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('q2_reference.py must sit next to q2_verify.py or in helpers/')
import q2_reference as q2
import e1_verify
import verify_reference as vr
from w1_verify import near_escort_boundary
from s1_reference import is_escort_track

Violation = vr.Violation
_need = vr._need
_near = vr._near
Q2_KEYS = ('q2_records', 'q2_applied', 'q2_opening_applied', 'q2_applied_under_own_mws', 'q2_kept_fast', 'q2_striker_rows_with_target', 'q2_support_applied', 'q2_invalid', 'q2_boundary')


def check_match(rows, arm):
    """1試合ぶんの行を検査する。arm は 'E1'（土台：Q2の記録が無く target は土台のまま）か 'Q2'。違反があれば Violation。
    戻り値は土台E1の集計（e1_verify.check_match(·,'E1')）にQ2の集計を足したもの。"""
    if arm not in ('E1', 'Q2'):
        raise ValueError(arm)
    rows = list(rows)
    out = dict.fromkeys(Q2_KEYS, 0)
    base_rows = []
    for row in rows:
        inp, applied, decision = row['input'], row['applied_action'], row['decision']
        record = decision.get('q2')
        if arm == 'E1':
            _need(record is None, 'q2 record in the E1 baseline', row)
            base_rows.append(row)
            continue
        _need(record is not None, 'missing q2 record', row)
        out['q2_records'] += 1
        before = record['nn_target']
        e1rec = decision.get('e1')
        _need(e1rec is not None and before == e1rec['applied_target'], 'q2 nn_target differs from the E1 applied target', row)
        _need(applied['target'] == record['applied_target'], 'applied target differs from the q2 record', row)
        strikers = decision.get('strikers')
        if str(record['reason']).startswith('invalid'):
            out['q2_invalid'] += 1
            _need(not record['applied'] and record['applied_target'] == before, 'invalid Q2 evaluation must keep the base target', row)
        else:
            me = [f for f in inp['friends'] if f['name'] == inp['own']]
            _need(len(me) == 1, 'own fighter not unique', row)
            enemies = [(tuple(p), tuple(v)) for p, v in inp['enemies']]
            expected = q2.decide(inp['own'], before, strikers, tuple(me[0]['p']), tuple(me[0]['v']), enemies, vr.MAX_ENEMY, is_escort_track)
            same = (record['applied'] == expected['applied'] and record['applied_target'] == expected['applied_target']
                    and record['escort_track'] == expected['escort_track'] and record['reason'] == expected['reason'])
            a, b = record['closing'], expected['closing']
            if (a is None) != (b is None):
                same = False
            elif a is not None:
                same = same and abs(a - b) <= 1e-12 * max(1.0, abs(b))
            if not same:
                k = before
                boundary = False
                if 1 <= k <= len(enemies):
                    p, v = enemies[k - 1]
                    boundary = near_escort_boundary(p, v) or (b is not None and _near(b, q2.CLOSING_MIN_MPS)) or (a is not None and _near(a, q2.CLOSING_MIN_MPS))
                _need(boundary, 'Q2 record differs from the pure reference: %r vs %r' % (record, expected), row)
                out['q2_boundary'] += 1
            is_striker = bool(strikers) and inp['own'] in strikers
            if record['applied']:
                _need(record['applied_target'] == 0 and before >= 1, 'Q2 must only set the target to 0', row)
                _need(is_striker, 'Q2 applied to a non-striker', row)
                out['q2_applied'] += 1
                out['q2_opening_applied'] += record['closing'] is not None and record['closing'] < 0
                out['q2_applied_under_own_mws'] += bool(inp.get('own_mws'))
            else:
                _need(record['applied_target'] == before, 'target changed without Q2', row)
            out['q2_support_applied'] += bool(record['applied']) and not is_striker
            out['q2_kept_fast'] += record['reason'] == 'closing fast enough'
            out['q2_striker_rows_with_target'] += is_striker and before >= 1
        # 土台E1の検査は、Q2の前の target に戻した行で行う
        base_rows.append(dict(row, applied_action=dict(applied, target=before)))
    return dict(e1_verify.check_match(base_rows, 'E1'), **out)
