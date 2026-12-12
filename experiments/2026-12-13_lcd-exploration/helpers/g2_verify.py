"""G2H（守り役の高度保持）のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「L1の守り役で自機MWSが無い行だけ、pitch を高度12,000m保持の指令にする差し替え」が設計どおりにだけ起き、その下の土台
（S3系統：S3(a)・Q2・E1(b)・L2〈切り替え0秒〉・Q1・W2・W1・D2、L1系統：L1・Q1・W2・W1・D2）も規則どおりかを、全行の再計算で確かめる。
設計: experiments/2026-12-03_g2-design/design.md。

腕（arm）：
- 'S3G'：土台（S3のadapterで GUARD_AFTER_S 0.0）。g2 の記録が無く、守り役の pitch はNN（突破役は S3(a)）のまま。s3_verify.check_match(·,'S3', switch_time=0.0)。
- 'G2H'：S3G＋守り役の高度保持。g2 の記録を照合し、pitch を g2 の前（S3(a)の後）へ戻した行を 'S3G' と同じ検査へ渡す。
- 'L1'：土台（L1の候補ZIP、Q1＋開始から守り役）。g2 の記録が無い。l1_verify.check_match(·,'L1')。
- 'L1H'：L1＋守り役の高度保持（S3系統のadapterでE1/Q2/S3はoff。行の形はL1と同じで g2 が増える）。g2 を照合して戻した行を 'L1' と同じ検査へ。

decision['g2']=dict(applied, nn_pitch, applied_pitch, guard, altitude, command_deg, reason)：
- nn_pitch は g2 の前の pitch（S3系統は decision['s3'] の applied_pitch、L1系統はNNの値）。applied_action['pitch'] は g2 の applied_pitch と一致しなければならない。
- guard は decision['l1'] の guard（l1 の記録が invalid なら None）。altitude は記録した合法入力の自機の位置の −z。
- 期待値は g2_reference.decide_hold(own, nn_pitch, guard, own_mws, altitude, pitch_table)。食い違いを境界として受け入れるのは、高度が区切り
  （保持高度との差 ±250m・±1500m）と丸め範囲で同じ行で、applied と reason が一致するときだけ。
仕組みの確認の値として、試合ごとに g2 の applied 行の数と、そのうち経過180秒以降の行の守り役の高度の一覧を返す。土台の腕でも、
守り役で自機MWSが無い行（G2Hなら差し替わる行）の数と、その経過180秒以降の高度の一覧を診断として返す（判定には使わない）。"""
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers', HERE/'verify'):
    if (_place/'g2_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('g2_reference.py must sit next to g2_verify.py or in helpers/ or verify/')
import g2_reference as g2
import s3_verify
import l1_verify
import verify_reference as vr

Violation = vr.Violation
_need = vr._need
_near = vr._near
AFTER_S = 180.0
S3_FAMILY = ('S3G', 'G2H')
L1_FAMILY = ('L1', 'L1H')
SWITCH_S3G = 0.0
G2_KEYS = ('g2_records', 'g2_applied', 'g2_changed', 'g2_no_guard', 'g2_not_guard', 'g2_own_mws', 'g2_other', 'g2_invalid', 'g2_boundary',
           'g2_applied_after_180s', 'g2_altitude_median_after_180s', 'guard_eligible_rows', 'guard_eligible_altitude_median_after_180s',
           'guard_launch_rows', 'guard_changes')


def near_band(altitude):
    e = g2.HOLD_ALTITUDE_M - altitude
    return any(_near(e, b) for b in (g2.BAND_SMALL_M, -g2.BAND_SMALL_M, g2.BAND_LARGE_M, -g2.BAND_LARGE_M))


def _own(inp, row):
    me = [f for f in inp['friends'] if f['name'] == inp['own']]
    _need(len(me) == 1, 'own fighter not unique', row)
    return me[0]


def _guard(decision):
    l1rec = decision.get('l1')
    if l1rec is None or str(l1rec.get('reason')).startswith('invalid'):
        return None
    return l1rec.get('guard')


def _pre_pitch(row, family):
    """g2 の前の pitch：S3系統は S3(a) の後（s3 の記録の applied_pitch）、L1系統はNNの値。"""
    if family == 'S3':
        rec = row['decision'].get('s3')
        _need(rec is not None, 'missing s3 record in the S3 family', row)
        return rec['applied_pitch']
    return row['nn_action']['pitch']


def _check_hold(row, out, applied_alts, family):
    """g2 の1行。戻り値は pitch を g2 の前の値へ戻し、g2 の記録を除いた行。"""
    inp, applied, decision = row['input'], row['applied_action'], row['decision']
    record = decision.get('g2')
    _need(record is not None, 'missing g2 record', row)
    out['g2_records'] += 1
    before = _pre_pitch(row, family)
    _need(record['nn_pitch'] == before, 'g2 record does not hold the pitch before G2H', row)
    _need(applied['pitch'] == record['applied_pitch'], 'applied pitch differs from the g2 record', row)
    own = inp['own']
    if str(record['reason']).startswith('invalid'):
        out['g2_invalid'] += 1
        _need(not record['applied'] and record['applied_pitch'] == before, 'invalid G2H evaluation must keep the previous pitch', row)
    elif record['reason'] in ('no legal snapshot', 'pitch action is not a pitch angle'):
        out['g2_other'] += 1
        _need(not record['applied'] and record['applied_pitch'] == before, 'G2H skipped must keep the previous pitch', row)
    else:
        altitude = -float(_own(inp, row)['p'][2])
        _need(record['altitude'] == altitude, 'g2 altitude differs from the recorded own position', row)
        guard = _guard(decision)
        _need(record['guard'] == guard, 'g2 guard differs from the l1 record', row)
        expected = g2.decide_hold(own, before, guard, inp.get('own_mws'), altitude, row['pitch_table'])
        got = {k: record[k] for k in ('applied', 'applied_pitch', 'command_deg', 'reason')}
        if got != expected:
            _need(near_band(altitude) and record['applied'] == expected['applied'] and record['reason'] == expected['reason'],
                  'G2H record differs from the pure reference: %r vs %r' % (record, expected), row)
            out['g2_boundary'] += 1
        if record['applied']:
            strikers = decision.get('strikers')
            _need(guard == own and strikers is not None and own not in strikers and inp.get('own_mws') is False,
                  'altitude hold outside the guard rows', row)
            _need(0 <= record['applied_pitch'] < len(row['pitch_table']), 'altitude hold outside the pitch table', row)
            out['g2_applied'] += 1
            out['g2_changed'] += record['applied_pitch'] != before
            if inp['t'] >= AFTER_S:
                out['g2_applied_after_180s'] += 1
                applied_alts.append(altitude)
        else:
            _need(record['applied_pitch'] == before, 'pitch changed without G2H', row)
            key = {'no guard': 'g2_no_guard', 'not the guard': 'g2_not_guard', 'own MWS': 'g2_own_mws'}.get(record['reason'], 'g2_other')
            out[key] += 1
    stripped = {k: v for k, v in decision.items() if k != 'g2'}
    return dict(row, applied_action=dict(applied, pitch=before), decision=stripped)


def check_match(rows, arm):
    """1試合ぶんの行を検査する。arm は 'S3G'・'G2H'・'L1'・'L1H'。違反があれば Violation。
    戻り値は土台の検査の集計（S3系統は s3_verify、L1系統は l1_verify）に G2H の集計を足したもの。"""
    if arm not in S3_FAMILY + L1_FAMILY:
        raise ValueError(arm)
    family = 'S3' if arm in S3_FAMILY else 'L1'
    rows = list(rows)
    out = dict.fromkeys(G2_KEYS, 0)
    eligible_alts = []
    applied_alts = []
    last_guard = None
    for row in rows:
        inp, decision = row['input'], row['decision']
        guard = _guard(decision)
        if guard is not None:
            out['guard_changes'] += last_guard is not None and guard != last_guard
            last_guard = guard
        if guard is not None and guard == inp['own']:
            out['guard_launch_rows'] += bool(row.get('launch_flag'))
            if inp.get('own_mws') is False:
                out['guard_eligible_rows'] += 1
                if inp['t'] >= AFTER_S:
                    eligible_alts.append(-float(_own(inp, row)['p'][2]))
    out['guard_eligible_altitude_median_after_180s'] = statistics.median(eligible_alts) if eligible_alts else None
    base_rows = []
    for row in rows:
        if arm in ('S3G', 'L1'):
            _need(row['decision'].get('g2') is None, 'g2 record in the %s baseline' % arm, row)
            if family == 'L1':
                _need(row['applied_action']['pitch'] == row['nn_action']['pitch'], 'pitch changed in the L1 baseline', row)
            base_rows.append(row)
        else:
            base_rows.append(_check_hold(row, out, applied_alts, family))
    out['g2_altitude_median_after_180s'] = statistics.median(applied_alts) if applied_alts else None
    if family == 'S3':
        base = s3_verify.check_match(base_rows, 'S3', SWITCH_S3G)
    else:
        base = l1_verify.check_match(base_rows, 'L1')
    return dict(base, **out, g2_applied_altitudes_after_180s=applied_alts, guard_eligible_altitudes_after_180s=eligible_alts)
