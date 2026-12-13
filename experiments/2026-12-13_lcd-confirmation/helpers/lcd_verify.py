"""LCD（LCR＋上昇の遅れ、experiments/2026-12-13_lcd-design）の deploy の行の規則の全行再計算。
LCR の検査（lcr_verify）の写しで、HR(a) の段に上昇の遅れを足したもの（ほかの段・つなぎ方は lcr_verify と同じ）。順に RC → PD → HR → E2 → HG → L2。
上昇の遅れ：gate の行で s3_reference.decide_hold が当たる（S1 が介入している突破役）行のうち、経過時刻がこの機体の引き金の時刻＋60秒より前の行
（hr_reference.climb_ready が False）は、hr_hold が dict(applied=False, nn_pitch=pre, applied_pitch=pre, altitude=自機の高度, command_deg=None, reason='climb delay')
で pitch が変わっていないこと。60秒以降の行は lcr_verify と同じ（'climb delay' は拒否）。以下は lcr_verify の説明（LCR の部分）。
- RC・PD：lch_verify と同じ（RC は実際の行の target〈HR が30〜60kmの相手護衛の航跡を残した行を含む〉と発射で検査する）。
- HR（この中で書いた段。hr_reference・s3_reference の純粋な判定と照合）：
  gate：decision['hr'] が hr_reference.gate(decision['hg'], 240) と一致（hg の記録そのものは後の HG の段が航跡から再計算して照合する）。
  (b)：e1 の記録は E2 の形＋自機の altitude。altitude は記録した合法入力の自機の高度、上限は hr_reference.escort_limit(gate, 高度, 30km)。
       上限が60kmの行は s3_reference.decide_escort(·, 60km) と照合し（相手護衛の識別の閾値・距離60kmの丸め範囲だけ「境界」として受け入れる）、
       同じ入力の30kmの判定（E2 の形）へ置き換えて次へ渡す。上限が30kmの行は altitude を除くだけ。行動の target は E2 の形の値にする。
  (a)：decision['hr_hold'] の nn_pitch は HG の高度保持の後の pitch（g2 があればその applied_pitch、無ければ NN の pitch）。gate でない行は
       reason 'not gated' で変えない。gate の行は s3_reference.decide_hold と照合（S3 と同じく高度の区切りの丸め範囲だけ境界）。pitch を nn_pitch へ戻す。
  hr・hr_hold の記録を除いた行を E2 の段へ渡す。
- E2・HG・L2：lch_verify と同じ。
戻り値は各検査器の集計に HR の集計を足したもの。HR の集計の hr_hold_altitudes_after_trigger_180 は、高度保持が当たった行のうち、
その機体の引き金の時刻＋180秒以降の行の自機の高度の一覧（判定の仕組みの確認 (c) に使う）。"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import hr_reference as hr
import lc_verify
import lch_verify
import l2_verify
import s3_reference as s3
import verify_reference as vr
from s1_reference import is_escort_track
from w1_verify import near_escort_boundary

Violation = vr.Violation
_need = vr._need
_near = vr._near
L2_SWITCH_S = lch_verify.L2_SWITCH_S
DEADLINE_S = 240.0
CLIMB_DELAY_S = 60.0
BASE_RANGE_M = 30000.0
CHAIN = ('RC', 'PD', 'HR', 'E2', 'HG')
GATE_KEYS = {'gated', 'trigger_time', 'deadline', 'reason'}
HOLD_KEYS = {'applied', 'nn_pitch', 'applied_pitch', 'altitude', 'command_deg', 'reason'}
E2_RECORD_KEYS = {'applied', 'nn_target', 'applied_target', 'range', 'escort_track', 'reason', 'limit'}
HR_KEYS = ('hr_records', 'hr_gated_rows', 'hr_gate_invalid', 'hr_high_limit_rows', 'hr_escort_boundary', 'hr_target_restored', 'hr_restored_launch_rows',
           'hr_hold_applied', 'hr_hold_changed', 'hr_hold_not_gated', 'hr_hold_not_striker', 'hr_hold_not_intervening', 'hr_hold_no_roles',
           'hr_hold_other', 'hr_hold_invalid', 'hr_hold_boundary', 'hr_hold_delayed')
assert hr.HIGH_ALTITUDE_M == s3.HIGH_ALTITUDE_M and hr.HIGH_RANGE_M == s3.HIGH_RANGE_M and hr.DEADLINE_S == DEADLINE_S and hr.CLIMB_DELAY_S == CLIMB_DELAY_S


def near_band(altitude):
    e = s3.HOLD_ALTITUDE_M - altitude
    return any(_near(e, b) for b in (s3.BAND_SMALL_M, -s3.BAND_SMALL_M, s3.BAND_LARGE_M, -s3.BAND_LARGE_M))


def _own(inp, row):
    me = [f for f in inp['friends'] if f['name'] == inp['own']]
    _need(len(me) == 1, 'own fighter not unique', row)
    return me[0]


def _eligible(inp, decision):
    strikers = decision.get('strikers')
    return (strikers is not None and inp['own'] in strikers and decision.get('intervenes') is True
            and decision.get('mode') in s3.INTERVENING_MODES)


def _gate(row, out):
    decision = row['decision']
    record = decision.get('hr')
    _need(record is not None, 'missing hr record', row)
    _need(set(record) == GATE_KEYS, 'hr record keys differ: %r' % sorted(record), row)
    out['hr_records'] += 1
    try:
        expected = hr.gate(decision.get('hg'), DEADLINE_S)
    except ValueError:
        _need(record['gated'] is False and str(record['reason']).startswith('invalid'), 'hr gate must be invalid for a malformed hg record', row)
        out['hr_gate_invalid'] += 1
        return record, False
    _need(record == expected and type(record['gated']) is bool, 'hr gate differs from the pure reference: %r vs %r' % (record, expected), row)
    out['hr_gated_rows'] += expected['gated']
    return record, expected['gated']


def _escort(row, gated, out):
    """(b) の1行。戻り値は E2 の形の e1 の記録。"""
    inp, applied, decision = row['input'], row['applied_action'], row['decision']
    record = decision.get('e1')
    _need(record is not None, 'missing e1 record', row)
    _need(set(record) == E2_RECORD_KEYS | {'altitude'}, 'e1 record keys differ from HR: %r' % sorted(record), row)
    _need(applied['target'] == record['applied_target'], 'applied target differs from the e1 record', row)
    plain = {k: v for k, v in record.items() if k != 'altitude'}
    reason = str(record['reason'])
    if reason.startswith('invalid') or reason == 'no legal snapshot':
        _need(record['altitude'] is None, 'e1 altitude must be None when E1 is not evaluated', row)
        return plain
    me = _own(inp, row)
    altitude = -float(me['p'][2])
    _need(record['altitude'] == altitude, 'e1 altitude differs from the recorded own position', row)
    limit = hr.escort_limit(gated, altitude, BASE_RANGE_M)
    _need(record['limit'] == limit and not isinstance(record['limit'], bool), 'e1 limit differs from the HR rule: %r vs %r' % (record['limit'], limit), row)
    if limit == BASE_RANGE_M:
        return plain
    out['hr_high_limit_rows'] += 1
    before = record['nn_target']
    strikers = decision.get('strikers')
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
        if isinstance(before, int) and 1 <= before <= len(enemies):
            p, v = enemies[before - 1]
            boundary = near_escort_boundary(p, v) or _near(math.dist(me['p'], p), limit)
        _need(boundary, 'HR(b) record differs from the pure reference: %r vs %r' % (record, expected), row)
        out['hr_escort_boundary'] += 1
    if record['applied']:
        _need(record['applied_target'] == 0 and before >= 1, 'HR(b) must only set the target to 0', row)
    else:
        _need(record['applied_target'] == before, 'target changed without HR(b)', row)
    base = s3.decide_escort(before, strikers, tuple(me['p']), enemies, vr.MAX_ENEMY, is_escort_track, BASE_RANGE_M)
    e2 = dict(applied=base['applied'], nn_target=before, applied_target=base['applied_target'], range=base['range'],
              escort_track=base['escort_track'], reason=base['reason'], limit=BASE_RANGE_M)
    if e2['applied_target'] != record['applied_target']:
        _need(e2['applied_target'] == 0 and record['applied_target'] == before and record['reason'] == 'escort within range',
              'HR(b) may only keep an escort target that E2 would hold', row)
        out['hr_target_restored'] += 1
        out['hr_restored_launch_rows'] += bool(row.get('launch_flag'))
    return e2


def _hold(row, gate_record, gated, out, after_trigger, after_trigger_240):
    """(a) の1行。戻り値は HR(a) の前の pitch。"""
    inp, applied, decision = row['input'], row['applied_action'], row['decision']
    record = decision.get('hr_hold')
    _need(record is not None, 'missing hr_hold record', row)
    _need(set(record) == HOLD_KEYS, 'hr_hold record keys differ: %r' % sorted(record), row)
    g2rec = decision.get('g2')
    pre = g2rec['applied_pitch'] if g2rec is not None else row['nn_action']['pitch']
    _need(record['nn_pitch'] == pre, 'hr_hold nn_pitch differs from the pitch after the HG hold', row)
    _need(applied['pitch'] == record['applied_pitch'], 'applied pitch differs from the hr_hold record', row)
    reason = str(record['reason'])
    keep = lambda: _need(not record['applied'] and record['applied_pitch'] == pre, 'HR(a) skipped must keep the pitch', row)
    if reason.startswith('invalid'):
        keep();out['hr_hold_invalid'] += 1
    elif not gated:
        _need(record == dict(applied=False, nn_pitch=pre, applied_pitch=pre, altitude=None, command_deg=None, reason='not gated'),
              'HR(a) outside the gate', row)
        out['hr_hold_not_gated'] += 1
    elif reason in ('no legal snapshot', 'pitch action is not a pitch angle'):
        keep();out['hr_hold_other'] += 1
    else:
        altitude = -float(_own(inp, row)['p'][2])
        _need(record['altitude'] == altitude, 'hr_hold altitude differs from the recorded own position', row)
        expected = s3.decide_hold(inp['own'], pre, decision.get('strikers'), decision.get('mode'), decision.get('intervenes'), altitude, row['pitch_table'])
        if expected['applied'] and not hr.climb_ready(gate_record, float(inp['t']), CLIMB_DELAY_S):
            # LCD：引き金＋60秒より前は上がらない（pitch は HR(a) の前のまま）。
            _need(record == dict(applied=False, nn_pitch=pre, applied_pitch=pre, altitude=altitude, command_deg=None, reason='climb delay'),
                  'HR(a) before the climb delay must keep the pitch: %r' % (record,), row)
            _need(_eligible(inp, decision) and inp.get('own_mws') is False, 'climb delay outside the intervening striker rows', row)
            out['hr_hold_delayed'] += 1
            return pre
        got = {k: record[k] for k in ('applied', 'applied_pitch', 'command_deg', 'reason')}
        if got != expected:
            _need(near_band(altitude) and record['applied'] == expected['applied'] and record['reason'] == expected['reason'],
                  'HR(a) record differs from the pure reference: %r vs %r' % (record, expected), row)
            out['hr_hold_boundary'] += 1
        if record['applied']:
            _need(_eligible(inp, decision) and inp.get('own_mws') is False, 'HR(a) outside the intervening striker rows', row)
            _need(0 <= record['applied_pitch'] < len(row['pitch_table']), 'HR(a) outside the pitch table', row)
            out['hr_hold_applied'] += 1
            out['hr_hold_changed'] += record['applied_pitch'] != pre
            if float(inp['t']) >= float(gate_record['trigger_time']) + 180.0:
                after_trigger.append(altitude)
            if float(inp['t']) >= float(gate_record['trigger_time']) + CLIMB_DELAY_S + 180.0:
                after_trigger_240.append(altitude)
        else:
            _need(record['applied_pitch'] == pre, 'pitch changed without HR(a)', row)
            key = {'not a striker': 'hr_hold_not_striker', 'S1 not intervening': 'hr_hold_not_intervening', 'no S1 roles': 'hr_hold_no_roles'}.get(reason, 'hr_hold_other')
            out[key] += 1
    return pre


def check_hr(rows, onward):
    """HR の段：rows を検査し、HR の前の形（LCH の形）にして onward(rows) へ渡す。戻り値は HR の集計。"""
    out = dict.fromkeys(HR_KEYS, 0)
    after_trigger = []
    after_trigger_240 = []
    next_rows = []
    for row in rows:
        gate_record, gated = _gate(row, out)
        e2 = _escort(row, gated, out)
        pre = _hold(row, gate_record, gated, out, after_trigger, after_trigger_240)
        decision = {k: v for k, v in row['decision'].items() if k not in ('hr', 'hr_hold')}
        decision['e1'] = e2
        next_rows.append(dict(row, applied_action=dict(row['applied_action'], target=e2['applied_target'], pitch=pre), decision=decision))
    onward(next_rows)
    return dict(out, hr_hold_altitudes_after_trigger_180=after_trigger, hr_hold_altitudes_after_trigger_240=after_trigger_240)


def check_match(rows, nn_rnorms, nn_missiles):
    """1試合ぶんの LCD の deploy の行を検査する。違反があれば Violation。nn_rnorms・nn_missiles は lch_verify と同じ。"""
    rows = list(rows)
    for row in rows:
        if row.get('kind', 'deploy') != 'deploy':
            raise Violation('only deploy rows are expected in the LCD chain')
        decision = row['decision']
        for key in ('e1', 'pd', 'rc', 'hg', 'hr', 'hr_hold'):
            if key not in decision:
                raise Violation('%s record missing in the LCD arm (t=%r own=%r)' % (key, row['input'].get('t'), row['input'].get('own')))
        if any(k in decision for k in ('ev1', 't1')) or decision.get('s3') is not None:
            raise Violation('EV1/T1/S3 record in the LCD arm')
    extras = {'RC': nn_rnorms, 'PD': nn_missiles}

    def call(i, current):
        if i == len(CHAIN):
            return l2_verify.check_match(current, 'L2', L2_SWITCH_S)
        factor = CHAIN[i]
        collected = {}

        def onward(next_rows):
            collected['next'] = call(i + 1, next_rows)
            return {}

        if factor == 'HR':
            own = check_hr(current, onward)
        else:
            module = lch_verify._copy(factor)
            module.l2_verify = lch_verify._Next(onward)
            try:
                if factor in ('E2', 'HG'):
                    own = module.check_match(current, lch_verify.ARMS[factor])
                else:
                    own = module.check_match(current, lch_verify.ARMS[factor], extras[factor])
            finally:
                module.l2_verify = l2_verify
        if 'next' not in collected:
            raise Violation('the %s verifier did not hand rows on' % factor)
        return lc_verify._merge(collected['next'], own, factor)

    return call(0, rows)
