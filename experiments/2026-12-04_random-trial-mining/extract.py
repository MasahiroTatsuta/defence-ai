"""乱択の自然実験：手元の原票から、提出側（SubmissionAgent）の手番ごとの行を抽出する（新しい対戦0、判定に使わない）。

入力：各実験dirの accepted/*.json の output_root（受理された serial だけ）にある matches/<card>/ の
  s1_legal.jsonl.xz（合法入力・NNの行動・規則の差し替え・発射指令）、calls.jsonl.xz（NN入力。ここから自機→各航跡の
  RHead/RTail/RNorm と相手→自機の RNormE だけを正規表現で取り出す）、card.json、0/validation_results.json。
出力（大きいので scratchpad）：rows_<dir>.csv.gz（1行＝1機の1手番）、teams_<dir>.jsonl（1行＝1陣営試合）。
calls の行は (module, agent) ごとの順番で s1_legal の行と対にし、NNの行動5成分の一致を確かめる（不一致は RNorm を空にして数える）。
stdlib と numpy だけ。xz は1行ずつ読む。"""
import base64, csv, gzip, json, lzma, math, re, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path('/private/tmp/claude-501/s/948434886420/scratchpad/rtm')

DEFAULT_DIRS = [
    '2026-11-20_w1-exploration', '2026-11-20_w1-confirmation', '2026-11-21_d2-exploration', '2026-11-21_d2-confirmation',
    '2026-11-23_n1-exploration', '2026-11-23_w2-exploration', '2026-11-23_w2-confirmation', '2026-11-24_q1-exploration',
    '2026-11-24_q1-confirmation', '2026-11-26_l1-exploration', '2026-11-27_l2-exploration', '2026-11-27_l2-confirmation',
    '2026-11-28_e1-exploration', '2026-11-29_e1-confirmation', '2026-11-30_q2-exploration', '2026-11-30_q2-confirmation',
    '2026-12-01_s3-exploration', '2026-12-02_s3-confirmation', '2026-12-03_v1-screen', '2026-12-03_v2-screen',
    '2026-12-04_g2-exploration', '2026-12-04_g2-confirmation']

# 公開ルール/配布設定（s1_reference.PARAMS と同じ値）：相手護衛は自チーム系 x 105〜155km、高度10000±500m、水平速度180〜330m/s
def is_escort_track(p, v):
    sp = math.hypot(v[0], v[1])
    return 105000. <= p[0] <= 155000. and abs(-p[2] - 10000.) <= 500. and 180. <= sp <= 330.

RE_MOD = re.compile(r'"module":"(\w+)"')
RE_AGENT = re.compile(r'"agent":"([^"]+)"')
RE_KIND = re.compile(r'"kind":"(\w+)"')
RE_ACTION = re.compile(r'"action":\{"@":"list","items":\[\{"@":"dict","items":\[((?:\["\w+",-?\d+\],?)+)\]')
RE_PAIR = re.compile(r'\["(\w+)",(-?\d+)\]')
RE_FER = re.compile(r'\["friend_enemy_relative",\{"@":"array","dtype":"<f4","shape":\[(\d+),(\d+),(\d+)\],"data":"([A-Za-z0-9+/=]+)"\}\]')
RE_FERM = re.compile(r'\["friend_enemy_relative",\{"@":"array","dtype":"<f4","shape":\[(\d+),(\d+)\],"data":"([A-Za-z0-9+/=]+)"\}\]')

import numpy as np

COLS = ['mid', 'team', 'var', 'opp', 'blk', 'col', 'seed', 'f', 't', 'mode', 'strk', 'guard', 'p1', 'x', 'y', 'alt', 'spd', 'vz', 'ammo',
        'mws', 'nmws', 'mws_rel', 'nfr', 'own_esc_d', 'ntr', 'd1', 'c1', 'esc1', 'eesc_d', 'eesc_c',
        'nn_turn', 'nn_pitch', 'nn_tgt', 'nn_si', 'nn_st', 'ap_turn', 'ap_pitch', 'ap_tgt', 'ovr_turn', 'ovr_pitch', 'ovr_tgt', 'ovr_rules',
        'lf', 'tg_r', 'tg_c', 'tg_alt', 'tg_esc', 'tg_rn', 'tg_rh', 'tg_rt', 'tg_rne', 'nt_r', 'nt_esc', 'nt_rn', 'rn1', 'rne1', 'rn_min', 'rne_min',
        'join_ok']


def accepted_matches(d):
    base = ROOT / 'experiments' / d
    acc = sorted((base / 'accepted').glob('*.json'))
    roots = []
    for a in acc:
        j = json.loads(a.read_text())
        r = j.get('output_root')
        if r and not Path(r).is_absolute():
            r = str(base / r)   # 古いdirの受理票は実行dirからの相対パス（2026-11-21_d2-exploration の exploration_2）
        if r and Path(r).exists():
            roots.append(Path(r))
    if not roots:
        roots = sorted(base.glob('runs/*/job01/recovered/files/*'))
    seen = set()
    for r in roots:
        for m in sorted((r / 'matches').glob('*')):
            if not (m / 's1_legal.jsonl.xz').exists() or not (m / '0/validation_results.json').exists():
                continue
            card = json.loads((m / 'card.json').read_text())
            if card.get('mode', 'normal') != 'normal':
                continue
            key = card['card_id']
            if key in seen:
                continue
            seen.add(key)
            yield m, card


def calls_index(m):
    """(module, agent) -> list of (action dict, fer[5,5,6] or None, mask[5,5] or None)"""
    out = defaultdict(list)
    with lzma.open(m / 'calls.jsonl.xz', 'rt') as fh:
        for line in fh:
            k = RE_KIND.search(line)
            if not k or k.group(1) != 'step':
                continue
            mo = RE_MOD.search(line); ag = RE_AGENT.search(line); ac = RE_ACTION.search(line)
            if not (mo and ag and ac):
                continue
            action = {a: int(b) for a, b in RE_PAIR.findall(ac.group(1))}
            fer = RE_FER.search(line); ferm = RE_FERM.search(line)
            F = M = None
            if fer:
                sh = tuple(int(fer.group(i)) for i in (1, 2, 3))
                F = np.frombuffer(base64.b64decode(fer.group(4)), dtype='<f4').reshape(sh)
            if ferm:
                sh = (int(ferm.group(1)), int(ferm.group(2)))
                M = np.frombuffer(base64.b64decode(ferm.group(3)), dtype='<f4').reshape(sh)
            out[(mo.group(1), ag.group(1))].append((action, F, M))
    return out


def geom(own, tr):
    p, v = tr
    dx = [p[j] - own['p'][j] for j in range(3)]
    rng = math.sqrt(sum(x * x for x in dx))
    closing = -sum((v[j] - own['v'][j]) * dx[j] for j in range(3)) / rng if rng > 0 else 0.
    return rng, closing


def rule_flags(dec):
    """どの規則がどの成分を差し替えたか（decisionの applied と S1の介入）。"""
    rules = []
    turn = pitch = tgt = False
    if dec.get('intervenes'):
        turn = True; rules.append('s1')
    for k, comp in (('p1', ('turn', 'target')), ('l1', ('turn',)), ('w1', ('target',)), ('w2', ('target',)), ('q1', ('target',)),
                    ('e1', ('target',)), ('q2', ('target',)), ('s3', ('pitch',)), ('g2', ('pitch',)), ('n1', ('pitch',)), ('f1', ('target',))):
        r = dec.get(k)
        if isinstance(r, dict) and r.get('applied'):
            rules.append(k)
            if 'turn' in comp: turn = True
            if 'pitch' in comp: pitch = True
            if 'target' in comp: tgt = True
    return turn, pitch, tgt, '+'.join(rules)


def f(x, nd=1):
    if x is None:
        return ''
    if isinstance(x, bool):
        return int(x)
    if isinstance(x, float):
        if not math.isfinite(x):
            return ''
        return round(x, nd)
    return x


def process_match(mid, d, m, card, wr):
    vr = json.loads((m / '0/validation_results.json').read_text())['details']['0']
    diag = vr.get('diagnostics') or {}
    rows = []
    for line in lzma.open(m / 's1_legal.jsonl.xz', 'rt'):
        r = json.loads(line)
        if r.get('kind') == 'deploy':
            rows.append(r)
    if not rows:
        return None
    team = rows[0]['team']
    var = card['variant'] if team == card['color'] else card['opponent']
    opp = card['opponent'] if team == card['color'] else card['variant']
    ci = calls_index(m)
    used = defaultdict(int)
    stats = dict(rows=0, join_ok=0)
    per_f = defaultdict(list)
    for r in rows:
        inp = r['input']; dec = r.get('decision') or {}
        own = next(x for x in inp['friends'] if x['name'] == inp['own'])
        key = (r['module'].split('.')[0], r['agent'])
        lst = ci.get(key, [])
        idx = used[key]; used[key] += 1
        F = M = None; ok = False
        if idx < len(lst):
            act, F0, M0 = lst[idx]
            ok = all(act.get(k) == r['nn_action'].get(k) for k in r['nn_action'])
            if ok:
                F, M = F0, M0
        stats['rows'] += 1; stats['join_ok'] += int(ok)
        enem = inp['enemies']
        nn = r['nn_action']; ap = r['applied_action']
        ovt, ovp, ovg, rules = rule_flags(dec)
        # 差し替えの判定は、規則の記録に加え、nnとappliedの不一致も差し替えとする
        ovt = ovt or nn['turn'] != ap['turn']; ovp = ovp or nn['pitch'] != ap['pitch']; ovg = ovg or nn['target'] != ap['target']
        mws_dirs = r.get('mws_directions') or []
        mws_rel = None
        if mws_dirs:
            sx = sum(dd[0] for dd in mws_dirs); sy = sum(dd[1] for dd in mws_dirs)
            if sx or sy:
                mws_rel = math.degrees(math.atan2(sy, sx) - float(r['body_yaw']))
                mws_rel = (mws_rel + 180.) % 360. - 180.
        esc = inp['escort']
        own_esc_d = math.hypot(own['p'][0] - esc['p'][0], own['p'][1] - esc['p'][1]) if esc else None
        d1 = c1 = None; esc1 = None
        if enem:
            d1, c1 = geom(own, enem[0]); esc1 = is_escort_track(*enem[0])
        eesc = [(i, tr) for i, tr in enumerate(enem) if is_escort_track(*tr)]
        eesc_d = eesc_c = None
        if eesc:
            gg = [geom(own, tr) for _, tr in eesc]
            eesc_d, eesc_c = min(gg)

        def rel(k):  # k: 0-based track index
            if F is None or M is None or k >= F.shape[1] or M[0, k] <= 0:
                return (None, None, None, None)
            v = F[0, k]
            return (float(v[2]), float(v[0]) * 200000., float(v[1]) * 200000., float(v[5]))
        tg = ap['target']; tg_r = tg_c = tg_alt = None; tg_esc = None; tg_rn = tg_rh = tg_rt = tg_rne = None
        if 1 <= tg <= len(enem):
            tg_r, tg_c = geom(own, enem[tg - 1]); tg_alt = -enem[tg - 1][0][2]; tg_esc = is_escort_track(*enem[tg - 1])
            tg_rn, tg_rh, tg_rt, tg_rne = rel(tg - 1)
        nt = nn['target']; nt_r = nt_esc = nt_rn = None
        if 1 <= nt <= len(enem):
            nt_r, _ = geom(own, enem[nt - 1]); nt_esc = is_escort_track(*enem[nt - 1]); nt_rn = rel(nt - 1)[0]
        rn1 = rne1 = rn_min = rne_min = None
        if enem:
            rn1, _, _, rne1 = rel(0)
            vals = [rel(k) for k in range(len(enem))]
            rns = [x[0] for x in vals if x[0] is not None]; rnes = [x[3] for x in vals if x[3] is not None]
            rn_min = min(rns) if rns else None; rne_min = min(rnes) if rnes else None
        strk = inp['own'] in (dec.get('strikers') or [])
        guard = (dec.get('l1') or {}).get('guard') == inp['own']
        p1 = bool((dec.get('p1') or {}).get('applied'))
        rec = dict(mid=mid, team=team, var=var, opp=opp, blk=card['block'], col=card['color'], seed=card['seed'],
                   f=inp['own'].split('/')[-1], t=inp['t'], mode=dec.get('mode', ''), strk=strk, guard=guard, p1=p1,
                   x=own['p'][0], y=own['p'][1], alt=-own['p'][2], spd=math.hypot(own['v'][0], own['v'][1]), vz=-own['v'][2], ammo=own['ammo'],
                   mws=bool(inp.get('own_mws')), nmws=len(mws_dirs), mws_rel=mws_rel, nfr=len(inp['friends']), own_esc_d=own_esc_d,
                   ntr=len(enem), d1=d1, c1=c1, esc1=esc1, eesc_d=eesc_d, eesc_c=eesc_c,
                   nn_turn=nn['turn'], nn_pitch=nn['pitch'], nn_tgt=nn['target'], nn_si=nn['shotInterval'], nn_st=nn['shotThreshold'],
                   ap_turn=ap['turn'], ap_pitch=ap['pitch'], ap_tgt=ap['target'], ovr_turn=ovt, ovr_pitch=ovp, ovr_tgt=ovg, ovr_rules=rules,
                   lf=bool(r.get('launch_flag')), tg_r=tg_r, tg_c=tg_c, tg_alt=tg_alt, tg_esc=tg_esc, tg_rn=tg_rn, tg_rh=tg_rh, tg_rt=tg_rt, tg_rne=tg_rne,
                   nt_r=nt_r, nt_esc=nt_esc, nt_rn=nt_rn, rn1=rn1, rne1=rne1, rn_min=rn_min, rne_min=rne_min, join_ok=ok)
        wr.writerow([f(rec[c], 4 if c in ('tg_rn', 'nt_rn', 'rn1', 'rne1', 'rn_min', 'rne_min', 'tg_rne') else 1) for c in COLS])
    scores = vr.get('scores') or {}
    other = 'Red' if team == 'Blue' else 'Blue'
    sc = scores.get(team)
    win = None
    if sc is not None:
        win = 1.0 if sc > 0.5 else (0.0 if sc < 0.5 else 0.5)
    return dict(mid=mid, dir=d, card=card['card_id'], team=team, var=var, opp=opp, blk=card['block'], col=card['color'], seed=card['seed'],
                score=sc, win=win, hits=(diag.get('hit_counts') or {}).get(team), launched=(diag.get('launched_missiles') or {}).get(team),
                opp_hits=(diag.get('hit_counts') or {}).get(other), opp_launched=(diag.get('launched_missiles') or {}).get(other),
                spent=diag.get('spent_time'), step_count=vr.get('step_count'), end=vr.get('endReason'),
                alive=(vr.get('numAlives') or {}).get(team), opp_alive=(vr.get('numAlives') or {}).get(other), **stats)


def main(dirs, start_mid):
    OUT.mkdir(parents=True, exist_ok=True)
    mid = start_mid
    for d in dirs:
        rp = OUT / f'rows_{d}.csv.gz'; tp = OUT / f'teams_{d}.jsonl'
        if tp.exists() and rp.exists():
            print('skip', d, flush=True)
            mid += 100000
            continue
        n = 0
        with gzip.open(str(rp) + '.part', 'wt', newline='') as fh, open(str(tp) + '.part', 'w') as th:
            wr = csv.writer(fh); wr.writerow(COLS)
            for m, card in accepted_matches(d):
                try:
                    s = process_match(mid, d, m, card, wr)
                except Exception as e:  # 失敗は数えて残す
                    s = dict(mid=mid, dir=d, card=card.get('card_id'), error=repr(e))
                if s:
                    th.write(json.dumps(s) + '\n')
                mid += 1; n += 1
        Path(str(rp) + '.part').rename(rp); Path(str(tp) + '.part').rename(tp)
        print(d, n, flush=True)
        mid = start_mid + 100000 * (DEFAULT_DIRS.index(d) + 1) if d in DEFAULT_DIRS else mid


if __name__ == '__main__':
    args = sys.argv[1:]
    dirs = args or DEFAULT_DIRS
    # mid は dir ごとに 100000 刻みで重ならないようにする
    for d in dirs:
        base = 100000 * (DEFAULT_DIRS.index(d) + 1) if d in DEFAULT_DIRS else 9000000
        main([d], base)
