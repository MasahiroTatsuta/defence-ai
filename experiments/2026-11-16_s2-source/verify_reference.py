"""S2のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「差し替えが設計どおりにだけ起きたか」を再計算で確かめる。verify.py へ組み込んで使う。

行の形（S1の s1_legal.jsonl と同じ。S2で増えるのは pitch_table と decision の s2_altitude / s2_shot）：
  dict(input=dict(t, own, friends=[dict(name,p,v,ammo)], escort=dict(name,p,v,ammo), enemies=[[p,v],...], own_mws),
       nn_action=dict(turn,pitch,target,shotInterval,shotThreshold), applied_action=同じ鍵,
       decision=dict(mode, intervenes, ..., s2_altitude=dict(...), s2_shot=dict(...)), pitch_table=[ラジアン])
行は1機ぶんずつ時刻順に全deployを含むこと（突破役でない時刻も）。
turnの検査（S1の参照との一致・機体基準への変換）は既存のS1検査に任せ、ここでは扱わない。"""
import sys
from pathlib import Path

# 参照2モジュールは、同じ場所（Kaggleのhelpers）か、helpers/（このdir）に置く。どちらもstdlibだけの単独モジュール。
HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'s2_reference.py').exists() and (_place/'s1_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('s1_reference.py and s2_reference.py must sit next to verify_reference.py or in helpers/')
import s2_reference as s2
from s1_reference import Aircraft, StrikerSwitch, is_escort_track

ARMS = dict(S1a=dict(ALTITUDE_HOLD=False, HOLD_ALTITUDE_M=None, FORCE_ESCORT_SHOT=False),
            S2a=dict(ALTITUDE_HOLD=True, HOLD_ALTITUDE_M=12000.0, FORCE_ESCORT_SHOT=False),
            S2b=dict(ALTITUDE_HOLD=True, HOLD_ALTITUDE_M=12000.0, FORCE_ESCORT_SHOT=True),
            S2c=dict(ALTITUDE_HOLD=True, HOLD_ALTITUDE_M=9000.0, FORCE_ESCORT_SHOT=True),
            S2d=dict(ALTITUDE_HOLD=False, HOLD_ALTITUDE_M=None, FORCE_ESCORT_SHOT=True))
SHOT_KEYS = ('target', 'shotInterval', 'shotThreshold')
FORCED_SHOT = dict(shotInterval=0, shotThreshold=5)  # 表 [5,10,20,40,80] の最小と [0,.1,.2,.3,.4,.5] の最大
MAX_ENEMY_NUM = 5  # agent_config.json の maxEnemyNum（target行動は 0〜5）


class Violation(AssertionError):
    pass


def _need(condition, message, row):
    if not condition:
        raise Violation('%s (t=%r own=%r)' % (message, row['input']['t'], row['input']['own']))


def check_match(rows, arm):
    """1試合ぶんの行を検査する。違反があれば Violation。戻り値は件数の要約。"""
    flags = ARMS[arm]
    switch, last_forced, last_t = {}, {}, {}
    out = dict(rows=0, intervened=0, pitch_changed=0, pitch_kept_by_table=0, shot_forced=0, shot_candidates=0,
               forced_min_rnorm=None, forced_max_rnorm=None)
    for row in rows:
        inp, nn, applied, decision = row['input'], row['nn_action'], row['applied_action'], row['decision']
        own, t = inp['own'], inp['t']
        _need(own not in last_t or t > last_t[own], 'rows are not in time order per fighter', row)
        last_t[own] = t
        out['rows'] += 1
        # S1の判断を純粋に再生（突破役かどうか・相手護衛の記憶）
        sw = switch.setdefault(own, StrikerSwitch(1))
        friends = [Aircraft(f['name'], tuple(f['p']), tuple(f['v']), f['ammo']) for f in inp['friends']]
        escort = Aircraft(inp['escort']['name'], tuple(inp['escort']['p']), tuple(inp['escort']['v']), 0)
        enemies = [(tuple(e[0]), tuple(e[1])) for e in inp['enemies']]
        reference = sw.step(t, own, friends, escort, enemies, inp['own_mws'])
        intervenes = bool(decision['intervenes'])
        # 機体基準への変換が不正で介入を取り消した場合だけ、参照より少なくてよい（S1と同じ）
        _need(intervenes == reference['intervenes'] or (reference['intervenes'] and decision.get('mode') == 'R0_INVALID'),
              'intervention differs from the pure S1 reference', row)
        if not intervenes:
            _need(applied == nn, 'non-intervention time must keep the exact NN action', row)
            _need('s2_altitude' not in decision and 's2_shot' not in decision, 'S2 record on a non-intervention time', row)
            continue
        out['intervened'] += 1
        _need(set(applied) == set(nn), 'action keys changed', row)
        # 高度保持
        if flags['ALTITUDE_HOLD']:
            record = decision.get('s2_altitude')
            _need(record is not None, 'missing s2_altitude record', row)
            me = next(f for f in friends if f.name == own)
            index = s2.pitch_index([float(x) for x in row['pitch_table']], -me.p[2], flags['HOLD_ALTITUDE_M'])
            if index is None:
                _need(applied['pitch'] == nn['pitch'] and not record['applied'], 'pitch must stay NN when the table has no entry', row)
                out['pitch_kept_by_table'] += 1
            else:
                _need(applied['pitch'] == index and record['applied'] and record['index'] == index, 'pitch differs from the altitude-hold reference', row)
                out['pitch_changed'] += applied['pitch'] != nn['pitch']
        else:
            _need(applied['pitch'] == nn['pitch'] and 's2_altitude' not in decision, 'pitch changed without the altitude arm', row)
        # 護衛への射撃
        if not flags['FORCE_ESCORT_SHOT']:
            _need(all(applied[k] == nn[k] for k in SHOT_KEYS) and 's2_shot' not in decision, 'shot fields changed without the shot arm', row)
            continue
        record = decision.get('s2_shot')
        _need(record is not None, 'missing s2_shot record', row)
        index = None if sw.memory is None else s2.escort_track_index(enemies, sw.escort_at(t), is_escort_track)
        _need(record.get('track_index') == index, '(a) escort track index differs from the reference', row)
        in_range = index is not None and index < MAX_ENEMY_NUM
        gap_ok = in_range and s2.gap_allows(t, last_forced.get(own))
        if in_range:
            _need(record.get('gap_ok') == gap_ok, '(d) gap flag differs from the reference', row)
        out['shot_candidates'] += bool(gap_ok)
        launchable, rnorm = record.get('launchable'), record.get('rnorm')
        expected = bool(gap_ok and launchable is True and rnorm is not None and s2.rnorm_allows(rnorm))
        _need(bool(record['forced']) == expected, 'forced flag does not follow (a)-(d)', row)
        if expected:
            want = dict(target=index + 1, **FORCED_SHOT)
            _need(all(applied[k] == want[k] for k in SHOT_KEYS), 'forced shot fields are not (escort, min interval, max threshold)', row)
            last_forced[own] = t
            out['shot_forced'] += 1
            out['forced_min_rnorm'] = rnorm if out['forced_min_rnorm'] is None else min(out['forced_min_rnorm'], rnorm)
            out['forced_max_rnorm'] = rnorm if out['forced_max_rnorm'] is None else max(out['forced_max_rnorm'], rnorm)
        else:
            _need(all(applied[k] == nn[k] for k in SHOT_KEYS), 'shot fields changed although (a)-(d) do not all hold', row)
    return out
