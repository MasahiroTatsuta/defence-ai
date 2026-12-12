"""E2のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「相手護衛の航跡を狙う30km超の target を 0 にする差し替え（E2＝上限30kmのE1の段）が設計どおりにだけ起き、その前の土台L2（D2の担当2機・W1・W2・Q1・
630秒以降の守り役のturn）もL2の規則どおり」かを再計算で確かめる。

行の形は L2 と同じ（l2_verify.py の説明）。E2で増えるのは decision['e1']=dict(applied, nn_target, applied_target, range, escort_track, reason, limit) だけ。
- nn_target は土台（S1・D2・W1・W2・Q1）の後の target。Q1の記録の applied_target と一致しなければならない。
- applied_action['target'] は、E2の記録の applied_target と一致しなければならない（E2が掛からない行は土台のまま）。
- limit は 30000.0（評価が invalid の行だけ None）。判定は s3_reference.decide_escort(·, 30000.0)（S3(b)と同じ判定を、上限だけ固定して使う）。
- 自機の位置は、記録した合法入力の friends の自機の行（Agentが使った snapshot と同じ値）から取る。
- 土台L2の検査（l2_verify.check_match(·,'L2',630.0)）は、target を E2 の前の値へ戻し、e1 の記録を除いた行に対して行う。
相手護衛の識別の閾値（w1_verify.near_escort_boundary）と、距離30kmの丸め範囲（相対1e-9）の行だけ、参照との食い違いを「境界」として受け入れる。
境界でない食い違いは違反。距離の記録値は参照と相対1e-12以内を要求する。"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'s3_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('s3_reference.py must sit next to e2_verify.py or in helpers/')
import s3_reference as s3
import l2_verify
import verify_reference as vr
from w1_verify import near_escort_boundary
from s1_reference import is_escort_track

Violation = vr.Violation
_need = vr._need
_near = vr._near
LIMIT_M = 30000.0
L2_SWITCH_S = 630.0
E2_KEYS = ('e2_records', 'e2_applied', 'e2_striker_applied', 'e2_support_applied', 'e2_kept_within', 'e2_escort_target_rows', 'e2_band_30_40_applied',
           'e2_invalid', 'e2_boundary')


def check_match(rows, arm='E2L'):
    """1試合ぶんの行を検査する（arm は 'E2L' だけ）。違反があれば Violation。
    戻り値は土台L2の集計（l2_verify.check_match(·,'L2',630.0)）にE2の集計を足したもの。"""
    if arm != 'E2L':
        raise ValueError(arm)
    rows = list(rows)
    out = dict.fromkeys(E2_KEYS, 0)
    base_rows = []
    for row in rows:
        inp, applied, decision = row['input'], row['applied_action'], row['decision']
        record = decision.get('e1')
        _need(record is not None, 'missing e1 record', row)
        _need(set(record) == {'applied', 'nn_target', 'applied_target', 'range', 'escort_track', 'reason', 'limit'}, 'e1 record keys differ from E2', row)
        out['e2_records'] += 1
        before = record['nn_target']
        q1rec = decision.get('q1')
        _need(q1rec is not None and before == q1rec['applied_target'], 'e1 nn_target differs from the Q1 applied target', row)
        _need(applied['target'] == record['applied_target'], 'applied target differs from the e1 record', row)
        strikers = decision.get('strikers')
        if str(record['reason']).startswith('invalid'):
            out['e2_invalid'] += 1
            _need(not record['applied'] and record['applied_target'] == before and record['limit'] is None, 'invalid E2 evaluation must keep the base target', row)
        else:
            _need(record['limit'] == LIMIT_M and not isinstance(record['limit'], bool), 'e1 limit differs from 30 km', row)
            me = [f for f in inp['friends'] if f['name'] == inp['own']]
            _need(len(me) == 1, 'own fighter not unique', row)
            enemies = [(tuple(p), tuple(v)) for p, v in inp['enemies']]
            expected = s3.decide_escort(before, strikers, tuple(me[0]['p']), enemies, vr.MAX_ENEMY, is_escort_track, LIMIT_M)
            same = (record['applied'] == expected['applied'] and record['applied_target'] == expected['applied_target']
                    and record['escort_track'] == expected['escort_track'] and record['reason'] == expected['reason'])
            a, b = record['range'], expected['range']
            if (a is None) != (b is None):
                same = False
            elif a is not None:
                same = same and abs(a - b) <= 1e-12 * max(1.0, abs(b))
            if not same:
                k = before
                boundary = False
                if 1 <= k <= len(enemies):
                    p, v = enemies[k - 1]
                    boundary = near_escort_boundary(p, v) or _near(math.dist(me[0]['p'], p), LIMIT_M)
                _need(boundary, 'E2 record differs from the pure reference: %r vs %r' % (record, expected), row)
                out['e2_boundary'] += 1
            if record['applied']:
                _need(record['applied_target'] == 0 and before >= 1, 'E2 must only set the target to 0', row)
                out['e2_applied'] += 1
                out['e2_striker_applied'] += bool(strikers) and inp['own'] in strikers
                out['e2_support_applied'] += bool(strikers) and inp['own'] not in strikers
                out['e2_band_30_40_applied'] += record['range'] is not None and record['range'] <= 40000.0
            else:
                _need(record['applied_target'] == before, 'target changed without E2', row)
            out['e2_kept_within'] += record['reason'] == 'escort within range'
            out['e2_escort_target_rows'] += bool(record['escort_track'])
        # 土台L2の検査は、E2の前の target に戻し、e1 の記録を除いた行で行う
        base_rows.append(dict(row, applied_action=dict(applied, target=before), decision={k: v for k, v in decision.items() if k != 'e1'}))
    return dict(l2_verify.check_match(base_rows, 'L2', L2_SWITCH_S), **out)
