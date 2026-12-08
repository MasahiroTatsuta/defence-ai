"""S3のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「(a) 介入中の突破役の pitch を高度12,000m保持の指令にする差し替え」と「(b) 相手護衛への距離の上限を自機の高度で決める（10,000m以上で60km、未満40km）E1」が
設計どおりにだけ起き、その間の土台（Q2の突破役の接近速度の規律、L2までの規則）も規則どおりかを、全行の再計算で確かめる。
設計: experiments/2026-12-01_s3-design/design.md 1章・5章。

行の形は Q2 と同じ（q2_verify.py・e1_verify.py の説明）。S3で増えるのは次の2つだけ。
- decision['s3']=dict(applied, nn_pitch, applied_pitch, altitude, command_deg, reason)。nn_pitch は土台の後の pitch（土台は pitch を変えないのでNNの値）。
  applied_action['pitch'] は s3 の applied_pitch と一致しなければならない。altitude は記録した合法入力の自機の位置の −z と一致しなければならない。
- decision['e1'] に altitude・limit が付く。altitude は同じく自機の −z、limit は s3_reference.escort_range_limit(altitude)。判定は s3_reference.decide_escort(·, limit)。
検査の順は、(a) → Q2 → E1(b) → 土台L2（l2_verify.check_match(·,'L2')）。各段の後で、その段の前の値（pitch・target）へ戻した行を次へ渡す。
食い違いを「境界」として受け入れるのは、(a) は高度の区切り（保持高度との差 ±250m・±1500m）、Q2 は護衛の識別の閾値と接近速度300m/s、
(b) は護衛の識別の閾値と距離が上限と丸め範囲（verify_reference._near）で同じ行だけ。境界でない食い違いは違反。

2026-12-03（G2）：L2の切り替え時刻を check_match の引数 switch_time にした（既定630秒でS3探索の s3_verify.py と同じ結果。V2の腕S3G・G2の土台は0.0）。
仕組みの確認の値（design.md 5章）として、試合ごとに (a) の applied 行の数と、そのうち経過180秒以降の行の突破役の高度の一覧を返す。
土台Q2の腕でも、(a) が掛かるはずの行（突破役・S1の介入中）の数と高度を診断として返す（判定には使わない）。"""
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'s3_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('s3_reference.py must sit next to s3_verify.py or in helpers/')
import s3_reference as s3
import q2_reference as q2
import q2_verify
import l2_verify
import verify_reference as vr
from w1_verify import near_escort_boundary
from s1_reference import is_escort_track

Violation = vr.Violation
_need = vr._need
_near = vr._near
AFTER_S = 180.0
E1_KEYS = ('e1_records', 'e1_applied', 'e1_striker_applied', 'e1_support_applied', 'e1_kept_within', 'e1_escort_target_rows', 'e1_invalid', 'e1_boundary',
           'e1_high_limit_rows', 'e1_kept_beyond_40km', 'e1_striker_kept_beyond_40km')
S3_KEYS = ('s3_records', 's3_applied', 's3_changed', 's3_not_striker', 's3_not_intervening', 's3_no_roles', 's3_other', 's3_invalid', 's3_boundary',
           's3_eligible_rows', 's3_applied_after_180s', 's3_altitude_median_after_180s', 'striker_eligible_altitude_median_after_180s')


def near_band(altitude):
    e = s3.HOLD_ALTITUDE_M - altitude
    return any(_near(e, b) for b in (s3.BAND_SMALL_M, -s3.BAND_SMALL_M, s3.BAND_LARGE_M, -s3.BAND_LARGE_M))


def _own(inp, row):
    me = [f for f in inp['friends'] if f['name'] == inp['own']]
    _need(len(me) == 1, 'own fighter not unique', row)
    return me[0]


def _eligible(inp, decision):
    """(a) が掛かるはずの行：S1の突破役で、S1が介入している（STRIKE・SEARCH）。"""
    strikers = decision.get('strikers')
    return (strikers is not None and inp['own'] in strikers and decision.get('intervenes') is True
            and decision.get('mode') in s3.INTERVENING_MODES)


def _check_hold(row, out, applied_alts):
    """(a) の1行。戻り値は pitch を土台（NN）の値へ戻した行。"""
    inp, nn, applied, decision = row['input'], row['nn_action'], row['applied_action'], row['decision']
    record = decision.get('s3')
    _need(record is not None, 'missing s3 record', row)
    out['s3_records'] += 1
    _need(record['nn_pitch'] == nn['pitch'], 's3 record does not hold the NN pitch', row)
    _need(applied['pitch'] == record['applied_pitch'], 'applied pitch differs from the s3 record', row)
    own = inp['own']
    strikers = decision.get('strikers')
    if str(record['reason']).startswith('invalid'):
        out['s3_invalid'] += 1
        _need(not record['applied'] and record['applied_pitch'] == nn['pitch'], 'invalid S3 evaluation must keep the NN pitch', row)
    elif record['reason'] in ('no legal snapshot', 'pitch action is not a pitch angle'):
        out['s3_other'] += 1
        _need(not record['applied'] and record['applied_pitch'] == nn['pitch'], 'S3 skipped must keep the NN pitch', row)
    else:
        altitude = -float(_own(inp, row)['p'][2])
        _need(record['altitude'] == altitude, 's3 altitude differs from the recorded own position', row)
        expected = s3.decide_hold(own, nn['pitch'], strikers, decision.get('mode'), decision.get('intervenes'), altitude, row['pitch_table'])
        got = {k: record[k] for k in ('applied', 'applied_pitch', 'command_deg', 'reason')}
        if got != expected:
            _need(near_band(altitude) and record['applied'] == expected['applied'] and record['reason'] == expected['reason'],
                  'S3 record differs from the pure reference: %r vs %r' % (record, expected), row)
            out['s3_boundary'] += 1
        if record['applied']:
            _need(_eligible(inp, decision) and inp.get('own_mws') is False, 'altitude hold outside the intervening striker rows', row)
            _need(0 <= record['applied_pitch'] < len(row['pitch_table']), 'altitude hold outside the pitch table', row)
            out['s3_applied'] += 1
            out['s3_changed'] += record['applied_pitch'] != nn['pitch']
            if inp['t'] >= AFTER_S:
                out['s3_applied_after_180s'] += 1
                applied_alts.append(altitude)
        else:
            _need(record['applied_pitch'] == nn['pitch'], 'pitch changed without S3', row)
            key = {'not a striker': 's3_not_striker', 'S1 not intervening': 's3_not_intervening', 'no S1 roles': 's3_no_roles'}.get(record['reason'], 's3_other')
            out[key] += 1
    return dict(row, applied_action=dict(applied, pitch=nn['pitch']))


def _check_q2(row, out):
    """Q2 の1行（q2_verify と同じ検査）。戻り値は target を Q2 の前の値へ戻した行。"""
    inp, applied, decision = row['input'], row['applied_action'], row['decision']
    record = decision.get('q2')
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
        me = _own(inp, row)
        enemies = [(tuple(p), tuple(v)) for p, v in inp['enemies']]
        expected = q2.decide(inp['own'], before, strikers, tuple(me['p']), tuple(me['v']), enemies, vr.MAX_ENEMY, is_escort_track)
        same = (record['applied'] == expected['applied'] and record['applied_target'] == expected['applied_target']
                and record['escort_track'] == expected['escort_track'] and record['reason'] == expected['reason'])
        a, b = record['closing'], expected['closing']
        if (a is None) != (b is None):
            same = False
        elif a is not None:
            same = same and abs(a - b) <= 1e-12 * max(1.0, abs(b))
        if not same:
            boundary = False
            if 1 <= before <= len(enemies):
                p, v = enemies[before - 1]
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
    return dict(row, applied_action=dict(applied, target=before))


def _check_escort(row, out):
    """E1(b) の1行（e1_verify と同じ検査で、上限を高度で決める）。戻り値は target を E1 の前の値へ戻した行。"""
    inp, applied, decision = row['input'], row['applied_action'], row['decision']
    record = decision.get('e1')
    _need(record is not None, 'missing e1 record', row)
    _need('altitude' in record and 'limit' in record, 'e1 record without the S3 altitude and limit', row)
    out['e1_records'] += 1
    before = record['nn_target']
    q1rec = decision.get('q1')
    _need(q1rec is not None and before == q1rec['applied_target'], 'e1 nn_target differs from the Q1 applied target', row)
    _need(applied['target'] == record['applied_target'], 'applied target differs from the e1 record', row)
    strikers = decision.get('strikers')
    if str(record['reason']).startswith('invalid'):
        out['e1_invalid'] += 1
        _need(not record['applied'] and record['applied_target'] == before, 'invalid E1 evaluation must keep the base target', row)
    elif record['reason'] == 'no legal snapshot':
        _need(False, 'E1 without a legal snapshot in an S1 row', row)
    else:
        me = _own(inp, row)
        altitude = -float(me['p'][2])
        _need(record['altitude'] == altitude, 'e1 altitude differs from the recorded own position', row)
        limit = s3.escort_range_limit(altitude)
        _need(record['limit'] == limit, 'e1 limit differs from the altitude rule', row)
        out['e1_high_limit_rows'] += limit == s3.HIGH_RANGE_M
        enemies = [(tuple(p), tuple(v)) for p, v in inp['enemies']]
        expected = s3.decide_escort(before, strikers, tuple(me['p']), enemies, vr.MAX_ENEMY, is_escort_track, limit)
        same = (record['applied'] == expected['applied'] and record['applied_target'] == expected['applied_target']
                and record['escort_track'] == expected['escort_track'] and record['reason'] == expected['reason'])
        a, b = record['range'], expected['range']
        if (a is None) != (b is None):
            same = False
        elif a is not None:
            same = same and abs(a - b) <= 1e-12 * max(1.0, abs(b))
        if not same:
            boundary = False
            if 1 <= before <= len(enemies):
                p, v = enemies[before - 1]
                boundary = near_escort_boundary(p, v) or _near(math.dist(me['p'], p), limit)
            _need(boundary, 'E1 record differs from the pure reference: %r vs %r' % (record, expected), row)
            out['e1_boundary'] += 1
        is_striker = bool(strikers) and inp['own'] in strikers
        if record['applied']:
            _need(record['applied_target'] == 0 and before >= 1, 'E1 must only set the target to 0', row)
            out['e1_applied'] += 1
            out['e1_striker_applied'] += is_striker
            out['e1_support_applied'] += bool(strikers) and not is_striker
        else:
            _need(record['applied_target'] == before, 'target changed without E1', row)
            beyond = bool(record['escort_track']) and record['range'] is not None and record['range'] > s3.LOW_RANGE_M
            out['e1_kept_beyond_40km'] += beyond
            out['e1_striker_kept_beyond_40km'] += beyond and is_striker
        out['e1_kept_within'] += record['reason'] == 'escort within range'
        out['e1_escort_target_rows'] += bool(record['escort_track'])
    return dict(row, applied_action=dict(applied, target=before))


def check_match(rows, arm, switch_time=630.0):
    """1試合ぶんの行を検査する。arm は 'Q2'（土台：S3の記録が無く、E1は40km、pitch はNNのまま）か 'S3'。違反があれば Violation。
    戻り値は土台の集計（Q2の腕は q2_verify.check_match(·,'Q2')、S3の腕は同じ鍵を自前の再計算で）にS3の集計を足したもの。"""
    if arm not in ('Q2', 'S3'):
        raise ValueError(arm)
    rows = list(rows)
    out = dict.fromkeys(S3_KEYS, 0)
    eligible_alts = []
    applied_alts = []
    for row in rows:
        inp, decision = row['input'], row['decision']
        if _eligible(inp, decision):
            out['s3_eligible_rows'] += 1
            if inp['t'] >= AFTER_S:
                eligible_alts.append(-float(_own(inp, row)['p'][2]))
    out['striker_eligible_altitude_median_after_180s'] = statistics.median(eligible_alts) if eligible_alts else None
    if arm == 'Q2':
        for row in rows:
            decision = row['decision']
            _need(decision.get('s3') is None, 's3 record in the Q2 baseline', row)
            _need('limit' not in (decision.get('e1') or {}), 'altitude limit in the Q2 baseline', row)
            _need(row['applied_action']['pitch'] == row['nn_action']['pitch'], 'pitch changed in the Q2 baseline', row)
        out['s3_altitude_median_after_180s'] = None
        extra = dict.fromkeys(('e1_high_limit_rows', 'e1_kept_beyond_40km', 'e1_striker_kept_beyond_40km'), 0)
        return dict(q2_verify.check_match(rows, 'Q2'), **extra, **out, s3_applied_altitudes_after_180s=[])
    counts = dict.fromkeys(q2_verify.Q2_KEYS + E1_KEYS, 0)
    base_rows = []
    for row in rows:
        row = _check_hold(row, out, applied_alts)
        row = _check_q2(row, counts)
        row = _check_escort(row, counts)
        base_rows.append(row)
    out['s3_altitude_median_after_180s'] = statistics.median(applied_alts) if applied_alts else None
    return dict(l2_verify.check_match(base_rows, 'L2', switch_time), **counts, **out, s3_applied_altitudes_after_180s=applied_alts)
