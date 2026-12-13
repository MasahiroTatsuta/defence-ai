"""HG（速攻型の相手を見たら守り役を早めに高く置く）のHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの合法入力の行から、
「引き金（hg_reference.step）が機体ごとに行の順で設計どおりに立ち、働いている行でだけ L1 を630秒より前に評価し、守り役の pitch を高度12,000m保持にする」
ことと、その下の土台 L2（D2の担当2機・W1・W2・Q1・630秒以降の守り役の turn）も L2 の規則どおりであることを、全行の再計算で確かめる。
設計: experiments/2026-12-08_hg-design/design.md。

腕（arm）：
- 'L2'：土台（L2 の提出ZIP）。hg・g2 の記録が無い。l2_verify.check_match(·,'L2',630.0)。引き金を記録の航跡へ当てた値を診断として返す（判定には使わない）。
- 'HGL'：L2＋HG。行の形は L2 と同じで、decision['hg']=dict(active, trigger_time, high_time, low_time, high, low, reason) が全行に、
  働いている行にだけ decision['g2']（G2H と同じ形）が増える。
  1. 引き金：機体（input['own']）ごとに、記録の順に hg_reference.step を記録の合法の航跡（input['enemies']、自チーム座標）で再計算し、
     記録と一致すること（reason は 'evaluated'。invalid は違反：設計で invalid 0件を求める）。
  2. 働いている行：g2 の記録を g2_verify と同じ規則（L1系統：保持の前の pitch は NN の値）で照合し、pitch を NN の値へ戻して g2 を除く。
     630秒より前の行は、l1 の記録を l1_reference.decide と照合し（L2 の630秒以降と同じ許容・境界）、そのうえで l1 を L2 の切り替え前の形
     （l2_reference.keep()、turn は l1 の前の値）へ戻す。
  3. 働いていない行：g2 の記録が無く、pitch は NN の値のまま。
  4. hg を除いた行を l2_verify.check_match(·,'L2',630.0) へ渡す（L2 の630秒以降の L1・切り替え前の不変・土台 Q1）。
- どちらの腕にも、E1/E2・Q2・S3・T1・EV1・PD・RC・N1 の記録が無いこと。
仕組みの確認の値（試合ごと。集計は analyze.py）：hg_triggered（どれかの行で働いた）、hg_trigger_time（機体ごとの最初の値の最小）、
g2_applied（高度保持が当たった行の数）、hold_altitudes_after_trigger_180（当たった行のうち、その機体の引き金の時刻＋180秒以降の守り役の高度の一覧）。"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers', HERE/'verify'):
    if (_place/'hg_reference.py').exists() and (_place/'l2_verify.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('hg_reference.py and l2_verify.py must sit next to hg_verify.py or in helpers/ or verify/')
import hg_reference as hg
import l1_reference as l1
import l2_reference as l2
import l2_verify
import g2_verify
import verify_reference as vr
from s1_reference import is_escort_track

Violation = vr.Violation
_need = vr._need
_near = vr._near
L2_SWITCH_S = 630.0
AFTER_TRIGGER_S = 180.0
ARMS = ('L2', 'HGL')
HG_FIELDS = {'active', 'trigger_time', 'high_time', 'low_time', 'high', 'low', 'reason'}
FORBIDDEN = ('e1', 'q2', 's3', 't1', 'ev1', 'pd', 'rc', 'n1')
HG_KEYS = ('hg_records', 'hg_active_rows', 'hg_before_switch_active_rows', 'hg_l1_early_applied', 'hg_l1_early_same_turn', 'hg_l1_early_boundary',
           'hg_l1_early_guard_rows', 'hg_fighters', 'hg_fighters_triggered')


def _enemies(inp, row):
    enemies = inp.get('enemies')
    _need(isinstance(enemies, list), 'recorded enemies must be a list', row)
    out = []
    for item in enemies:
        _need(isinstance(item, (list, tuple)) and len(item) == 2, 'recorded track must be [p, v]', row)
        out.append((tuple(item[0]), tuple(item[1])))
    return out


def replay(rows):
    """機体ごとに記録の順で hg_reference.step を当てた、行ごとの期待値（reason 抜き）。時刻の逆行・3次元でない航跡は Violation。"""
    states = {}
    out = []
    for row in rows:
        inp = row['input']
        own = inp['own']
        state = states.get(own) or hg.initial()
        try:
            new, record = hg.step(state, inp['t'], _enemies(inp, row), is_escort_track)
        except (ValueError, TypeError) as error:
            raise Violation('HG trigger cannot be replayed: %s' % error, row)
        states[own] = new
        out.append(record)
    return out


def _check_l1_early(row, out):
    """引き金が働いている630秒より前の行の l1 の記録（L2 の630秒以降と同じ照合）。戻り値は l1 を切り替え前の形へ戻した行。"""
    inp, applied, decision = row['input'], row['applied_action'], row['decision']
    record = decision.get('l1')
    _need(record is not None, 'missing l1 record', row)
    _need(decision.get('l2') == dict(switch_time=L2_SWITCH_S, active=False), 'l2 record differs from the elapsed time', row)
    _need(not str(record['reason']).startswith('invalid'), 'invalid L1 evaluation on an HG row', row)
    _need(record['reason'] != l2.keep()['reason'], 'L1 not evaluated on an active HG row before the switch time', row)
    before = record['nn_turn']
    _need(applied['turn'] == record['applied_turn'] and decision['applied_turn'] == record['applied_turn'], 'applied turn differs from the l1 record', row)
    own = inp['own']
    strikers = decision.get('strikers')
    assigned = l2_verify._assigned(decision)
    friends = [(f['name'], tuple(f['p']), f['ammo']) for f in inp['friends']]
    expected = l1.decide(own, friends, tuple(inp['escort']['p']), strikers, assigned, inp.get('own_mws'))
    same = (record['applied'] == expected['applied'] and record['guard'] == expected['guard'] and record['reason'] == expected['reason']
            and record['armed_supports'] == expected['armed_supports'] and record['station'] == expected['station'])
    for key, tol in (('distance', 1e-12), ('bearing', 2e-12)):
        a, b = record[key], expected[key]
        if (a is None) != (b is None):
            same = False
        elif a is not None:
            gap = abs(math.atan2(math.sin(a - b), math.cos(a - b))) if key == 'bearing' else abs(a - b)
            same = same and gap <= tol * (1.0 if key == 'bearing' else max(1.0, abs(b)))
    if not same:
        _need(strikers is not None and l2_verify._boundary(inp, strikers), 'HG early L1 record differs from the pure reference: %r vs %r' % (record, expected), row)
        out['hg_l1_early_boundary'] += 1
    if record['applied']:
        _need(strikers is not None and own not in strikers, 'guard turn outside a support fighter', row)
        _need(record['guard'] == own and assigned is False and inp.get('own_mws') is False, 'guard turn while assigned, under MWS or not the guard', row)
        _need(record['distance'] > l1.LEASH_M or _near(record['distance'], l1.LEASH_M), 'guard turn within the leash', row)
        _need(before == row['nn_action']['turn'], 'guard turn must start from the NN turn', row)
        # 方位から機体基準への変換と turn 表の選択を、記録した基底で独立に確かめる（Kaggle 側の s1_check と同じ式）
        b = record['bearing']
        wanted = [math.cos(b) * x + math.sin(b) * y for x, y in zip(*row['team_basis'])]
        body = math.atan2(sum(x * y for x, y in zip(wanted, row['body_basis'][1])), sum(x * y for x, y in zip(wanted, row['body_basis'][0])))
        native = record.get('body_relative_bearing')
        _need(native is not None and abs(math.atan2(math.sin(body - native), math.cos(body - native))) < 2e-11, 'guard body horizontal conversion differs', row)
        table = row['turn_table']
        errors = [abs(v - native) for v in table]
        low = min(errors)
        tie = [i for i, d in enumerate(errors) if abs(d - low) <= 1e-12]
        _need(record['applied_turn'] == (before if before in tie else min(tie)), 'guard turn is not the nearest turn of the table', row)
        out['hg_l1_early_applied'] += 1
        out['hg_l1_early_same_turn'] += record['applied_turn'] == before
    else:
        _need(record['applied_turn'] == before, 'turn changed without L1', row)
    out['hg_l1_early_guard_rows'] += record['guard'] == own
    keep = dict(l2.keep(), nn_turn=before, applied_turn=before)
    return dict(row, applied_action=dict(applied, turn=before), decision=dict(decision, l1=keep, applied_turn=before))


def check_match(rows, arm):
    """1試合ぶんの行を検査する。違反があれば Violation。戻り値は l2_verify の集計に HG・G2H の集計と仕組みの確認の値を足したもの。"""
    if arm not in ARMS:
        raise ValueError(arm)
    rows = list(rows)
    for row in rows:
        _need(row.get('kind', 'deploy') == 'deploy', 'only deploy rows are expected', row)
        for key in FORBIDDEN:
            _need(key not in row['decision'], '%s record in an HG match' % key, row)
    expected = replay(rows)
    out = dict.fromkeys(HG_KEYS + g2_verify.G2_KEYS, 0)
    out['g2_altitude_median_after_180s'] = out['guard_eligible_altitude_median_after_180s'] = None
    fighters = {}
    if arm == 'L2':
        for row, want in zip(rows, expected):
            _need(row['decision'].get('hg') is None and row['decision'].get('g2') is None, 'hg/g2 record in the L2 baseline', row)
            own = row['input']['own']
            if want['active'] and fighters.get(own) is None:
                fighters[own] = want['trigger_time']
            fighters.setdefault(own, None)
        base = l2_verify.check_match(rows, 'L2', L2_SWITCH_S)
        times = [t for t in fighters.values() if t is not None]
        return dict(base, **out, hg_triggered=False, hg_trigger_time=None, hold_altitudes_after_trigger_180=[], g2_applied_altitudes_after_180s=[],
                    would_trigger=bool(times), would_trigger_time=min(times) if times else None)
    base_rows = []
    applied_alts = []
    after_trigger = []
    for row, want in zip(rows, expected):
        inp, decision = row['input'], row['decision']
        own = inp['own']
        record = decision.get('hg')
        _need(record is not None, 'missing hg record', row)
        _need(set(record) == HG_FIELDS, 'hg record keys differ: %r' % sorted(record), row)
        _need(record['reason'] == 'evaluated', 'HG trigger evaluation was not clean: %r' % (record['reason'],), row)
        _need({k: record[k] for k in HG_FIELDS - {'reason'}} == want, 'hg record differs from the replay: %r vs %r' % (record, want), row)
        out['hg_records'] += 1
        fighters.setdefault(own, None)
        t = float(inp['t'])
        if want['active']:
            if fighters[own] is None:
                fighters[own] = want['trigger_time']
            out['hg_active_rows'] += 1
            g2rec = decision.get('g2')
            row = g2_verify._check_hold(row, out, applied_alts, 'L1')
            if g2rec['applied'] and t >= want['trigger_time'] + AFTER_TRIGGER_S:
                after_trigger.append(g2rec['altitude'])
            if t < L2_SWITCH_S:
                out['hg_before_switch_active_rows'] += 1
                row = _check_l1_early(row, out)
        else:
            _need(decision.get('g2') is None, 'g2 record on a row where HG is not active', row)
            _need(row['applied_action']['pitch'] == row['nn_action']['pitch'], 'pitch changed while HG is not active', row)
        base_rows.append(dict(row, decision={k: v for k, v in row['decision'].items() if k != 'hg'}))
    out['g2_altitude_median_after_180s'] = sorted(applied_alts)[len(applied_alts) // 2] if applied_alts else None
    out['hg_fighters'] = len(fighters)
    out['hg_fighters_triggered'] = sum(v is not None for v in fighters.values())
    times = [v for v in fighters.values() if v is not None]
    base = l2_verify.check_match(base_rows, 'L2', L2_SWITCH_S)
    return dict(base, **out, hg_triggered=bool(times), hg_trigger_time=min(times) if times else None,
                hold_altitudes_after_trigger_180=after_trigger, g2_applied_altitudes_after_180s=applied_alts,
                would_trigger=bool(times), would_trigger_time=min(times) if times else None)
