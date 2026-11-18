"""F1のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「target の取り消し（0）が設計どおりにだけ起きたか」を再計算で確かめる。verify.py / s1_check.py へ組み込んで使う。

行の形（S1/S2の s1_legal.jsonl と同じ。F1で増えるのは decision['f1'] と、計測側が足す f1_probe）：
  dict(input=dict(t, own, friends, escort, enemies=[[p,v],...], own_mws), nn_action=dict(turn,pitch,target,shotInterval,shotThreshold),
       applied_action=同じ鍵, decision=dict(mode, intervenes, strikers, ..., f1=dict(applied, nn_target, track_index, exempt, inflight, reason)),
       f1_probe=dict(candidate_id, candidate_nil, inflight=[dict(friend, slot, id, nil, mode, target_p)]))
  inflight（adapter）：[機体の番号, 弾の番号, 同じ対象か]。f1_probe の id は航跡の対象UUID文字列のSHA-256先頭16桁（照合専用）。
turnの検査（S1の参照との一致・機体基準への変換）は既存のS1検査に任せ、ここでは扱わない。"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'f1_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('f1_reference.py must sit next to verify_reference.py or in helpers/')
import f1_reference as f1

OTHER_KEYS = ('pitch', 'shotInterval', 'shotThreshold')


class Violation(AssertionError):
    pass


def _need(condition, message, row):
    if not condition:
        raise Violation('%s (t=%r own=%r)' % (message, row['input']['t'], row['input']['own']))


def check_match(rows, arm):
    """1試合ぶんの行を検査する。arm は 'S1a'（基準：F1の記録が無く target を変えない）か 'F1'。違反があれば Violation。"""
    if arm not in ('S1a', 'F1'):
        raise ValueError(arm)
    out = dict(rows=0, f1_records=0, no_target=0, exempt=0, candidates=0, vetoed=0, vetoed_by_striker=0, vetoed_by_support=0,
               invalid=0, inflight_listed=0, same_listed=0, max_same_target_distance_m=None)
    last_t = {}
    for row in rows:
        inp, nn, applied, decision = row['input'], row['nn_action'], row['applied_action'], row['decision']
        own, t = inp['own'], inp['t']
        _need(own not in last_t or t > last_t[own], 'rows are not in time order per fighter', row)
        last_t[own] = t
        out['rows'] += 1
        _need(set(applied) == set(nn), 'action keys changed', row)
        for key in OTHER_KEYS:
            _need(applied.get(key) == nn.get(key), '%s changed' % key, row)
        if arm == 'S1a':
            _need('f1' not in decision and 'f1_probe' not in row, 'F1 record in the S1a baseline', row)
            _need(applied['target'] == nn['target'], 'target changed in the S1a baseline', row)
            continue
        record = decision.get('f1')
        _need(record is not None, 'missing f1 record', row)
        out['f1_records'] += 1
        _need(record['nn_target'] == nn['target'], 'f1 record does not hold the NN target', row)
        if str(record['reason']).startswith('invalid'):
            out['invalid'] += 1
            _need(not record['applied'] and applied['target'] == nn['target'], 'invalid F1 evaluation must keep the S1a target', row)
            continue
        enemies = inp['enemies']
        probe = row.get('f1_probe')
        flags = [x[2] for x in (record['inflight'] or [])]
        veto, index, reason = f1.decide(nn['target'], enemies, flags)
        _need((record['applied'], record['track_index'], record['reason']) == (veto, index, reason), 'F1 record differs from the pure reference', row)
        k = nn['target'] - 1
        if not 0 <= k < len(enemies):
            out['no_target'] += 1
            _need(record['inflight'] is None and probe is None, 'missile list recorded without a valid target', row)
        elif f1.possible_escort(enemies[k][0]):
            out['exempt'] += 1
            _need(record['exempt'] is True and record['inflight'] is None and probe is None, 'exempt track must not be evaluated', row)
        else:
            out['candidates'] += 1
            _need(record['exempt'] is False and probe is not None, 'missing missile list for a fighter track', row)
            _need([x[:2] for x in record['inflight']] == [[p['friend'], p['slot']] for p in probe['inflight']],
                  'adapter and probe enumerate different in-flight missiles', row)
            for (i, j, same), p in zip(record['inflight'], probe['inflight']):
                expected = (not p['nil']) and (not probe['candidate_nil']) and p['id'] == probe['candidate_id']
                _need(same == expected, 'isSame result differs from the recorded track identities', row)
                out['inflight_listed'] += 1
                if same:
                    out['same_listed'] += 1
                    if p.get('target_p') is not None and all(math.isfinite(x) for x in p['target_p']):
                        d = round(math.dist(p['target_p'], enemies[k][0]), 3)  # 診断値。HostとKaggleで同じ値になるようmm単位
                        m = out['max_same_target_distance_m']
                        out['max_same_target_distance_m'] = d if m is None else max(m, d)
        _need(applied['target'] == (0 if veto else nn['target']), 'applied target does not follow the F1 rule', row)
        if veto:
            out['vetoed'] += 1
            if decision.get('strikers') and own in decision['strikers']:
                out['vetoed_by_striker'] += 1
            else:
                out['vetoed_by_support'] += 1
    return out
