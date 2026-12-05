"""EVFのHost検査の規則（純粋関数、stdlibのみ）。Kaggleで記録した1試合ぶんの、候補の Agent の control の記録（evf_control.jsonl.xz の行）を、
同じ試合の候補の deploy の記録（s1_legal.jsonl.xz の kind='deploy' の行）と突き合わせ、「自機MWSがある機体の回避の向きを、control の時刻の自機MWSで
deploy と同じ式で計算し直す（EVF）」が設計どおりにだけ起きたかを再計算で確かめる（experiments/2026-12-05_evf-design/design.md 4章）。
deploy の行そのもの（行動・判断）は、土台と同じ検査器（EVL は ev1_verify→l2_verify、L2 は l2_verify）が別に検査する。

control の行の形（外部traceが1行に1機ぶん）：dict(kind='evf_control', agent, team, record, post_dir)。
record は s1_adapter._evf_one の記録：parent, t, kind, applied, reason, tracks, directions, body_yaw, memory, turn, pitch, ev1, dst_dir, before_dir, away_azimuth。
post_dir は control が終わった後の actionInfo.dstDir（戦域逸脱・高度の補正の後）。機体への指令（agent.commands、C++のjson）は記録しない。

確かめること（1つでも欠ければ AssertionError）：
- 記録の kind は deploy_tick・update・early_first・early_cont だけ（invalid・no_deploy・deploy_tick_mismatch は0）。
- 記録の memory が、同じ機体の直前の deploy の記録（時刻・自機MWSの有無・NNの turn・pitch・回避した行の turn・pitch）と、
  この deploy の後に EVF が決めた turn（最初の早まった行）と一致する。control の時刻は deploy の 0・1・2 秒後。
- deploy と同じ時刻の行：deploy が自機MWSを見ていて、向きを変えず、記録の方向は deploy の記録の方向と同じ、
  計算値は純粋な参照の再計算と 1e-12 以内、deploy の記録の dstDir（Kaggleの実際の deploy の回避の式）と 1e-9 以内で一致する。
- それ以外の行：直前の deploy が回避していれば update（その turn・pitch）、していなければ、この deploy の後の最初の当てた行が early_first
  （NN の turn に EV1〈toward_nose のとき、Hostで ev1_reference.decide を再計算〉）、続く行が early_cont（最初の行の turn）。向きは再計算と 1e-12 以内。
  方向の和が退化した行は当てない。当てた行の before_dir は、同じ機体の1秒前の control の記録があればその post_dir と一致する。
- 自機MWSがあった deploy の刻みには、その時刻の deploy_tick の記録が必ずある（記録の欠けの確認）。"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _place in (HERE, HERE/'helpers'):
    if (_place/'evf_reference.py').exists():
        if str(_place) not in sys.path:
            sys.path.insert(0, str(_place))
        break
else:
    raise ImportError('evf_reference.py must sit next to evf_verify.py or in helpers/')
import evf_reference as evf
import ev1_reference as ev1

TOL_DIR = 1e-12      # 記録の dst_dir と Host の再計算（同じ純粋な参照、macOS/Linux の libm の差を見込む）
TOL_DEPLOY = 1e-9    # deploy の時刻の計算値と、deploy の記録の dstDir（Kaggle の numpy の計算）
TOL_DT = 1e-6        # 時刻の比較
TOL_AWAY = 1e-12
KINDS = ('deploy_tick', 'update', 'early_first', 'early_cont')
REASON_APPLIED = 'evasion direction recomputed from the current own MWS'
REASON_DEGENERATE = 'degenerate MWS direction'
REASON_DEPLOY = 'deploy tick: deploy already set the evasion direction'


def _vec(v, what):
    assert isinstance(v, list) and len(v) == 3 and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v), (what, v)
    return [float(x) for x in v]


def _dev(a, b):
    return max(abs(x - y) for x, y in zip(a, b))


def _azimuth(v):
    return math.atan2(v[1], v[0])


def _wrap(x):
    return math.atan2(math.sin(x), math.cos(x))


def deploy_index(deploys):
    """機体ごとの deploy の記録（時刻の昇順、時刻は重複しない）。"""
    out = {}
    for d in deploys:
        if d.get('kind') != 'deploy':
            continue
        name = d['fighter']
        out.setdefault(name, []).append((float(d['input']['t']), d))
    for name, v in out.items():
        v.sort(key=lambda x: x[0])
        assert all(b[0] - a[0] > TOL_DT for a, b in zip(v, v[1:])), ('deploy times must increase', name)
    return out


def _last_deploy(index, name, t):
    v = index.get(name)
    assert v, ('control row for a fighter without deploy records', name)
    best = None
    for td, d in v:
        if td <= t + TOL_DT:
            best = (td, d)
        else:
            break
    assert best is not None, ('control row before the first deploy', name, t)
    return best


def check_match(deploys, controls, toward_nose):
    """deploys：この試合の候補の deploy の記録。controls：evf_control の行。toward_nose：EV1 の旗（EVF の候補は True、LF は False）。
    戻り値は集計 dict。違反は AssertionError。"""
    assert isinstance(toward_nose, bool)
    index = deploy_index(deploys)
    c = dict(rows=0, deploy_tick=0, update=0, early_first=0, early_cont=0, degenerate=0, applied=0, early_applied=0, ev1_changed_early=0,
             reached=0, corrected=0, consecutive_checked=0, max_dev=0.0, max_deploy_dev=0.0, max_turn_change_deg=0.0, fighters=0)
    by_fighter = {}
    for row in controls:
        assert row.get('kind') == 'evf_control' and set(row) == {'kind', 'agent', 'team', 'record', 'post_dir'}, (row.get('kind'), sorted(row))
        rec = row['record']
        assert rec['parent'] is not None and rec['t'] is not None, ('invalid control row', rec.get('reason'))
        by_fighter.setdefault(rec['parent'], []).append(row)
    seen_ticks = set()
    for name, rows in by_fighter.items():
        rows.sort(key=lambda r: float(r['record']['t']))
        assert all(float(b['record']['t']) - float(a['record']['t']) > TOL_DT for a, b in zip(rows, rows[1:])), ('one control row per fighter and time', name)
        held = {}     # deploy の時刻 → (最初の早まった行の turn, その時刻)
        previous = None
        c['fighters'] += 1
        for row in rows:
            rec = row['record']
            t = float(rec['t'])
            kind = rec['kind']
            assert kind in KINDS, ('control row kind', name, t, kind, rec.get('reason'))
            td, d = _last_deploy(index, name, t)
            gap = t - td
            assert min(abs(gap - k) for k in (0.0, 1.0, 2.0)) <= TOL_DT, ('control time is not 0, 1 or 2 s after the deploy', name, t, td)
            assert row['agent'] == d['agent'] and row['team'] == d['team'], ('agent of the control row', name, t)
            directions = [_vec(x, 'direction') for x in rec['directions']]
            assert directions and rec['tracks'] == len(directions), ('own MWS tracks', name, t)
            yaw = rec['body_yaw']
            assert isinstance(yaw, float) and math.isfinite(yaw), ('body yaw', name, t)
            had = bool(d['mws_directions'])
            table = [float(x) for x in d['evasion_turn_table']]
            pitch_table = [float(x) for x in d['pitch_table']]
            nn = d['nn_action']
            applied_action = d['applied_action']
            hold = held.get(td)
            want_memory = dict(t=td, mws=had, nn_turn=int(nn['turn']), nn_pitch=int(nn['pitch']),
                               turn=int(applied_action['turn']) if had else (None if hold is None else hold[0]),
                               pitch=int(applied_action['pitch']) if had else int(nn['pitch']), early_t=None if hold is None else hold[1])
            assert rec['memory'] == want_memory, ('memory', name, t, rec['memory'], want_memory)
            pitch = want_memory['pitch']
            if gap <= TOL_DT:
                assert kind == 'deploy_tick' and had and not rec['applied'] and rec['reason'] == REASON_DEPLOY, ('deploy tick', name, t, kind)
                assert len(directions) == len(d['mws_directions']) and _dev(sum(directions, []), sum(d['mws_directions'], [])) <= 1e-12, ('deploy tick directions', name, t)
                got = evf.evasion_direction(directions, want_memory['turn'], pitch, table, pitch_table)
                assert got is not None and rec['dst_dir'] is not None, ('degenerate direction at a deploy tick', name, t)
                dev = _dev(_vec(rec['dst_dir'], 'dst_dir'), got['dst_dir'])
                deploy_dev = _dev(got['dst_dir'], _vec(d['dstDir'], 'deploy dstDir'))
                assert dev <= TOL_DIR and deploy_dev <= TOL_DEPLOY, ('deploy tick direction', name, t, dev, deploy_dev)
                assert rec['turn'] == want_memory['turn'] and rec['pitch'] == pitch and rec['before_dir'] is None and rec['ev1'] is None
                c['max_dev'] = max(c['max_dev'], dev)
                c['max_deploy_dev'] = max(c['max_deploy_dev'], deploy_dev)
                c['deploy_tick'] += 1
                seen_ticks.add((name, td))
            else:
                if had:
                    want_kind, turn = 'update', want_memory['turn']
                    assert rec['ev1'] is None
                elif hold is None:
                    want_kind, turn = 'early_first', want_memory['nn_turn']
                    if toward_nose:
                        g = ev1.decide(directions, yaw, turn, table)
                        e = rec['ev1']
                        assert isinstance(e, dict) and e['applied'] == g['applied'] and e['applied_turn'] == g['applied_turn'] and e['reason'] == g['reason'], ('EV1 on the first early row', name, t, e, g)
                        assert (e['away'] is None) == (g['away'] is None) and (g['away'] is None or abs(_wrap(e['away'] - g['away'])) <= TOL_AWAY), ('EV1 away', name, t)
                        turn = g['applied_turn']
                    else:
                        assert rec['ev1'] is None, ('EV1 record without EV1', name, t)
                else:
                    want_kind, turn = 'early_cont', hold[0]
                    assert rec['ev1'] is None
                assert kind == want_kind, ('control row kind', name, t, kind, want_kind)
                got = evf.evasion_direction(directions, turn, pitch, table, pitch_table)
                c[kind] += 1
                if got is None:
                    assert not rec['applied'] and rec['reason'] == REASON_DEGENERATE and rec['dst_dir'] is None, ('degenerate row', name, t)
                    c['degenerate'] += 1
                else:
                    assert rec['applied'] and rec['reason'] == REASON_APPLIED and rec['turn'] == turn and rec['pitch'] == pitch, ('applied row', name, t, rec['turn'], turn)
                    dev = _dev(_vec(rec['dst_dir'], 'dst_dir'), got['dst_dir'])
                    assert dev <= TOL_DIR, ('direction', name, t, dev)
                    c['max_dev'] = max(c['max_dev'], dev)
                    before = _vec(rec['before_dir'], 'before_dir')
                    if previous is not None and abs(float(previous['record']['t']) - (t - 1.0)) <= TOL_DT:
                        assert before == _vec(previous['post_dir'], 'post_dir'), ('before_dir is not the previous post_dir', name, t)
                        c['consecutive_checked'] += 1
                    post = _vec(row['post_dir'], 'post_dir')
                    if abs(_wrap(_azimuth(post) - _azimuth(got['dst_dir']))) <= 1e-9:
                        c['reached'] += 1
                    else:
                        c['corrected'] += 1
                    c['max_turn_change_deg'] = max(c['max_turn_change_deg'], abs(math.degrees(_wrap(_azimuth(got['dst_dir']) - _azimuth(before)))))
                    c['applied'] += 1
                    if want_kind in ('early_first', 'early_cont'):
                        c['early_applied'] += 1
                    if want_kind == 'early_first':
                        held[td] = (turn, t)
                        c['ev1_changed_early'] += turn != want_memory['nn_turn']
            _vec(row['post_dir'], 'post_dir')
            c['rows'] += 1
            previous = row
    # deploy の刻みで自機MWSがあった機体には、その時刻の deploy_tick の記録がある
    for name, v in index.items():
        for td, d in v:
            if d['mws_directions']:
                assert (name, td) in seen_ticks, ('missing deploy-tick control row', name, td)
    return c
