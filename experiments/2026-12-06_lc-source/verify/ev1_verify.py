"""EV1（前から来た誘導弾には、機首側へ寄せて回避する）のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「自機MWSが作動している行だけ、誘導弾が機首の±45°以内から来たなら、回避のずらしを機首側へ45°寄せた番号にする差し替え」が設計どおりにだけ起き、
その下の土台（L2：切り替え630秒の守り役・Q1・W2・W1・D2）も規則どおりかを、全行の再計算で確かめる。
設計: experiments/2026-12-05_ev1-design/design.md 1章。根拠: experiments/2026-12-04_random-trial-mining/result.md 結果1。

腕（arm）は 'EVL' だけ（L2＋EV1）。adapterの順は、L2までのすべての規則の後に EV1（最後）。行の記録は：
- decision['ev1']=dict(applied, nn_turn, applied_turn, away, tracks, reason)。nn_turn は EV1 の前の turn（L2までの規則の後）、applied_turn は EV1 の後。
- 期待値は ev1_reference.decide(記録した自機MWSの航跡の方向 mws_directions, 自機の機首の方位 body_yaw, nn_turn, evasion_turn_table)。
  方向・方位・表は probe が deploy の後に同じ自機の値から記録したもの（adapterが使った値と同じ）。
- 食い違いを境界として受け入れるのは、|背にする方位| が135°の区切りの丸め範囲にある行か、背にする方位が 0・±180° の丸め範囲にある行
  （sign の向き）で、かつ記録が自分自身と矛盾しない（applied なら端の番号と当てた理由、そうでなければ nn_turn のまま）ときだけ。away の値は 1e-9 rad まで。
- EV1 が当たった行は自機MWSが作動している行（合法入力の own_mws が真、方向が1本以上）だけで、turn 以外は変えない。
- applied_action['turn']・decision['applied_turn'] は ev1 の記録の applied_turn と一致しなければならない。
検査の後、turn と decision['applied_turn'] を EV1 の前の値（nn_turn）へ戻し、ev1 の記録を除いた行を l2_verify.check_match(·,'L2',630.0) へ渡す。
仕組みの確認の値として、試合ごとに ev1 の applied 行の数（と turn が変わった行の数）を返す。"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers', HERE/'verify'):
    if (_place/'ev1_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('ev1_reference.py must sit next to ev1_verify.py or in helpers/ or verify/')
import ev1_reference as ev1
import l2_verify
import verify_reference as vr

Violation = vr.Violation
_need = vr._need
L2_SWITCH_S = 630.0
AWAY_TOLERANCE = 1e-9
EV1_KEYS = ('ev1_records', 'ev1_applied', 'ev1_changed', 'ev1_no_mws', 'ev1_not_front', 'ev1_degenerate', 'ev1_other', 'ev1_invalid', 'ev1_boundary',
            'ev1_mws_rows', 'ev1_front_episodes')
APPLIED_REASON = 'front missile: evade toward the nose'
NOT_APPLIED = ('no own MWS', 'missile not from the front', 'degenerate MWS direction', 'no unique evasion table entry')


def near_boundary(away):
    """|away| が135°の区切り、または away が 0・±180°（sign の向き）の丸め範囲にあるか。"""
    if away is None:
        return False
    front = math.radians(ev1.FRONT_DEG)
    return abs(abs(away) - front) <= 1e-9 or abs(away) <= 1e-12 or abs(abs(away) - math.pi) <= 1e-12


def _consistent(record, table):
    """記録が自分自身と矛盾しないか（境界の行で受け入れる条件）。"""
    if record['applied']:
        return record['reason'] == APPLIED_REASON and record['applied_turn'] in (0, len(table) - 1) and \
            abs(abs(table[record['applied_turn']]) - math.radians(ev1.OFFSET_DEG)) <= ev1.TABLE_TOLERANCE
    return record['applied_turn'] == record['nn_turn'] and record['reason'] == 'missile not from the front'


def _same_away(a, b):
    if a is None or b is None:
        return a is None and b is None
    return abs(math.atan2(math.sin(a - b), math.cos(a - b))) <= AWAY_TOLERANCE


def _check_evasion(row, out, previous):
    """ev1 の1行。戻り値は turn と decision['applied_turn'] を EV1 の前の値へ戻し、ev1 の記録を除いた行。"""
    inp, applied, decision = row['input'], row['applied_action'], row['decision']
    record = decision.get('ev1')
    _need(record is not None, 'missing ev1 record', row)
    for k in ('applied', 'nn_turn', 'applied_turn', 'away', 'tracks', 'reason'):
        _need(k in record, 'ev1 record lacks %s' % k, row)
    out['ev1_records'] += 1
    before = record['nn_turn']
    table = row['evasion_turn_table']
    _need(isinstance(before, int) and not isinstance(before, bool) and 0 <= before < len(table), 'ev1 nn_turn outside the table', row)
    _need(applied['turn'] == record['applied_turn'], 'applied turn differs from the ev1 record', row)
    _need(decision['applied_turn'] == record['applied_turn'], 'decision applied_turn differs from the ev1 record', row)
    directions = row['mws_directions']
    mws = bool(directions)
    out['ev1_mws_rows'] += mws
    _need(mws == bool(inp.get('own_mws')), 'MWS directions disagree with the legal own_mws flag', row)
    reason = str(record['reason'])
    if reason.startswith('invalid'):
        out['ev1_invalid'] += 1
        _need(not record['applied'] and record['applied_turn'] == before, 'invalid EV1 evaluation must keep the previous turn', row)
    else:
        expected = ev1.decide(directions, row['body_yaw'], before, table)
        keys = ('applied', 'applied_turn', 'tracks', 'reason')
        same = {k: record[k] for k in keys} == {k: expected[k] for k in keys} and _same_away(record['away'], expected['away'])
        if not same:
            _need(near_boundary(expected['away']) and record['tracks'] == expected['tracks'] and _same_away(record['away'], expected['away'])
                  and _consistent(record, table),
                  'EV1 record differs from the pure reference: %r vs %r' % (record, expected), row)
            out['ev1_boundary'] += 1
        if record['applied']:
            _need(mws and inp.get('own_mws') is True, 'EV1 outside the rows where the own MWS is active', row)
            out['ev1_applied'] += 1
            out['ev1_changed'] += record['applied_turn'] != before
            if not previous.get(inp['own']):
                out['ev1_front_episodes'] += 1
        else:
            _need(record['applied_turn'] == before, 'turn changed without EV1', row)
            key = {'no own MWS': 'ev1_no_mws', 'missile not from the front': 'ev1_not_front', 'degenerate MWS direction': 'ev1_degenerate'}.get(reason, 'ev1_other')
            _need(reason in NOT_APPLIED, 'unknown EV1 reason %r' % reason, row)
            out[key] += 1
    previous[inp['own']] = bool(record['applied'])
    stripped = {k: v for k, v in decision.items() if k != 'ev1'}
    stripped['applied_turn'] = before
    return dict(row, applied_action=dict(applied, turn=before), decision=stripped)


def check_match(rows, arm='EVL'):
    """1試合ぶんの行を検査する（arm は 'EVL' だけ）。違反があれば Violation。戻り値は l2_verify.check_match(·,'L2',630.0) の集計に EV1 の集計を足したもの。"""
    if arm != 'EVL':
        raise ValueError(arm)
    rows = list(rows)
    out = dict.fromkeys(EV1_KEYS, 0)
    previous = {}
    base_rows = [_check_evasion(row, out, previous) for row in rows]
    base = l2_verify.check_match(base_rows, 'L2', L2_SWITCH_S)
    assert not set(base) & set(out)
    return dict(base, **out)
