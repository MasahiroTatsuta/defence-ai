"""P1のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「target と（支援機の）turn の差し替えが設計どおりにだけ起きたか」を再計算で確かめる。turnの機体基準への変換はs1_checkが確かめる。verify.py / s1_check.py へ組み込んで使う。

行の形（S1/S2の s1_legal.jsonl と同じ。P1で増えるのは decision['p1'] だけ）：
  dict(input=dict(t, own, friends=[dict(name,p,v,ammo)], escort=dict(p,...), enemies=[[p,v],...], own_mws),
       nn_action=dict(turn,pitch,target,shotInterval,shotThreshold), applied_action=同じ鍵,
       decision=dict(mode, intervenes, strikers, ..., p1=dict(applied, nn_target, applied_target, track_index, bearing, reason, nn_turn, applied_turn[, body_relative_bearing])))
turnの検査（S1の参照との一致・機体基準への変換）は既存のS1検査に任せ、ここでは扱わない。
HostのPythonとKaggleのPythonでは math.hypot の丸めが1ulp違うことがあるので、閾値（x=0・接近150m/s・50km）や
担当・最寄りの比較がほぼ同点（相対1e-9以内）の行で参照と食い違ったときだけ「境界」として数え、Agentの記録を受け入れる。境界でない食い違いは違反。"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'p1_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('p1_reference.py must sit next to verify_reference.py or in helpers/')
import p1_reference as p1

OTHER_KEYS = ('pitch', 'shotInterval', 'shotThreshold')
MAX_ENEMY = 5          # 提出ZIPの agent_config.json / config.json の maxEnemyNum
REL = 1e-9


class Violation(AssertionError):
    pass


def _need(condition, message, row):
    if not condition:
        raise Violation('%s (t=%r own=%r)' % (message, row['input']['t'], row['input']['own']))


def _near(a, b):
    return abs(a - b) <= REL * max(1.0, abs(a), abs(b))


def near_boundary(friends, strikers, escort_p, enemies):
    """閾値・担当の比較・最寄りの比較が丸め誤差の範囲で同点になりうる行か。"""
    support = [p for n, p in friends if strikers is None or n not in strikers]
    dists = []
    for k in range(min(len(enemies), MAX_ENEMY)):
        p, v = enemies[k]
        dx, dy = escort_p[0] - p[0], escort_p[1] - p[1]
        d = math.hypot(dx, dy)
        if d > 0 and _near((v[0] * dx + v[1] * dy) / d, p1.CLOSING_MIN_MPS):
            return True
        if _near(p[0], p1.OWN_HALF_X_MAX_M):
            return True
        rs = sorted(math.hypot(p[0] - q[0], p[1] - q[1]) for q in support)
        if any(_near(r, p1.ENGAGE_RANGE_M) for r in rs) or any(_near(a, b) for a, b in zip(rs, rs[1:])):
            return True
        dists += rs
    dists.sort()
    return any(_near(a, b) for a, b in zip(dists, dists[1:]))


def _angle(x):
    return math.atan2(math.sin(x), math.cos(x))


def check_match(rows, arm, decide=None):
    """1試合ぶんの行を検査する。arm は 'S1a'（基準：P1の記録が無く target を変えない）か 'P1'。違反があれば Violation。
    decide：担当の決め方（既定はP1の p1.decide、D2では d2_reference.decide）。P1以外の決め方のときは、P1の決め方では担当にならない担当の行を dual_extra に数える。"""
    if arm not in ('S1a', 'P1'):
        raise ValueError(arm)
    out = dict(rows=0, p1_records=0, striker=0, no_roles=0, own_mws=0, unknown_mws=0, no_incoming=0, other_assigned=0, beyond=0,
               engaged=0, retargeted=0, retargeted_from_no_target=0, turned=0, invalid=0, boundary=0, other=0, dual_extra=0)
    decider = p1.decide if decide is None else decide
    last_t = {}
    for row in rows:
        inp, nn, applied, decision = row['input'], row['nn_action'], row['applied_action'], row['decision']
        own, t = inp['own'], inp['t']
        _need(own not in last_t or t > last_t[own], 'rows are not in time order per fighter', row)
        last_t[own] = t
        out['rows'] += 1
        _need(set(applied) == set(nn), 'action keys changed', row)
        for key in OTHER_KEYS:  # pitch・射撃間隔・射撃閾値は変えない
            _need(applied.get(key) == nn.get(key), '%s changed' % key, row)
        if arm == 'S1a':
            _need('p1' not in decision, 'P1 record in the S1a baseline', row)
            _need(applied['target'] == nn['target'], 'target changed in the S1a baseline', row)
            continue
        record = decision.get('p1')
        _need(record is not None, 'missing p1 record', row)
        out['p1_records'] += 1
        _need(record['nn_target'] == nn['target'], 'p1 record does not hold the NN target', row)
        _need(applied['target'] == record['applied_target'], 'applied target differs from the p1 record', row)
        if str(record['reason']).startswith('invalid'):
            out['invalid'] += 1
            _need(not record['applied'] and applied['target'] == nn['target'], 'invalid P1 evaluation must keep the S1a target', row)
            _need(decision['intervenes'] or applied['turn'] == nn['turn'], 'invalid P1 evaluation must keep the S1a turn', row)
            continue
        friends = [(f['name'], f['p']) for f in inp['friends']]
        strikers = decision.get('strikers')
        expected = decider(own, nn['target'], friends, inp['escort']['p'], inp['enemies'], strikers, MAX_ENEMY, inp.get('own_mws'))
        got = dict(applied=record['applied'], applied_target=record['applied_target'], track_index=record['track_index'], reason=record['reason'])
        want = {k: expected[k] for k in got}
        boundary = got != want or (record['applied'] and abs(_angle(record['bearing'] - expected['bearing'])) > 1e-9)
        if boundary:
            _need(near_boundary(friends, strikers, inp['escort']['p'], inp['enemies']), 'P1 record differs from the pure reference: %r vs %r' % (record, expected), row)
            out['boundary'] += 1
        if record['applied']:
            k = record['applied_target'] - 1
            _need(0 <= k < min(len(inp['enemies']), MAX_ENEMY), 'engage outside the target action range', row)
            _need(strikers is not None and own not in strikers and inp.get('own_mws') is False, 'engage on a striker, without S1 roles or under own MWS', row)
            _need(p1.incoming(inp['enemies'][k][0], inp['enemies'][k][1], inp['escort']['p']) or boundary, 'engage a track that is not incoming', row)
            _need(not decision['intervenes'] and applied['turn'] == record['applied_turn'] == decision['applied_turn'], 'engage turn not recorded consistently', row)
            _need(math.isfinite(record['bearing']) and math.isfinite(record['body_relative_bearing']), 'non-finite engage bearing', row)
            out['engaged'] += 1
            out['retargeted'] += record['applied_target'] != nn['target']
            out['retargeted_from_no_target'] += nn['target'] == 0
            out['turned'] += applied['turn'] != nn['turn']
            if decide is not None:
                out['dual_extra'] += not p1.decide(own, nn['target'], friends, inp['escort']['p'], inp['enemies'], strikers, MAX_ENEMY, inp.get('own_mws'))['applied']
        else:
            _need(applied['target'] == nn['target'], 'target changed without engage', row)
            _need(decision['intervenes'] or applied['turn'] == nn['turn'], 'support turn changed without engage', row)
            key = {'striker': 'striker', 'no S1 roles': 'no_roles', 'own MWS': 'own_mws', 'unknown own MWS': 'unknown_mws', 'no incoming track': 'no_incoming',
                   'assigned to another support fighter': 'other_assigned', 'incoming track beyond engage range': 'beyond'}.get(record['reason'], 'other')
            out[key] += 1
    return out
