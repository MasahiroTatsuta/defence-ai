"""脅威の幾何の自然実験：手元の原票から、相手戦闘機の航跡が近い間の提出側の手番を抽出する（新しい対戦0・POST0、判定に使わない）。

入力：各実験dirの accepted/*.json の output_root にある matches/<card>/ の s1_legal.jsonl.xz（合法入力・NNの行動・規則の差し替え）、
card.json、0/validation_results.json。calls は読まない。
出力（scratchpad/thr）：
  rows_<dir>.csv.gz   … 自機MWSの無い行で、相手護衛でない最寄りの航跡が100km以内の行（1行＝1機の1手番）
  fighters_<dir>.jsonl … 機体ごとの最後の行の時刻・撃墜時刻（最後の行が試合の終わりの6秒以上前なら、その3秒後）・自機MWS区間の始まり
  teams_<dir>.jsonl    … 陣営試合ごとの勝ち・得点・命中・発射
座標は記録の合法入力（自チーム座標、z下向き）。方位は水平面で、右が正。turn は機体基準（dstAz_relative=True）で、正は右旋回。"""
import csv, gzip, json, lzma, math, sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path('/private/tmp/claude-501/s/948434886420/scratchpad/thr')
DIRS = ['2026-11-20_w1-exploration', '2026-11-20_w1-confirmation', '2026-11-21_d2-exploration', '2026-11-21_d2-confirmation',
        '2026-11-23_n1-exploration', '2026-11-23_w2-exploration', '2026-11-23_w2-confirmation', '2026-11-24_q1-exploration',
        '2026-11-24_q1-confirmation', '2026-11-26_l1-exploration', '2026-11-27_l2-exploration', '2026-11-27_l2-confirmation',
        '2026-11-28_e1-exploration', '2026-11-29_e1-confirmation', '2026-11-30_q2-exploration', '2026-11-30_q2-confirmation',
        '2026-12-01_s3-exploration', '2026-12-02_s3-confirmation', '2026-12-03_v1-screen', '2026-12-03_v2-screen',
        '2026-12-04_g2-exploration', '2026-12-04_g2-confirmation', '2026-12-05_v3-screen']
TURN = [-45, -30, -15, -10, -5, 0, 5, 10, 15, 30, 45]
PITCH = [-45, -30, -15, -10, -5, 0, 5, 10, 15]
COLS = ['card', 'team', 'f', 't', 'role', 'ovr_turn', 'ovr_pitch', 'ap_turn', 'ap_pitch', 'ap_tgt', 'tgt_is_thr', 'lf', 'ammo',
        'alt', 'spd', 'psi', 'x', 'y', 'R', 'Rh', 'beta', 'e_alt', 'e_spd', 'e_aspect', 'closing', 'n40', 'n60', 'own_esc_d']


def is_escort_track(p, v):
    sp = math.hypot(v[0], v[1])
    return 105000. <= p[0] <= 155000. and abs(-p[2] - 10000.) <= 500. and 180. <= sp <= 330.


def wrap(a):
    return (a + 180.) % 360. - 180.


def accepted_matches(d):
    base = ROOT / 'experiments' / d
    roots = []
    for a in sorted((base / 'accepted').glob('*.json')):
        r = json.loads(a.read_text()).get('output_root')
        if r and not Path(r).is_absolute():
            r = str(base / r)
        if r and Path(r).exists():
            roots.append(Path(r))
    seen = set()
    for r in roots:
        for m in sorted((r / 'matches').glob('*')):
            if not (m / 's1_legal.jsonl.xz').exists() or not (m / '0/validation_results.json').exists():
                continue
            card = json.loads((m / 'card.json').read_text())
            if card.get('mode', 'normal') != 'normal' or card['card_id'] in seen:
                continue
            seen.add(card['card_id'])
            yield m, card


def role_of(dec, own):
    if own in (dec.get('strikers') or []):
        return 'striker'
    if (dec.get('l1') or {}).get('guard') == own:
        return 'guard'
    if (dec.get('p1') or {}).get('applied'):
        return 'd2'
    return 'support'


def overridden(dec, nn, ap):
    turn = bool(dec.get('intervenes')) or nn['turn'] != ap['turn']
    pitch = nn['pitch'] != ap['pitch']
    for k, comp in (('p1', 'turn'), ('l1', 'turn'), ('s3', 'pitch'), ('g2', 'pitch'), ('n1', 'pitch'), ('t1', 'pitch'), ('ev1', 'turn')):
        r = dec.get(k)
        if isinstance(r, dict) and r.get('applied'):
            if comp == 'turn': turn = True
            else: pitch = True
    return turn, pitch


def r1(x, nd=1):
    return '' if x is None else round(x, nd)


def process(m, card, wr):
    vr = json.loads((m / '0/validation_results.json').read_text())['details']['0']
    diag = vr.get('diagnostics') or {}
    end_t = diag.get('spent_time')
    last = {}; mws_prev = {}; mws_starts = {}; team = None
    for line in lzma.open(m / 's1_legal.jsonl.xz', 'rt'):
        r = json.loads(line)
        if r.get('kind') != 'deploy':
            continue
        inp = r['input']; team = r['team']; own_name = inp['own']; f = own_name.split('/')[-1]; t = float(inp['t'])
        last[f] = t
        mws = bool(inp.get('own_mws')) or bool(r.get('mws_directions'))
        if mws and not mws_prev.get(f):
            mws_starts.setdefault(f, []).append(t)
        mws_prev[f] = mws
        if mws:
            continue
        own = next(x for x in inp['friends'] if x['name'] == own_name)
        p = own['p']; v = own['v']
        psi = math.degrees(math.atan2(v[1], v[0]))
        best = None; n40 = n60 = 0
        for k, (q, w) in enumerate(inp['enemies']):
            if is_escort_track(q, w):
                continue
            dx = [q[j] - p[j] for j in range(3)]
            R = math.sqrt(sum(z * z for z in dx))
            n40 += R <= 40000.; n60 += R <= 60000.
            if best is None or R < best[0]:
                best = (R, k, q, w, dx)
        if best is None or best[0] > 100000.:
            continue
        R, k, q, w, dx = best
        Rh = math.hypot(dx[0], dx[1])
        beta = wrap(math.degrees(math.atan2(dx[1], dx[0])) - psi)
        e_spd = math.hypot(w[0], w[1])
        # 相手の機首と「相手から自機への向き」の角度（0＝こちらを向いている）
        e_aspect = abs(wrap(math.degrees(math.atan2(w[1], w[0])) - math.degrees(math.atan2(-dx[1], -dx[0])))) if e_spd > 1. else None
        closing = -sum((w[j] - v[j]) * dx[j] for j in range(3)) / R if R > 0 else 0.
        dec = r.get('decision') or {}; nn = r['nn_action']; ap = r['applied_action']
        ot, op = overridden(dec, nn, ap)
        esc = inp.get('escort')
        own_esc_d = math.hypot(p[0] - esc['p'][0], p[1] - esc['p'][1]) if esc else None
        wr.writerow([card['card_id'], team, f, t, role_of(dec, own_name), int(ot), int(op), ap['turn'], ap['pitch'], ap['target'],
                     int(ap['target'] == k + 1), int(bool(r.get('launch_flag'))), own['ammo'],
                     r1(-p[2]), r1(math.hypot(v[0], v[1])), r1(psi), r1(p[0]), r1(p[1]), r1(R), r1(Rh), r1(beta), r1(-q[2]), r1(e_spd),
                     r1(e_aspect), r1(closing), n40, n60, r1(own_esc_d)])
    if team is None:
        return None, None
    fighters = []
    for f, tl in last.items():
        death = tl + 3. if (end_t is not None and tl < end_t - 6.) else None
        fighters.append(dict(card=card['card_id'], team=team, f=f, t_last=tl, death_t=death, end_t=end_t, mws_starts=mws_starts.get(f, [])))
    sc = (vr.get('scores') or {}).get(team); other = 'Red' if team == 'Blue' else 'Blue'
    var = card['variant'] if team == card['color'] else card['opponent']
    opp = card['opponent'] if team == card['color'] else card['variant']
    tm = dict(card=card['card_id'], team=team, var=var, opp=opp, blk=card.get('block'), col=card.get('color'), seed=card.get('seed'),
              score=sc, win=None if sc is None else (1.0 if sc > .5 else 0.0 if sc < .5 else .5), end_t=end_t,
              hits=(diag.get('hit_counts') or {}).get(team), launched=(diag.get('launched_missiles') or {}).get(team),
              opp_hits=(diag.get('hit_counts') or {}).get(other), opp_launched=(diag.get('launched_missiles') or {}).get(other),
              alive=(vr.get('numAlives') or {}).get(team), opp_alive=(vr.get('numAlives') or {}).get(other))
    return fighters, tm


def run_dir(d):
    rp = OUT / f'rows_{d}.csv.gz'; fp = OUT / f'fighters_{d}.jsonl'; tp = OUT / f'teams_{d}.jsonl'
    if rp.exists() and fp.exists() and tp.exists():
        return d, 'skip'
    n = err = 0
    with gzip.open(str(rp) + '.part', 'wt', newline='') as fh, open(str(fp) + '.part', 'w') as ff, open(str(tp) + '.part', 'w') as tt:
        wr = csv.writer(fh); wr.writerow(['dir'] + COLS)
        class W:
            def writerow(self, row): wr.writerow([d] + row)
        w = W()
        for m, card in accepted_matches(d):
            try:
                fighters, tm = process(m, card, w)
            except Exception as e:
                err += 1; tt.write(json.dumps(dict(card=card.get('card_id'), error=repr(e))) + '\n'); continue
            if tm:
                tm['dir'] = d; tt.write(json.dumps(tm) + '\n')
                for x in fighters:
                    x['dir'] = d; ff.write(json.dumps(x) + '\n')
            n += 1
    for p in (rp, fp, tp):
        Path(str(p) + '.part').rename(p)
    return d, f'{n} matches, {err} errors'


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    dirs = sys.argv[1:] or DIRS
    with Pool(4) as pool:
        for d, msg in pool.imap_unordered(run_dir, dirs):
            print(d, msg, flush=True)
