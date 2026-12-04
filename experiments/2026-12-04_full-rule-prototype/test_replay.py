"""FR1の手元検査（再生）。新しい対戦0、Kaggle通信0。
G2独立追試の原票（G2H腕の提出側の合法入力 s1_legal.jsonl.xz、各行に NNの行動・適用した行動・判断・機体の向き・表がある）を、
(a) G2Hの提出ZIP（submissions/learnerr0_g2h_v120_20261204_experimental.zip、SHA a5a5dace…）から展開した元のadapter と
(b) FR1のadapter（source/helpers、FULL_RULE を実行時に切り替え）へ、試合ごと・機体のAgentごとに時刻順に再生する。
検査：
 1. 再生器の正しさ：(a) の行動・判断が記録と一致（浮動小数は相対1e-9）。
 2. 旗off：(b) の FULL_RULE=False が記録と一致（G2Hと同じ行動・判断）。
 3. 旗on：例外0（fr1 の invalid 0）・行動空間の中（target は航跡一覧とmaxEnemyNumの範囲）・決定的（同じ入力で2回同じ）・計算時間。
 4. 整合：G2Hの規則が決めた turn（S1・D2）は保つ、守り役が離れた行の turn と、突破役・守り役の pitch はG2Hと同じ、
    FR1の target はG2Hの射撃の規則（W1・W2・Q1・E1/S3(b)・Q2）で0にされない。
使い方：python3 -B test_replay.py --part 0 --parts 2（各partは results/replay_part<i>.json）→ python3 -B test_replay.py --merge 2"""
import argparse, copy, hashlib, importlib, json, lzma, math, statistics, sys, time, types, zipfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = HERE/'source'/'helpers'
G2H_ZIP = ROOT/'submissions/learnerr0_g2h_v120_20261204_experimental.zip'
G2H_SHA = 'a5a5dacef070d6dde28083086e53752245af9dfc68648da58902abfdc0734e2c'
G2H_DIR = Path('/private/tmp/claude-501/s/948434886420/scratchpad/fr1/g2h_zip')
RUNS = ROOT/'experiments/2026-12-04_g2-confirmation/runs'
OUT = HERE/'results'
KEYS = ('turn', 'pitch', 'target', 'shotInterval', 'shotThreshold')
INTERVALS = [5., 10., 20., 40., 80.]
THRESHOLDS = [0., .1, .2, .3, .4, .5]
MAX_ENEMY = 5


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def extract_g2h():
    assert sha(G2H_ZIP) == G2H_SHA, 'G2H submission ZIP changed'
    G2H_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(G2H_ZIP) as z:
        for name in z.namelist():
            target = G2H_DIR/name
            data = z.read(name)
            if not target.exists() or target.read_bytes() != data:
                target.write_bytes(data)


def package(name, paths):
    pkg = types.ModuleType(name); pkg.__path__ = [str(p) for p in paths]; sys.modules[name] = pkg


class RuntimeTable(list):
    def __bool__(self):
        raise ValueError('numpy table has no scalar truth value')


class Vec(list):
    pass


class Obs:
    def __init__(self, value): self.value = value
    def __call__(self): return self.value
    def at(self, key): return Obs(self.value[key])
    def __getitem__(self, key): return Obs(self.value[key])
    def at_p(self, path):
        v = self.value
        for k in path.strip('/').split('/'):
            v = v[k]
        return Obs(v)
    def contains_p(self, path):
        try:
            self.at_p(path); return True
        except (KeyError, TypeError):
            return False
    def items(self): return [(k, Obs(v)) for k, v in self.value.items()]


class Motion:
    """親座標＝自チーム座標（恒等）にした向きのstub。yaw は機体の水平の向き（記録の body_yaw − team_yaw）。"""
    def __init__(self, p, v, yaw=0.0): self.p = p; self.v = v; self.yaw = yaw
    def pos(self): return self.p
    def vel(self): return self.v
    def getHeight(self): return -self.p[2]
    def dirHtoP(self, v, *args):
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        return Vec([c*v[0]-s*v[1], s*v[0]+c*v[1], v[2]])
    def dirPtoH(self, v, *args):
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        return Vec([c*v[0]+s*v[1], -s*v[0]+c*v[1], v[2]])


class Origin:
    def relPtoB(self, v): return Vec(v)
    def relBtoP(self, v): return Vec(v)


class Track:
    def __init__(self, p, v): self.p = p; self.v = v
    def pos(self): return self.p
    def vel(self): return self.v


ORIGIN = Origin()


def setup(a, row):
    """記録の1行から、adapterが読む合法の状態（_snapshot の入力）をstubへ置く。親座標＝自チーム座標。"""
    inp = row['input']; own = inp['own']; esc = inp['escort']
    byname = {f['name']: f for f in inp['friends']}; byname[esc['name']] = esc
    names = [own] + [f['name'] for f in inp['friends'] if f['name'] != own] + [esc['name']]
    raw = {}
    for n in names:
        if n == esc['name']:
            raw[n] = dict(isAlive=True, weapon=dict(remMsls=0, missiles=[]), spec=dict(weapon=dict(numMsls=0), stealth=dict(rcsScale=16), sensor={}),
                          sensor=dict(mws=dict(track=[])))
        else:
            raw[n] = dict(isAlive=True, weapon=dict(remMsls=int(byname[n]['ammo']), missiles=[]),
                          spec=dict(weapon=dict(numMsls=8), stealth=dict(rcsScale=1), sensor=dict(radar={})), sensor=dict(mws=dict(track=[])))
    raw[own]['shared'] = dict(fighter={n: raw[n] for n in names if n != own})
    yaw = float(row['body_yaw']) - float(row['team_yaw'])
    t = float(inp['t'])
    a.parents = {'0': types.SimpleNamespace(isAlive=lambda: True, getFullName=lambda: own, observables=Obs(raw[own]))}
    a.ourMotion = [Motion(tuple(float(x) for x in byname[n]['p']), tuple(float(x) for x in byname[n]['v']), yaw if n == own else 0.0) for n in names]
    a.ourObservables = [Obs(raw[n]) for n in names]
    a.teamOrigin = ORIGIN
    a.manager = types.SimpleNamespace(getElapsedTime=lambda: t)
    a.lastTrackInfo = [Track(tuple(float(x) for x in p), tuple(float(x) for x in v)) for p, v in inp['enemies']]
    a.mws = [[types.SimpleNamespace() for _ in row['mws_directions']]]
    a.dstAz_relative = True
    a.turnTable = RuntimeTable(float(x) for x in row['turn_table'])
    a.evasion_turnTable = RuntimeTable(float(x) for x in row['evasion_turn_table'])
    a.pitchTable = RuntimeTable(float(x) for x in row['pitch_table'])
    a.shotIntervalTable = RuntimeTable(INTERVALS); a.shotThresholdTable = RuntimeTable(THRESHOLDS)
    a.maxEnemyNum = MAX_ENEMY; a.use_Rmax_fire = True; a.no_vertical_maneuver = False; a.use_altitude_command = False
    return own


def call(mod, a, own, row):
    t0 = time.perf_counter()
    out = mod.apply_turn(a, 0, own, a.ourMotion[0], a.ourObservables[0], a.mws[0], dict(row['nn_action']))
    dt = time.perf_counter() - t0
    return dict(out), json.loads(json.dumps(a._s1_last_decision)), dt


def close(x, y, path='', diffs=None):
    """記録（json）との比較。浮動小数は相対1e-9。食い違いの場所を diffs へ。"""
    if diffs is None:
        diffs = []
    if isinstance(x, bool) or isinstance(y, bool) or x is None or y is None or isinstance(x, str) or isinstance(y, str):
        if x != y:
            diffs.append((path, x, y))
    elif isinstance(x, (int, float)) and isinstance(y, (int, float)):
        if not (x == y or abs(float(x) - float(y)) <= 1e-9 * max(1.0, abs(float(x)), abs(float(y)))):
            diffs.append((path, x, y))
    elif isinstance(x, dict) and isinstance(y, dict):
        if set(x) != set(y):
            diffs.append((path + '/keys', sorted(set(x) ^ set(y)), None))
        for k in set(x) & set(y):
            close(x[k], y[k], path + '/' + str(k), diffs)
    elif isinstance(x, list) and isinstance(y, list):
        if len(x) != len(y):
            diffs.append((path + '/len', len(x), len(y)))
        for i, (a, b) in enumerate(zip(x, y)):
            close(a, b, path + '/%d' % i, diffs)
    else:
        diffs.append((path + '/type', type(x).__name__, type(y).__name__))
    return diffs


def matches(part, parts):
    files = sorted(RUNS.glob('*/job01/recovered/files/*/matches/*/s1_legal.jsonl.xz'))
    chosen = []
    for f in files:
        card = json.loads((f.parent/'card.json').read_text())
        if card['variant'] == 'G2H':
            chosen.append((f, card))
    return chosen[part::parts], len(files), len(chosen)


def g2h_filters(refs, row, dec, target):
    """FR1の target にG2Hの射撃の規則を当て、0にする規則の名前（無ければ空）。refs はG2Hの元の判定モジュール。"""
    if target == 0:
        return []
    inp = row['input']; own = inp['own']
    me = next(f for f in inp['friends'] if f['name'] == own)
    enemies = [(tuple(p), tuple(v)) for p, v in inp['enemies']]
    strikers = dec.get('strikers')
    if strikers is None:
        return []
    p1r = dec.get('p1') or {}
    assigned = None if str(p1r.get('reason')).startswith('invalid') else bool(p1r.get('applied'))
    esc = refs['s1'].is_escort_track
    hit = []
    if refs['w1'].decide(own, target, list(strikers), int(me['ammo']), enemies, MAX_ENEMY, esc)['applied']:
        hit.append('W1')
    if assigned is not None and refs['w2'].decide(own, target, list(strikers), assigned, int(me['ammo']), enemies, MAX_ENEMY, tuple(inp['escort']['p']), esc,
                                                  refs['d2'].incoming)['applied']:
        hit.append('W2')
    if refs['q1'].decide(own, target, list(strikers), tuple(me['p']), tuple(me['v']), enemies, MAX_ENEMY, esc)['applied']:
        hit.append('Q1')
    limit = refs['s3'].escort_range_limit(-float(me['p'][2]))
    if refs['s3'].decide_escort(target, list(strikers), tuple(me['p']), enemies, MAX_ENEMY, esc, limit)['applied']:
        hit.append('E1/S3b')
    if refs['q2'].decide(own, target, list(strikers), tuple(me['p']), tuple(me['v']), enemies, MAX_ENEMY, esc)['applied']:
        hit.append('Q2')
    return hit


def run(part, parts):
    extract_g2h()
    package('g2h_orig', [G2H_DIR]); package('fr1_test', [SRC, G2H_DIR])
    orig = importlib.import_module('g2h_orig.s1_adapter')
    new = importlib.import_module('fr1_test.s1_adapter')
    refs = {k: importlib.import_module('g2h_orig.%s_reference' % k) for k in ('s1', 'w1', 'w2', 'd2', 'q1', 's3', 'q2')}
    assert not getattr(orig, 'FULL_RULE', False) and new.FULL_RULE is True
    chosen, n_files, n_g2h = matches(part, parts)
    stats = Counter(); per_role = defaultdict(Counter); reasons = defaultdict(Counter); filt = Counter()
    times = dict(orig=[], off=[], on=[], off_warm=[])
    mismatch = dict(orig=[], off=[]); problems = []
    per_match = []
    for f, card in chosen:
        st_orig, st_new = {}, {}
        m = Counter(); first = dict(fr1_escort={}, g2h_escort_target={}, g2h_escort_launch={}); t_last = 0.0
        with lzma.open(f, 'rt') as h:
            for line in h:
                row = json.loads(line)
                if row.get('kind') != 'deploy' or not row.get('S1') or not str(row.get('module', '')).startswith('SubmissionAgent'):
                    continue
                stats['rows'] += 1; m['rows'] += 1
                agent = row['agent']
                a0 = st_orig.setdefault(agent, types.SimpleNamespace())
                a1 = st_new.setdefault(agent, types.SimpleNamespace())
                own = setup(a0, row); setup(a1, row)
                assert bool(row['input']['own_mws']) == (len(row['mws_directions']) > 0) or row['input']['own_mws'] is None
                # 1. 元のG2H adapter
                out, dec, dt = call(orig, a0, own, row)
                times['orig'].append(dt)
                d = ([('applied_action', out, row['applied_action'])] if out != row['applied_action'] else []) + close(dec, row['decision'], 'decision')
                if d:
                    stats['orig_mismatch'] += 1
                    if len(mismatch['orig']) < 20:
                        mismatch['orig'].append(dict(file=str(f.relative_to(ROOT)), t=row['input']['t'], own=own, diffs=[list(map(str, x)) for x in d[:6]]))
                # 2. FR1 adapter、旗off
                new.FULL_RULE = False
                out_off, dec_off, dt = call(new, a1, own, row)
                times['off'].append(dt)
                d = ([('applied_action', out_off, row['applied_action'])] if out_off != row['applied_action'] else []) + close(dec_off, row['decision'], 'decision')
                if d:
                    stats['off_mismatch'] += 1
                    if len(mismatch['off']) < 20:
                        mismatch['off'].append(dict(file=str(f.relative_to(ROOT)), t=row['input']['t'], own=own, diffs=[list(map(str, x)) for x in d[:6]]))
                # 3. FR1 adapter、旗on（2回）
                new.FULL_RULE = True
                out1, dec1, dt1 = call(new, a1, own, row)
                out2, dec2, dt2 = call(new, a1, own, row)
                new.FULL_RULE = False
                out3, dec3, dt3 = call(new, a1, own, row)   # 同じ時刻の2回目以降は相手護衛の記憶の更新が省かれるので、FR1の追加分は on と off（どちらも2回目以降）の差で測る
                new.FULL_RULE = True
                if out3 != out_off or dec3 != dec_off:
                    stats['off_repeat_differs'] += 1
                times['on'].append(dt1); times['off_warm'].append(dt3)
                if out1 != out2 or dec1 != dec2:
                    stats['nondeterministic'] += 1
                    problems.append(dict(kind='nondeterministic', file=str(f.relative_to(ROOT)), t=row['input']['t'], own=own))
                r = dec1.get('fr1') or {}
                if str(r.get('reason')).startswith('invalid'):
                    stats['fr1_invalid'] += 1
                    if len(problems) < 50:
                        problems.append(dict(kind='invalid', reason=r.get('reason'), file=str(f.relative_to(ROOT)), t=row['input']['t'], own=own))
                if not r.get('applied'):
                    stats['fr1_not_applied'] += 1; reasons['not_applied'][str(r.get('reason'))] += 1
                n_tracks = len(row['input']['enemies'])
                ok = (set(out1) == set(row['nn_action']) and 0 <= out1['turn'] < len(row['turn_table']) and 0 <= out1['pitch'] < len(row['pitch_table'])
                      and 0 <= out1['target'] <= min(n_tracks, MAX_ENEMY) and 0 <= out1['shotInterval'] < len(INTERVALS) and 0 <= out1['shotThreshold'] < len(THRESHOLDS)
                      and all(isinstance(out1[k], int) and not isinstance(out1[k], bool) for k in out1))
                if not ok:
                    stats['out_of_space'] += 1
                    problems.append(dict(kind='out_of_space', out=out1, file=str(f.relative_to(ROOT)), t=row['input']['t'], own=own))
                if not r.get('applied'):
                    continue
                fd = r['decision']; role = fd['role']
                g2h = row['applied_action']; mws = bool(row['input']['own_mws'])
                stats['fr1_applied'] += 1; m['fr1_applied'] += 1
                per_role[role]['rows'] += 1
                for k in KEYS:
                    if out1[k] != g2h[k]:
                        per_role[role]['changed_' + k] += 1; stats['changed_' + k] += 1; m['changed_' + k] += 1
                if any(out1[k] != g2h[k] for k in KEYS):
                    stats['changed_any'] += 1
                reasons['turn'][fd.get('turn_reason')] += 1; reasons['pitch'][fd.get('pitch_reason')] += 1; reasons['target'][fd.get('target_reason')] += 1
                reasons['role_mws'][role + (':MWS' if mws else '')] += 1
                if out1['target'] >= 1:
                    stats['fr1_target_rows'] += 1; m['fr1_target_rows'] += 1; per_role[role]['target_rows'] += 1
                if g2h['target'] >= 1:
                    stats['g2h_target_rows'] += 1; m['g2h_target_rows'] += 1; per_role[role]['g2h_target_rows'] += 1
                # NNの値が残る次元（FR1が keep した turn のうち規則でないもの、pitch None）
                if fd['turn'][0] == 'keep' and fd.get('turn_reason') not in ('S1 intercept', 'D2 lead'):
                    stats['nn_turn_kept'] += 1; reasons['nn_turn_kept'][fd.get('turn_reason')] += 1
                if fd.get('pitch') is None:
                    stats['nn_pitch_kept'] += 1; reasons['nn_pitch_kept'][fd.get('pitch_reason')] += 1
                # 4. 整合
                mode = row['decision'].get('mode')
                if not mws and mode in ('STRIKE', 'SEARCH') and out1['turn'] != g2h['turn']:
                    stats['S1_turn_not_kept'] += 1
                if (row['decision'].get('p1') or {}).get('applied') and not mws and out1['turn'] != g2h['turn']:
                    stats['D2_turn_not_kept'] += 1
                if (row['decision'].get('l1') or {}).get('applied'):
                    stats['L1_rows'] += 1
                    if out1['turn'] != g2h['turn']:
                        stats['L1_turn_differs'] += 1
                for key, name in (('s3', 'S3a'), ('g2', 'G2H')):
                    rec = row['decision'].get(key) or {}
                    if rec.get('applied'):
                        stats[name + '_rows'] += 1
                        if out1['pitch'] != g2h['pitch']:
                            stats[name + '_pitch_differs'] += 1
                # 相手護衛を撃てる最初の時刻（FR1の標的の規則）と、G2Hが実際に相手護衛を狙った・撃った最初の時刻
                tt = float(row['input']['t']); t_last = max(t_last, tt)
                def escort_index(k, inp=row['input']):
                    if not 1 <= k <= len(inp['enemies']):
                        return False
                    p, v = inp['enemies'][k - 1]
                    return refs['s1'].is_escort_track(tuple(float(x) for x in p), tuple(float(x) for x in v))
                if fd.get('target_reason') == 'escort':
                    stats['escort_eligible_rows'] += 1; first['fr1_escort'].setdefault(role, tt)
                    if g2h['target'] != out1['target']:
                        stats['escort_eligible_g2h_other_target'] += 1
                if escort_index(g2h['target']):
                    first['g2h_escort_target'].setdefault(role, tt)
                    if row.get('launch_flag'):
                        stats['g2h_escort_launch_rows'] += 1; first['g2h_escort_launch'].setdefault(role, tt)
                hit = g2h_filters(refs, row, dec1, out1['target'])
                for h in hit:
                    filt[h] += 1
                if hit:
                    stats['target_zeroed_by_G2H_rules'] += 1
                    if len(problems) < 80:
                        problems.append(dict(kind='target_against_G2H_rule', rules=hit, file=str(f.relative_to(ROOT)), t=row['input']['t'], own=own, target=out1['target']))
        per_match.append(dict(file=str(f.relative_to(ROOT)), opponent=card['opponent'], color=card['color'], block=card['block'], t_last=t_last,
                              first={k: (min(v.values()) if v else None) for k, v in first.items()},
                              first_by_role={k: dict(v) for k, v in first.items()}, **m))
        stats['matches'] += 1
    def summary(xs):
        xs = sorted(xs)
        return dict(n=len(xs), mean=statistics.fmean(xs) if xs else None, p99=xs[int(.99*(len(xs)-1))] if xs else None, max=xs[-1] if xs else None)
    result = dict(part=part, parts=parts, files_total=n_files, g2h_matches_total=n_g2h, stats=dict(stats), per_role={k: dict(v) for k, v in per_role.items()},
                  reasons={k: dict(v.most_common()) for k, v in reasons.items()}, g2h_rule_hits=dict(filt), mismatch=mismatch, problems=problems[:80],
                  seconds=dict(orig=summary(times['orig']), off=summary(times['off']), on=summary(times['on']),
                               off_warm=summary(times['off_warm']), fr1_extra=summary([b - a for a, b in zip(times['off_warm'], times['on'])])),
                  per_match=per_match)
    OUT.mkdir(exist_ok=True)
    (OUT/('replay_part%d.json' % part)).write_text(json.dumps(result, ensure_ascii=False, indent=1))
    print(json.dumps(dict(part=part, stats=dict(stats), seconds=result['seconds']), ensure_ascii=False))


def merge(parts):
    rs = [json.loads((OUT/('replay_part%d.json' % i)).read_text()) for i in range(parts)]
    stats = Counter(); per_role = defaultdict(Counter); reasons = defaultdict(Counter); filt = Counter()
    for r in rs:
        stats.update(r['stats']); filt.update(r['g2h_rule_hits'])
        for k, v in r['per_role'].items():
            per_role[k].update(v)
        for k, v in r['reasons'].items():
            reasons[k].update(v)
    per_match = [m for r in rs for m in r['per_match']]
    sec = {k: dict(n=sum(r['seconds'][k]['n'] for r in rs), mean=sum(r['seconds'][k]['mean'] * r['seconds'][k]['n'] for r in rs) / max(1, sum(r['seconds'][k]['n'] for r in rs)),
                   max=max(r['seconds'][k]['max'] for r in rs), p99_max_of_parts=max(r['seconds'][k]['p99'] for r in rs)) for k in ('orig', 'off', 'on', 'off_warm', 'fr1_extra')}
    n = max(1, stats['matches'])
    by_opp = defaultdict(lambda: Counter())
    for m in per_match:
        by_opp[m['opponent']].update({k: v for k, v in m.items() if isinstance(v, int)}); by_opp[m['opponent']]['n'] += 1
    passed = (stats['orig_mismatch'] == 0 and stats['off_mismatch'] == 0 and stats['fr1_invalid'] == 0 and stats['out_of_space'] == 0
              and stats['nondeterministic'] == 0 and stats['off_repeat_differs'] == 0 and stats['S1_turn_not_kept'] == 0 and stats['D2_turn_not_kept'] == 0
              and stats['S3a_pitch_differs'] == 0 and stats['G2H_pitch_differs'] == 0 and stats['target_zeroed_by_G2H_rules'] == 0)
    def quant(xs):
        xs = sorted(xs)
        return None if not xs else dict(n=len(xs), p10=xs[int(.1*(len(xs)-1))], median=xs[int(.5*(len(xs)-1))], p90=xs[int(.9*(len(xs)-1))], mean=statistics.fmean(xs))
    timing = {}
    for opp in sorted({m['opponent'] for m in per_match}) + ['all']:
        ms = [m for m in per_match if opp in ('all', m['opponent'])]
        both = [m for m in ms if m['first']['fr1_escort'] is not None and m['first']['g2h_escort_launch'] is not None]
        timing[opp] = dict(matches=len(ms), fr1_escort_eligible=sum(m['first']['fr1_escort'] is not None for m in ms),
                           g2h_escort_launch=sum(m['first']['g2h_escort_launch'] is not None for m in ms),
                           eligible_without_g2h_launch=sum(m['first']['fr1_escort'] is not None and m['first']['g2h_escort_launch'] is None for m in ms),
                           launch_without_fr1_eligible=sum(m['first']['fr1_escort'] is None and m['first']['g2h_escort_launch'] is not None for m in ms),
                           first_eligible_s=quant([m['first']['fr1_escort'] for m in ms if m['first']['fr1_escort'] is not None]),
                           delay_g2h_launch_minus_fr1_eligible_s=quant([m['first']['g2h_escort_launch'] - m['first']['fr1_escort'] for m in both]),
                           striker_delay_s=quant([m['first_by_role']['g2h_escort_launch']['striker'] - m['first_by_role']['fr1_escort']['striker'] for m in ms
                                                  if 'striker' in m['first_by_role']['fr1_escort'] and 'striker' in m['first_by_role']['g2h_escort_launch']]))
    result = dict(status='passed' if passed else 'review', g2h_zip_sha256=G2H_SHA, escort_timing=timing, source_sha256={p.name: sha(p) for p in sorted(SRC.glob('*.py'))},
                  matches=stats['matches'], rows=stats['rows'], stats=dict(stats), per_match_mean={k: stats[k] / n for k in stats if k.startswith(('changed_', 'fr1_target', 'g2h_target', 'rows', 'fr1_applied'))},
                  by_opponent_per_match={o: {k: v / c['n'] for k, v in c.items() if k != 'n'} | dict(n=c['n']) for o, c in by_opp.items()},
                  per_role={k: dict(v) for k, v in per_role.items()}, reasons={k: dict(v.most_common()) for k, v in reasons.items()},
                  g2h_rule_hits=dict(filt), seconds=sec, mismatch={k: [x for r in rs for x in r['mismatch'][k]][:20] for k in ('orig', 'off')},
                  problems=[x for r in rs for x in r['problems']][:80])
    (OUT/'replay.json').write_text(json.dumps(result, ensure_ascii=False, indent=1))
    print(json.dumps({k: result[k] for k in ('status', 'matches', 'rows', 'stats', 'seconds')}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--part', type=int, default=0); ap.add_argument('--parts', type=int, default=1)
    ap.add_argument('--merge', type=int, default=0); ap.add_argument('--limit', type=int, default=0)
    args = ap.parse_args()
    if args.merge:
        merge(args.merge)
    else:
        if args.limit:
            _m = matches
            matches = lambda part, parts: (lambda r: (r[0][:args.limit], r[1], r[2]))(_m(part, parts))
        run(args.part, args.parts)
