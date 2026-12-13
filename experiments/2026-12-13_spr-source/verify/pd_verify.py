"""PDのHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「撃った支援機の turn を、いちばん新しい自機の弾の推定目標の逆向きへ向ける差し替え（PD）が設計どおりにだけ起き、その前の土台L2（D2の担当2機・W1・W2・Q1・
630秒以降の守り役の turn）もL2の規則どおり」かを再計算で確かめる。

行の形は L2 と同じ（l2_verify.py の説明）。PDで増えるのは decision['pd']=dict(applied, nn_turn, applied_turn, flight_time, target_p, bearing, reason,
missiles, launched, total[, body_relative_bearing]) だけ。
- nn_turn は土台（S1・P1/D2・L1/L2）の後の turn。applied_action['turn'] と decision['applied_turn'] は、PDの記録の applied_turn と一致しなければならない。
- 記録した自機の弾（missiles：生きている発射済みの弾の [飛翔時間, 推定目標の位置〈自チーム座標〉]）から pd_reference.decide を再計算し、記録と完全に一致すること
  （方位は2e-12以内）。ほかの規則の介入（turn_changed）は、同じ行の decision の S1・P1・L1 の記録から決める。
- 発射済みの数は「搭載の数−自機の残弾」（Fighter の observables：remMsls は発射ごとに1減る）と一致し、記録した弾の数はそれ以下であること。
- nn_missiles（同じ行のNNの入力 friend_missile を float32 から戻した [飛翔時間, 推定目標の位置] の並びと、並びが上限で切れたか）が与えられれば、
  記録した自機の弾がすべて、NNの入力のどれかと float32 の丸めの範囲（飛翔時間1e-4秒、水平0.1m、高さ0.01m）で一致すること
  （並びが上限で切れていれば、NNの入力に無い弾はどれよりも新しいこと）。NNの入力は Agent の makeObs が同じ時刻に同じ native の値から作ったもので、
  PDの記録とは別の経路の値。
- 機体基準への変換と turn 表の選択は s1_check が記録した基底で独立に確かめる（P1・L1と同じ）。
- 土台L2の検査（l2_verify.check_match(·,'L2',630.0)）は、turn を PD の前の値へ戻し、pd の記録を除いた行に対して行う。"""
import base64
import math
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'pd_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('pd_reference.py must sit next to pd_verify.py or in helpers/')
import pd_reference as pd
import l2_verify
import verify_reference as vr

Violation = vr.Violation
_need = vr._need
L2_SWITCH_S = 630.0
RECORD_KEYS = {'applied', 'nn_turn', 'applied_turn', 'flight_time', 'target_p', 'bearing', 'reason', 'missiles', 'launched', 'total'}
NN_FT_TOL_S = 1e-4
NN_XY_TOL_M = 0.1
NN_Z_TOL_M = 0.01
PD_KEYS = ('pd_records', 'pd_applied', 'pd_changed', 'pd_recent_rows', 'pd_striker', 'pd_no_recent', 'pd_other_rule', 'pd_own_mws', 'pd_above',
           'pd_no_roles', 'pd_invalid', 'pd_no_snapshot', 'pd_launch_rows', 'pd_nn_rows', 'pd_nn_matched', 'pd_nn_newer_than_list')


def turn_changed(decision):
    """ほかの規則（S1・P1/D2・L1/L2）がこの行の turn を変えたか（adapter の _turn_changed と同じ定義）。"""
    if decision.get('intervenes'):
        return True
    unknown = False
    for key in ('p1', 'l1'):
        record = decision.get(key)
        if record is None:
            continue
        if str(record.get('reason')).startswith('invalid'):
            unknown = True
        elif record.get('applied'):
            return True
    return None if unknown else False


HORIZONTAL_NORMALIZER = 200000.0   # R0 の config.json（horizontalNormalizer・verticalNormalizer）
VERTICAL_NORMALIZER = 20000.0
FRIEND_MISSILE_DIM = 20            # R0 の friend_missile の1発の次元（位置3・速さ1・向き3・飛翔時間1・距離1・誘導状態3・目標の位置3・目標の速さ1・目標の向き3・推力1）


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
    return shape, struct.unpack('<%df' % count, raw)


def nn_friend_missiles(packed_input):
    """calls.jsonl.xz の1行の NN の入力（'@' 形式）から friend_missile を読み、dict(entries=[(飛翔時間, (x, y, z)), ...], truncated) を返す。
    R0 の makeFriendMissileStateObservation：飛翔時間は [7]×60秒、推定目標の位置は [12:15]×(水平, 水平, 鉛直)の正規化の除数（自チーム座標）。
    並びは味方全機の生きている発射済みの弾の、発射時刻の古い順に最大 maxFriendMissileNum 発（mask が1の欄）。全欄が埋まっていれば truncated。"""
    if not (isinstance(packed_input, dict) and packed_input.get('@') in ('tuple', 'list') and packed_input['items']):
        raise ValueError('NN input tuple expected')
    obs = packed_input['items'][0]
    if not (isinstance(obs, dict) and obs.get('@') == 'dict'):
        raise ValueError('NN observation dict expected')
    items = dict(obs['items'])
    shape, values = _array(items['friend_missile'])
    masks = dict(items['observation_mask']['items'])
    mask_shape, mask = _array(masks['friend_missile'])
    if len(shape) != 2 or shape[1] != FRIEND_MISSILE_DIM or list(mask_shape) != [shape[0]]:
        raise ValueError('unexpected friend_missile shape')
    entries = []
    for i in range(shape[0]):
        if mask[i] not in (0.0, 1.0):
            raise ValueError('friend_missile mask must be 0 or 1')
        if mask[i] == 0.0:
            if any(m == 1.0 for m in mask[i:]):
                raise ValueError('friend_missile mask must be a prefix')
            break
        v = values[i * shape[1]:(i + 1) * shape[1]]
        entries.append((float(v[7]) * 60.0, (float(v[12]) * HORIZONTAL_NORMALIZER, float(v[13]) * HORIZONTAL_NORMALIZER, float(v[14]) * VERTICAL_NORMALIZER)))
    return dict(entries=entries, truncated=len(entries) == shape[0])


def _matches(missile, entry):
    ft, tp = missile
    nft, ntp = entry
    return (abs(ft - nft) <= NN_FT_TOL_S and abs(tp[0] - ntp[0]) <= NN_XY_TOL_M and abs(tp[1] - ntp[1]) <= NN_XY_TOL_M
            and abs(tp[2] - ntp[2]) <= NN_Z_TOL_M)


def check_nn(missiles, nn, row):
    """記録した自機の弾が、同じ行のNNの入力 friend_missile のどれかと一致する。戻り値 (一致した数, 並びが切れていてNNの入力に無い新しい弾の数)。"""
    entries, truncated = nn['entries'], nn['truncated']
    matched = newer = 0
    for m in missiles:
        if any(_matches(m, e) for e in entries):
            matched += 1
        else:
            _need(truncated and entries and all(m[0] < e[0] - NN_FT_TOL_S for e in entries),
                  'own missile %r not in the NN friend_missile input' % (m,), row)
            newer += 1
    return matched, newer


def check_match(rows, arm='PDL', nn_missiles=None):
    """1試合ぶんの行を検査する（arm は 'PDL' だけ）。違反があれば Violation。
    nn_missiles：行と同じ並びの dict(entries=[(飛翔時間, (x, y, z)), ...], truncated=bool) か None（照合しない）。
    戻り値は土台L2の集計（l2_verify.check_match(·,'L2',630.0)）にPDの集計を足したもの。"""
    if arm != 'PDL':
        raise ValueError(arm)
    rows = list(rows)
    if nn_missiles is not None:
        nn_missiles = list(nn_missiles)
        if len(nn_missiles) != len(rows):
            raise Violation('NN friend_missile rows do not align with the legal rows')
    out = dict.fromkeys(PD_KEYS, 0)
    base_rows = []
    for i, row in enumerate(rows):
        inp, applied, decision = row['input'], row['applied_action'], row['decision']
        record = decision.get('pd')
        _need(record is not None, 'missing pd record', row)
        keys = set(record)
        _need(keys == RECORD_KEYS or keys == RECORD_KEYS | {'body_relative_bearing'}, 'pd record keys differ: %r' % sorted(keys), row)
        out['pd_records'] += 1
        before = record['nn_turn']
        _need(applied['turn'] == record['applied_turn'] == decision['applied_turn'], 'applied turn differs from the pd record', row)
        own = inp['own']
        strikers = decision.get('strikers')
        reason = str(record['reason'])
        if reason.startswith('invalid'):
            out['pd_invalid'] += 1
            _need(not record['applied'] and record['applied_turn'] == before and 'body_relative_bearing' not in record, 'invalid PD evaluation must keep the base turn', row)
        elif reason == 'no legal snapshot':
            out['pd_no_snapshot'] += 1
            _need(not record['applied'] and record['applied_turn'] == before and record['missiles'] is None, 'PD without a legal snapshot must keep the base turn', row)
        else:
            me = [f for f in inp['friends'] if f['name'] == own]
            _need(len(me) == 1, 'own fighter not unique in the friendly list', row)
            missiles = record['missiles']
            _need(isinstance(missiles, list) and all(isinstance(m, list) and len(m) == 2 and isinstance(m[1], list) and len(m[1]) == 3 for m in missiles),
                  'pd missiles must be [flight_time, [x, y, z]] items', row)
            launched, total = record['launched'], record['total']
            _need(type(launched) is int and type(total) is int and 0 <= launched <= total, 'invalid launched/total counts', row)
            _need(launched == total - me[0]['ammo'], 'launched missiles differ from the carried minus the remaining ammunition', row)
            _need(len(missiles) <= launched, 'more own missiles alive than launched', row)
            tuples = [(m[0], tuple(m[1])) for m in missiles]
            changed = turn_changed(decision)
            expected = pd.decide(own, tuple(me[0]['p']), tuples, strikers, changed, inp.get('own_mws'))
            same = all(record[k] == expected[k] for k in ('applied', 'reason', 'flight_time', 'target_p'))
            if expected['bearing'] is None or record['bearing'] is None:
                same = same and expected['bearing'] is None and record['bearing'] is None
            else:
                same = same and abs(math.atan2(math.sin(record['bearing'] - expected['bearing']), math.cos(record['bearing'] - expected['bearing']))) <= 2e-12
            _need(same, 'PD record differs from the pure reference: %r vs %r' % (record, expected), row)
            if nn_missiles is not None and nn_missiles[i] is not None:
                matched, newer = check_nn(tuples, nn_missiles[i], row)
                out['pd_nn_rows'] += 1
                out['pd_nn_matched'] += matched
                out['pd_nn_newer_than_list'] += newer
            if record['flight_time'] is not None:
                out['pd_recent_rows'] += 1
            if record['applied']:
                _need(strikers is not None and own not in strikers, 'drag turn outside a support fighter', row)
                _need(changed is False and inp.get('own_mws') is False, 'drag turn after another rule or under own MWS', row)
                _need(before == row['nn_action']['turn'], 'drag turn must start from the NN turn', row)
                _need('body_relative_bearing' in record and math.isfinite(record['body_relative_bearing']), 'drag turn without the body-relative bearing', row)
                out['pd_applied'] += 1
                out['pd_changed'] += record['applied_turn'] != before
                out['pd_launch_rows'] += bool(row.get('launch_flag'))
            else:
                _need(record['applied_turn'] == before and 'body_relative_bearing' not in record, 'turn changed without PD', row)
                key = {'striker': 'pd_striker', 'no recent own launch': 'pd_no_recent', 'turn set by another rule': 'pd_other_rule',
                       'unknown other rules': 'pd_other_rule', 'own MWS': 'pd_own_mws', 'unknown own MWS': 'pd_own_mws',
                       'target above own position': 'pd_above', 'no S1 roles': 'pd_no_roles'}.get(reason)
                _need(key is not None, 'unknown PD reason %r' % reason, row)
                out[key] += 1
        # 土台L2の検査は、PDの前の turn に戻し、pd の記録を除いた行で行う
        base_decision = {k: v for k, v in decision.items() if k != 'pd'}
        base_decision['applied_turn'] = before
        base_rows.append(dict(row, applied_action=dict(applied, turn=before), decision=base_decision))
    return dict(l2_verify.check_match(base_rows, 'L2', L2_SWITCH_S), **out)
