"""W1のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「突破役の target を 0 にする差し替え（W1）が設計どおりにだけ起き、その前の土台P1の差し替えもP1の規則どおり」かを再計算で確かめる。

行の形は P1 と同じ（verify_reference.py の説明）。W1で増えるのは decision['w1']=dict(applied, nn_target, applied_target, ammo, escort_track, reason) だけ。
- nn_target は土台（S1＋P1）の後の target。P1の記録の applied_target と一致しなければならない。
- applied_action['target'] は、W1の記録の applied_target と一致しなければならない（W1が掛からない行は土台のまま）。
- 土台P1の検査（verify_reference.check_match(·,'P1')）は、target を W1 の前の値へ戻した行に対して行う。
相手護衛の識別（s1_reference.is_escort_track）の閾値（x 105/155km・高度±500m・水平速度180/330m/s）の丸め範囲（相対1e-9）の行だけ、
参照との食い違いを「境界」として受け入れる。境界でない食い違いは違反。"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'w1_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('w1_reference.py must sit next to w1_verify.py or in helpers/')
import w1_reference as w1
import verify_reference as vr
from s1_reference import PARAMS, is_escort_track

Violation = vr.Violation
_need = vr._need
_near = vr._near
W1_KEYS = ('w1_records', 'held', 'held_under_own_MWS', 'escort_kept', 'striker_low_ammo_rows', 'w1_invalid', 'w1_boundary')


def near_escort_boundary(p, v):
    """護衛の識別の閾値が丸め誤差の範囲で同点になりうる航跡か。"""
    P = PARAMS
    speed = math.hypot(v[0], v[1])
    return (_near(p[0], P['escort_x_min_m']) or _near(p[0], P['escort_x_max_m'])
            or _near(abs(-p[2] - P['escort_alt_m']), P['escort_alt_tol_m'])
            or _near(speed, P['escort_speed_min_mps']) or _near(speed, P['escort_speed_max_mps']))


def check_match(rows, arm):
    """1試合ぶんの行を検査する。arm は 'P1'（土台：W1の記録が無い）か 'W1'。違反があれば Violation。
    戻り値は P1 の集計（verify_reference.check_match）に W1 の集計を足したもの。"""
    if arm not in ('P1', 'W1'):
        raise ValueError(arm)
    rows = list(rows)
    out = dict.fromkeys(W1_KEYS, 0)
    if arm == 'P1':
        for row in rows:
            _need('w1' not in row['decision'], 'W1 record in the P1 baseline', row)
        return dict(vr.check_match(rows, 'P1'), **out)
    base_rows = []
    for row in rows:
        inp, nn, applied, decision = row['input'], row['nn_action'], row['applied_action'], row['decision']
        record = decision.get('w1')
        _need(record is not None, 'missing w1 record', row)
        p1 = decision.get('p1')
        _need(p1 is not None, 'missing p1 record under W1', row)
        out['w1_records'] += 1
        before = p1['applied_target']
        _need(record['nn_target'] == before, 'w1 record does not hold the target after P1', row)
        _need(applied['target'] == record['applied_target'], 'applied target differs from the w1 record', row)
        if str(record['reason']).startswith('invalid'):
            out['w1_invalid'] += 1
            _need(not record['applied'] and record['applied_target'] == before, 'invalid W1 evaluation must keep the P1 target', row)
        else:
            own = inp['own']
            mine = [f for f in inp['friends'] if f['name'] == own]
            _need(len(mine) == 1, 'own fighter not unique in the friendly list', row)
            strikers = decision.get('strikers')
            expected = w1.decide(own, before, strikers, mine[0]['ammo'], inp['enemies'], vr.MAX_ENEMY, is_escort_track)
            got = {k: record[k] for k in ('applied', 'applied_target', 'ammo', 'escort_track', 'reason')}
            if got != expected:
                k = before - 1
                boundary = 0 <= k < len(inp['enemies']) and near_escort_boundary(*inp['enemies'][k])
                _need(boundary, 'W1 record differs from the pure reference: %r vs %r' % (record, expected), row)
                out['w1_boundary'] += 1
            if record['applied']:
                k = before - 1
                _need(strikers is not None and own in strikers and mine[0]['ammo'] <= w1.RESERVE, 'hold fire outside a low-ammunition striker', row)
                _need(0 <= k < min(len(inp['enemies']), vr.MAX_ENEMY) and record['applied_target'] == 0, 'hold fire must set target 0 for a listed track', row)
                _need(not is_escort_track(*inp['enemies'][k]) or near_escort_boundary(*inp['enemies'][k]), 'hold fire on an escort track', row)
                out['held'] += 1
                out['held_under_own_MWS'] += bool(inp.get('own_mws'))
            else:
                _need(record['applied_target'] == before, 'target changed without W1', row)
            out['escort_kept'] += record['reason'] == 'escort track'
            out['striker_low_ammo_rows'] += strikers is not None and own in strikers and mine[0]['ammo'] <= w1.RESERVE
        # 土台P1の検査は、W1の前の target に戻した行で行う
        base = dict(row, applied_action=dict(applied, target=record['nn_target']))
        base_rows.append(base)
    return dict(vr.check_match(base_rows, 'P1'), **out)
