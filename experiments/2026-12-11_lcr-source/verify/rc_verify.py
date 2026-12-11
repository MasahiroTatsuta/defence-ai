"""RCのHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「低い相手戦闘機への射撃閾値を .3 にする差し替え（RC）が設計どおりにだけ起き、その前の土台L2（D2の担当2機・W1・W2・Q1・630秒以降の守り役の turn）も
L2の規則どおり」かを再計算で確かめる。

行の形は L2 と同じ（l2_verify.py の説明）。RCで増えるのは decision['rc']=dict(applied, nn_threshold, applied_threshold, target, altitude, escort_track, reason) だけ。
- nn_threshold は NN の射撃閾値の番号（ほかの規則は射撃閾値を変えないので nn_action['shotThreshold'] と一致）。target はほかの規則の後の target で、
  applied_action['target'] と一致。applied_action['shotThreshold'] は記録の applied_threshold と一致しなければならない。
- 記録した航跡（input['enemies']、自チーム座標）から rc_reference.decide を再計算し、記録と一致すること（高度は1e-9m以内）。
- nn_rnorms（同じ行のNNの入力 friend_enemy_relative の自機の行の RNorm〈[0][k][2]、mask が0の欄は None〉の5つの並び）が与えられれば：
  - 発射した行（launch_flag）はすべて、標的の RNorm が適用した閾値以下（R0 の deploy の射程の条件。NN の入力は同じ時刻に同じ native の値から作ったもの）。
  - RC が当たった行で、標的の RNorm が .3 を超えていれば発射していないこと（RC の閾値が deploy へ届いたこと）。
    RNorm が (.3, もとの閾値] の行を「RC が射程の条件を変えた行（blocked）」として数える。
- 土台L2の検査（l2_verify.check_match(·,'L2',630.0)）は、射撃閾値を NN の値へ戻し、rc の記録を除いた行に対して行う。"""
import base64
import math
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'rc_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('rc_reference.py must sit next to rc_verify.py or in helpers/')
import rc_reference as rc
import l2_verify
import verify_reference as vr
from s1_reference import is_escort_track

Violation = vr.Violation
_need = vr._need
L2_SWITCH_S = 630.0
TABLE = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5)   # R0 の config.json の shotThresholdTable（Agent が sorted する）
MAX_ENEMY = 5                            # R0 の config.json の maxEnemyNum
CAP_INDEX = 3
RN_TOL = 1e-5                            # NN の入力（float32）と deploy（float64）の RNorm の丸めの差の許容
RECORD_KEYS = {'applied', 'nn_threshold', 'applied_threshold', 'target', 'altitude', 'escort_track', 'reason'}
FRIEND_ENEMY_RELATIVE_SHAPE = [5, 5, 6]   # [maxParentNum+maxFriendNum, maxEnemyNum, 自軍の射程3＋相手の射程3]
RC_KEYS = ('rc_records', 'rc_applied', 'rc_no_target', 'rc_outside', 'rc_escort', 'rc_high', 'rc_within', 'rc_nonfinite', 'rc_invalid', 'rc_no_snapshot',
           'rc_not_used', 'rc_launch_rows', 'rc_blocked_rows', 'rc_blocked_without_launch', 'rc_nn_rows', 'launch_rows_checked')
REASON_KEYS = {'no target': 'rc_no_target', 'target outside the track list': 'rc_outside', 'escort track': 'rc_escort', 'high target': 'rc_high',
               'threshold within the cap': 'rc_within', 'non-finite target track': 'rc_nonfinite'}
assert TABLE[CAP_INDEX] == rc.CAP and rc.cap_index(TABLE) == CAP_INDEX


def _array(packed):
    if not (isinstance(packed, dict) and packed.get('@') == 'array' and packed.get('dtype') in ('<f4', 'float32')):
        raise ValueError('float32 array expected')
    raw = base64.b64decode(packed['data'])
    shape = packed['shape']
    count = 1
    for n in shape:
        count *= n
    if len(raw) != 4 * count:
        raise ValueError('array size differs from its shape')
    return list(shape), struct.unpack('<%df' % count, raw)


def nn_own_rnorms(packed_input):
    """calls.jsonl.xz の1行の NN の入力（'@' 形式）から friend_enemy_relative を読み、自機の行（親 0）の RNorm を相手の欄ごとに返す（mask 0 は None）。
    R0 の makeFriendEnemyRelativeStateObservation：[0] RHead/水平の正規化、[1] RTail/水平の正規化、[2] RNorm（calcRNorm、deploy の射程の条件と同じ関数）。"""
    if not (isinstance(packed_input, dict) and packed_input.get('@') in ('tuple', 'list') and packed_input['items']):
        raise ValueError('NN input tuple expected')
    obs = packed_input['items'][0]
    if not (isinstance(obs, dict) and obs.get('@') == 'dict'):
        raise ValueError('NN observation dict expected')
    items = dict(obs['items'])
    shape, values = _array(items['friend_enemy_relative'])
    masks = dict(items['observation_mask']['items'])
    mask_shape, mask = _array(masks['friend_enemy_relative'])
    if shape != FRIEND_ENEMY_RELATIVE_SHAPE or mask_shape != shape[:2]:
        raise ValueError('unexpected friend_enemy_relative shape %r / %r' % (shape, mask_shape))
    out = []
    for k in range(shape[1]):
        m = mask[k]
        if m not in (0.0, 1.0):
            raise ValueError('friend_enemy_relative mask must be 0 or 1')
        out.append(float(values[k * shape[2] + 2]) if m == 1.0 else None)
    return out


def check_match(rows, arm='RCL', nn_rnorms=None):
    """1試合ぶんの行を検査する（arm は 'RCL' だけ）。違反があれば Violation。
    nn_rnorms：行と同じ並びの、自機の行の RNorm の5つの並び（nn_own_rnorms の戻り値）か None（照合しない）。
    戻り値は土台L2の集計（l2_verify.check_match(·,'L2',630.0)）にRCの集計を足したもの。"""
    if arm != 'RCL':
        raise ValueError(arm)
    rows = list(rows)
    if nn_rnorms is not None:
        nn_rnorms = list(nn_rnorms)
        if len(nn_rnorms) != len(rows):
            raise Violation('NN friend_enemy_relative rows do not align with the legal rows')
    out = dict.fromkeys(RC_KEYS, 0)
    base_rows = []
    for i, row in enumerate(rows):
        _need(row.get('kind', 'deploy') == 'deploy', 'only deploy rows are expected', row)
        inp, applied, decision, incoming = row['input'], row['applied_action'], row['decision'], row['nn_action']
        record = decision.get('rc')
        _need(record is not None, 'missing rc record', row)
        _need(set(record) == RECORD_KEYS, 'rc record keys differ: %r' % sorted(record), row)
        out['rc_records'] += 1
        nn_th = record['nn_threshold']
        _need(type(nn_th) is int and nn_th == incoming['shotThreshold'], 'rc nn_threshold differs from the NN shot threshold', row)
        _need(applied['shotThreshold'] == record['applied_threshold'], 'applied shot threshold differs from the rc record', row)
        _need(record['target'] == applied['target'], 'rc target differs from the final target', row)
        reason = str(record['reason'])
        rn = nn_rnorms[i] if nn_rnorms is not None else None
        if rn is not None:
            _need(isinstance(rn, list) and len(rn) == MAX_ENEMY, 'NN RNorm row must hold %d entries' % MAX_ENEMY, row)
            out['rc_nn_rows'] += 1
            if row.get('launch_flag'):
                tg = applied['target']
                _need(1 <= tg <= MAX_ENEMY and rn[tg - 1] is not None, 'launch without the NN RNorm of its target', row)
                _need(rn[tg - 1] <= TABLE[applied['shotThreshold']] + RN_TOL, 'launch with the target RNorm above the applied threshold', row)
                out['launch_rows_checked'] += 1
        if reason.startswith('invalid'):
            out['rc_invalid'] += 1
            _need(not record['applied'] and record['applied_threshold'] == nn_th, 'invalid RC evaluation must keep the NN threshold', row)
        elif reason == 'no legal snapshot':
            out['rc_no_snapshot'] += 1
            _need(not record['applied'] and record['applied_threshold'] == nn_th and record['altitude'] is None, 'RC without a legal snapshot must keep the NN threshold', row)
        elif reason == 'shot threshold not used':
            out['rc_not_used'] += 1
            _need(not record['applied'] and record['applied_threshold'] == nn_th, 'RC without use_Rmax_fire must keep the NN threshold', row)
        else:
            enemies = [(tuple(p), tuple(v)) for p, v in inp['enemies']]
            expected = rc.decide(record['target'], nn_th, enemies, MAX_ENEMY, TABLE, is_escort_track)
            same = all(record[k] == expected[k] for k in ('applied', 'applied_threshold', 'reason', 'escort_track'))
            if expected['altitude'] is None or record['altitude'] is None:
                same = same and expected['altitude'] is None and record['altitude'] is None
            else:
                same = same and abs(record['altitude'] - expected['altitude']) <= 1e-9
            _need(same, 'RC record differs from the pure reference: %r vs %r' % (record, expected), row)
            if record['applied']:
                _need(record['applied_threshold'] == CAP_INDEX < nn_th, 'RC must lower the threshold to the cap index', row)
                out['rc_applied'] += 1
                out['rc_launch_rows'] += bool(row.get('launch_flag'))
                if rn is not None:
                    x = rn[record['target'] - 1]
                    _need(x is not None, 'RC row without the NN RNorm of its target', row)
                    if x > rc.CAP + RN_TOL:
                        _need(not row.get('launch_flag'), 'launch on an RC row with the target RNorm above the cap', row)
                        if x <= TABLE[nn_th] + RN_TOL:
                            out['rc_blocked_rows'] += 1
                            out['rc_blocked_without_launch'] += not row.get('launch_flag')
            else:
                _need(record['applied_threshold'] == nn_th, 'threshold changed without RC', row)
                key = REASON_KEYS.get(reason)
                _need(key is not None, 'unknown RC reason %r' % reason, row)
                out[key] += 1
        # 土台L2の検査は、射撃閾値を NN の値へ戻し、rc の記録を除いた行で行う
        base_decision = {k: v for k, v in decision.items() if k != 'rc'}
        base_rows.append(dict(row, applied_action=dict(applied, shotThreshold=nn_th), decision=base_decision))
    return dict(l2_verify.check_match(base_rows, 'L2', L2_SWITCH_S), **out)
