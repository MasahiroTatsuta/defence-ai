"""LCD探索（LC・LCD 腕）の速攻型の試合で、競争の型を数える。新しい対戦0・POST0。
1試合1行：結果・終了時刻・こちらが相手護衛へ初めて撃った時刻／撃った機の役割・高度・距離・発射数、
負けた試合の終了時点での突破役の生死と相手護衛までの距離、相手の高く速い航跡がこちらの護衛の60km以内に入った時刻。"""
import glob, json, lzma, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'2026-12-13_lcd-exploration/helpers'))
from s1_reference import is_escort_track
D = ROOT/'2026-12-13_lcd-exploration'

def ld(x):
    if not isinstance(x, str): return x
    try: return eval(x, {'__builtins__': {}}, {'True': True, 'False': False, 'None': None, 'inf': math.inf, 'nan': math.nan})
    except Exception: return x

def match(m):
    card = json.load(open(m/'card.json')); vr = json.load(open(m/'0/validation_results.json'))
    d = vr['details']['0']; own = vr['own']; sc = d['scores'][own]
    t_end = float((d.get('diagnostics') or {}).get('spent_time') or 0)
    rows = [json.loads(l) for l in lzma.open(m/'s1_legal.jsonl.xz', 'rt')]
    esc_shots = []; t_them = None; last = {}; strikers = set(); esc_track_last = None
    for r in rows:
        if r.get('kind') != 'deploy': continue
        i = ld(r['input']); t = float(i['t']); dec = ld(r['decision'])
        st = dec.get('strikers') if isinstance(dec, dict) else None
        if st: strikers.update(st)
        me = next((f for f in i['friends'] if f['name'] == i['own']), None)
        en = i['enemies'] or []
        esc_tracks = [(p, v) for p, v in en if is_escort_track(p, v)]
        if esc_tracks: esc_track_last = (t, esc_tracks[0][0])
        if me is not None:
            last[i['own']] = dict(t=t, p=me['p'], v=me['v'], ammo=me['ammo'], esc=esc_tracks[0][0] if esc_tracks else None)
        oe = i.get('escort')
        for p, v in en:
            if is_escort_track(p, v): continue
            if -p[2] >= 10500 and math.hypot(*v) >= 400 and oe is not None and t_them is None and math.dist(p, oe['p']) <= 60000:
                t_them = t
        if ld(r.get('launch_flag')) is True:
            a = ld(r['applied_action']); k = a['target']
            if 1 <= k <= len(en) and is_escort_track(*en[k-1]) and me is not None:
                esc_shots.append(dict(t=t, who=i['own'], striker=i['own'] in (st or []), alt=round(-me['p'][2]), rng=round(math.dist(me['p'], en[k-1][0])), spd=round(math.hypot(*me['v']))))
    alive_end = {n: (abs(x['t'] - max(y['t'] for y in last.values())) <= 6) for n, x in last.items()}
    st_info = []
    for n in sorted(strikers):
        x = last.get(n)
        if x is None: continue
        dist = None
        if esc_track_last is not None: dist = round(math.dist(x['p'], esc_track_last[1]))
        st_info.append(dict(name=n, last_t=x['t'], alive_end=alive_end.get(n), alt=round(-x['p'][2]), dist_to_esc=dist, ammo=x['ammo']))
    return dict(opp=card['opponent'], color=card['color'], seed=card['seed'], arm=card['variant'], score=sc,
                res='W' if sc > .5 else ('L' if sc < .5 else 'D'), t_end=t_end, t_them=t_them,
                first_esc_shot=esc_shots[0] if esc_shots else None, n_esc_shots=len(esc_shots), strikers=st_info)

def main(out):
    ms = sorted(glob.glob(str(D/'runs/*/job01/recovered/files/*/matches/*_G_S_H[SK][23]_*_normal')))
    with open(out, 'w') as w:
        for m in ms:
            w.write(json.dumps(match(Path(m))) + '\n')
    print(len(ms))

if __name__ == '__main__':
    main(sys.argv[1])
