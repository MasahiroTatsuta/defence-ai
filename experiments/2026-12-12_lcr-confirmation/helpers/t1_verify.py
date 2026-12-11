"""T1（高い相手機が近い間だけ突破役を降ろす）のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「S3(a)の高度保持が当たった行（介入中の突破役）だけ、相手護衛と識別できない高い航跡（3次元距離80km以内・高度6,000m以上）があれば、
pitch を高度6,000m保持の指令にする差し替え」が設計どおりにだけ起き、その下の土台（G2H：守り役の高度保持・S3(a)・Q2・E1(b)・L2〈切り替え0秒〉・Q1・W2・W1・D2）
も規則どおりかを、全行の再計算で確かめる。設計: experiments/2026-12-05_v3-design/design.md 1章。

腕（arm）は 'T1' だけ（G2H＋T1）。adapterの順は S3(a) → T1 → G2H。行の記録は：
- decision['t1']=dict(applied, s3_pitch, applied_pitch, threats, nearest_range, nearest_altitude, altitude, command_deg, reason)。
  s3_pitch は T1 の前の pitch（decision['s3'] の applied_pitch）、applied_pitch は T1 の後の pitch。
- decision['g2'] の nn_pitch は G2H の前の pitch＝t1 の applied_pitch。applied_action['pitch'] は g2 の applied_pitch。
- 期待値は t1_reference.decide(s3 の applied is True, s3_pitch, 自機の位置, 航跡, s1_reference.is_escort_track, pitch表)。
  食い違いを境界として受け入れるのは、自機の高度が降下の保持高度の区切りの丸め範囲にある行か、距離80km・高度6,000m・護衛の識別の閾値が
  丸め範囲で同点になりうる航跡がある行で、かつ記録が自分自身と矛盾しない（applied なら指令と番号が自機の高度から決まる値）ときだけ。
- T1が当たった行では G2H は当たらない（突破役は守り役でない）。T1 は pitch だけを変える。
検査の後、pitch と g2 の記録の nn_pitch（G2Hが当たっていない行は applied_pitch も）を T1 の前の値へ戻し、t1 の記録を除いた行を
g2_verify.check_match(·,'G2H') へ渡す。仕組みの確認の値として、試合ごとに t1 の applied 行の数を返す。"""
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers', HERE/'verify'):
    if (_place/'t1_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('t1_reference.py must sit next to t1_verify.py or in helpers/ or verify/')
import t1_reference as t1
import g2_verify
import verify_reference as vr
from w1_verify import near_escort_boundary
from s1_reference import is_escort_track

Violation = vr.Violation
_need = vr._need
_near = vr._near
AFTER_S = 180.0
T1_KEYS = ('t1_records', 't1_applied', 't1_changed', 't1_not_s3', 't1_no_threat', 't1_other', 't1_invalid', 't1_boundary', 't1_s3_rows',
           't1_applied_after_180s', 't1_altitude_median_when_applied', 't1_threat_tracks_when_applied')
APPLIED_REASON = 'striker descends under a high threat'


def near_band(altitude):
    e = t1.DESCENT_ALTITUDE_M - altitude
    return any(_near(e, b) for b in (t1.BAND_SMALL_M, -t1.BAND_SMALL_M, t1.BAND_LARGE_M, -t1.BAND_LARGE_M))


def near_threat_boundary(own_p, enemies):
    """距離80km・高度6,000m・護衛の識別の閾値が丸め誤差の範囲で同点になりうる航跡があるか。"""
    for p, v in enemies:
        if not all(math.isfinite(float(x)) for x in (*p, *v)):
            continue
        rng = math.sqrt(sum((float(p[j]) - float(own_p[j])) ** 2 for j in range(3)))
        if _near(rng, t1.THREAT_RANGE_M) or _near(-float(p[2]), t1.THREAT_ALTITUDE_M) or near_escort_boundary(p, v):
            return True
    return False


def _own(inp, row):
    me = [f for f in inp['friends'] if f['name'] == inp['own']]
    _need(len(me) == 1, 'own fighter not unique', row)
    return me[0]


def _consistent(record, before, altitude, table):
    """記録が自分自身と矛盾しないか（境界の行で受け入れる条件）。"""
    if record['applied']:
        return (record['reason'] == APPLIED_REASON and isinstance(record['threats'], int) and record['threats'] >= 1
                and record['command_deg'] == t1.pitch_command_deg(altitude) and record['applied_pitch'] == t1.pitch_index(table, altitude))
    return record['applied_pitch'] == before and record['reason'] in ('no high threat', 'no unique pitch table entry', 'non-finite altitude')


def _check_descent(row, out, applied_alts):
    """t1 の1行。戻り値は pitch と g2 の記録を T1 の前の値へ戻し、t1 の記録を除いた行。"""
    inp, applied, decision = row['input'], row['applied_action'], row['decision']
    record = decision.get('t1')
    _need(record is not None, 'missing t1 record', row)
    g2rec = decision.get('g2')
    _need(g2rec is not None, 'missing g2 record in the T1 arm', row)
    s3rec = decision.get('s3')
    _need(s3rec is not None, 'missing s3 record in the T1 arm', row)
    out['t1_records'] += 1
    before = s3rec['applied_pitch']
    _need(record['s3_pitch'] == before, 't1 record does not hold the pitch after S3(a)', row)
    _need(g2rec['nn_pitch'] == record['applied_pitch'], 'g2 record does not hold the pitch after T1', row)
    s3_applied = s3rec.get('applied') is True
    out['t1_s3_rows'] += s3_applied
    reason = str(record['reason'])
    if reason.startswith('invalid'):
        out['t1_invalid'] += 1
        _need(not record['applied'] and record['applied_pitch'] == before, 'invalid T1 evaluation must keep the previous pitch', row)
    elif reason in ('no legal snapshot', 'pitch action is not a pitch angle'):
        out['t1_other'] += 1
        _need(not record['applied'] and record['applied_pitch'] == before, 'T1 skipped must keep the previous pitch', row)
    else:
        own_p = tuple(float(x) for x in _own(inp, row)['p'])
        enemies = [(tuple(p), tuple(v)) for p, v in inp['enemies']]
        table = row['pitch_table']
        expected = t1.decide(s3_applied, before, own_p, enemies, is_escort_track, table)
        keys = ('applied', 'applied_pitch', 'threats', 'nearest_range', 'nearest_altitude', 'altitude', 'command_deg', 'reason')
        got = {k: record[k] for k in keys}
        if got != {k: expected[k] for k in keys}:
            altitude = -own_p[2]
            _need((near_band(altitude) or near_threat_boundary(own_p, enemies)) and s3_applied and _consistent(record, before, altitude, table),
                  'T1 record differs from the pure reference: %r vs %r' % (record, expected), row)
            out['t1_boundary'] += 1
        if record['applied']:
            strikers = decision.get('strikers')
            _need(s3_applied and strikers is not None and inp['own'] in strikers and inp.get('own_mws') is False,
                  'descent outside the rows where S3(a) holds the striker', row)
            _need(0 <= record['applied_pitch'] < len(table), 'descent outside the pitch table', row)
            _need(g2rec.get('applied') is not True, 'T1 and G2H on the same row', row)
            out['t1_applied'] += 1
            out['t1_changed'] += record['applied_pitch'] != before
            out['t1_threat_tracks_when_applied'] += record['threats']
            applied_alts.append(-own_p[2])
            out['t1_applied_after_180s'] += inp['t'] >= AFTER_S
        else:
            _need(record['applied_pitch'] == before, 'pitch changed without T1', row)
            key = {'S3(a) not applied': 't1_not_s3', 'no high threat': 't1_no_threat'}.get(reason, 't1_other')
            out[key] += 1
    stripped = {k: v for k, v in decision.items() if k != 't1'}
    if g2rec.get('applied') is True:
        stripped['g2'] = dict(g2rec, nn_pitch=before)
        restored = applied
    else:
        _need(applied['pitch'] == record['applied_pitch'], 'applied pitch differs from the t1 record', row)
        stripped['g2'] = dict(g2rec, nn_pitch=before, applied_pitch=before)
        restored = dict(applied, pitch=before)
    return dict(row, applied_action=restored, decision=stripped)


def check_match(rows, arm='T1'):
    """1試合ぶんの行を検査する（arm は 'T1' だけ）。違反があれば Violation。戻り値は g2_verify.check_match(·,'G2H') の集計に T1 の集計を足したもの。"""
    if arm != 'T1':
        raise ValueError(arm)
    rows = list(rows)
    out = dict.fromkeys(T1_KEYS, 0)
    applied_alts = []
    base_rows = [_check_descent(row, out, applied_alts) for row in rows]
    out['t1_altitude_median_when_applied'] = statistics.median(applied_alts) if applied_alts else None
    base = g2_verify.check_match(base_rows, 'G2H')
    assert not set(base) & set(out)
    return dict(base, **out)
