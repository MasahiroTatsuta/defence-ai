"""N1のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「支援機の pitch を高度保持の指令にする差し替え（N1）が設計どおりにだけ起き、その前の土台D2（担当2機・W1の弾温存）もD2の規則どおり」かを再計算で確かめる。

行の形は D2 と同じ（verify_reference.py・w1_verify.py の説明）。N1で増えるのは decision['n1']=dict(applied, nn_pitch, applied_pitch, altitude, command_deg, reason) だけ。
- nn_pitch は土台（S1・D2・W1）の後の pitch。土台は pitch を変えないので、NNの pitch と一致しなければならない。
- applied_action['pitch'] は、N1の記録の applied_pitch と一致しなければならない（N1が掛からない行はNNのまま）。
- 記録の altitude は、記録した合法入力の自機の位置の −z と一致しなければならない（同じ浮動小数の計算）。
- 土台D2の検査（w1_verify.check_match(·,'D2')）は、pitch を NN の値へ戻した行に対して行う。
高度の区切り（目標との差 ±250m・±1500m）の丸め範囲（相対1e-9）の行だけ、参照との食い違いを「境界」として受け入れる。境界でない食い違いは違反。
加えて、支援機（突破役でない機体）の290〜310秒の高度の中央値を試合ごとに返す（仕組みの確認(2)、design.md 3章）。"""
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'n1_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('n1_reference.py must sit next to n1_verify.py or in helpers/')
import n1_reference as n1
import w1_verify
import verify_reference as vr

Violation = vr.Violation
_need = vr._need
_near = vr._near
N1_KEYS = ('n1_records', 'n1_applied', 'n1_changed', 'n1_striker', 'n1_no_roles', 'n1_own_mws', 'n1_unknown_mws', 'n1_other', 'n1_invalid', 'n1_boundary',
           'support_rows_300s', 'support_alt_300s_median')
WINDOW_S = (290.0, 310.0)


def near_band(altitude):
    e = n1.HOLD_ALTITUDE_M - altitude
    return any(_near(e, b) for b in (n1.BAND_SMALL_M, -n1.BAND_SMALL_M, n1.BAND_LARGE_M, -n1.BAND_LARGE_M))


def check_match(rows, arm):
    """1試合ぶんの行を検査する。arm は 'D2'（土台：N1の記録が無く pitch を変えない）か 'N1'。違反があれば Violation。
    戻り値は土台D2の集計（w1_verify.check_match(·,'D2')）にN1の集計を足したもの。"""
    if arm not in ('D2', 'N1'):
        raise ValueError(arm)
    rows = list(rows)
    out = dict.fromkeys(N1_KEYS, 0)
    base_rows = []
    alts = []
    for row in rows:
        inp, nn, applied, decision = row['input'], row['nn_action'], row['applied_action'], row['decision']
        own = inp['own']
        strikers = decision.get('strikers')
        mine = [f for f in inp['friends'] if f['name'] == own]
        _need(len(mine) == 1, 'own fighter not unique in the friendly list', row)
        altitude = -float(mine[0]['p'][2])
        if strikers is not None and own not in strikers and WINDOW_S[0] <= inp['t'] <= WINDOW_S[1]:
            alts.append(altitude)
        record = decision.get('n1')
        if arm == 'D2':
            _need(record is None, 'n1 record in the D2 baseline', row)
            _need(applied['pitch'] == nn['pitch'], 'pitch changed in the D2 baseline', row)
            base_rows.append(row)
            continue
        _need(record is not None, 'missing n1 record', row)
        out['n1_records'] += 1
        _need(record['nn_pitch'] == nn['pitch'], 'n1 record does not hold the NN pitch', row)
        _need(applied['pitch'] == record['applied_pitch'], 'applied pitch differs from the n1 record', row)
        if str(record['reason']).startswith('invalid'):
            out['n1_invalid'] += 1
            _need(not record['applied'] and record['applied_pitch'] == nn['pitch'], 'invalid N1 evaluation must keep the NN pitch', row)
        elif record['reason'] in ('no legal snapshot', 'pitch action is not a pitch angle'):
            out['n1_other'] += 1
            _need(not record['applied'] and record['applied_pitch'] == nn['pitch'], 'N1 skipped must keep the NN pitch', row)
        else:
            _need(record['altitude'] == altitude, 'n1 altitude differs from the recorded own position', row)
            expected = n1.decide(own, nn['pitch'], strikers, inp.get('own_mws'), altitude, row['pitch_table'])
            got = {k: record[k] for k in ('applied', 'applied_pitch', 'command_deg', 'reason')}
            if got != expected:
                _need(near_band(altitude), 'N1 record differs from the pure reference: %r vs %r' % (record, expected), row)
                out['n1_boundary'] += 1
            if record['applied']:
                _need(strikers is not None and own not in strikers and inp.get('own_mws') is False, 'altitude hold on a striker, without S1 roles or under own MWS', row)
                _need(0 <= record['applied_pitch'] < len(row['pitch_table']), 'altitude hold outside the pitch table', row)
                out['n1_applied'] += 1
                out['n1_changed'] += record['applied_pitch'] != nn['pitch']
            else:
                _need(record['applied_pitch'] == nn['pitch'], 'pitch changed without N1', row)
                key = {'striker': 'n1_striker', 'no S1 roles': 'n1_no_roles', 'own MWS': 'n1_own_mws', 'unknown own MWS': 'n1_unknown_mws'}.get(record['reason'], 'n1_other')
                out[key] += 1
        # 土台D2の検査は、N1の前の pitch（NNの値）に戻した行で行う
        base_rows.append(dict(row, applied_action=dict(applied, pitch=nn['pitch'])))
    out['support_rows_300s'] = len(alts)
    out['support_alt_300s_median'] = statistics.median(alts) if alts else None
    return dict(w1_verify.check_match(base_rows, 'D2'), **out)
