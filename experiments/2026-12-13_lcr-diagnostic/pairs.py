"""LCR探索・追試の G の試合を、同じ seed・相手・色の LC と LCR の組にして、試合ごとの要約を pairs.jsonl に書く。新しい対戦0、判定には使わない。
要約：得点・勝敗・生き残り・終わり方・時刻、突破役（最初の strikers）と落ちた時刻・高度、こちらの護衛（input.escort）の消えた時刻、
相手護衛と識別した航跡（s1_reference.is_escort_track）への発射（時刻・誰が・距離・高度）、HG の引き金・HR の gate・HR(a) の行。"""
import glob, json, lzma, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'2026-12-12_lcr-confirmation/helpers'))
from s1_reference import is_escort_track
SRC = {'X': ROOT/'2026-12-11_lcr-exploration', 'C': ROOT/'2026-12-12_lcr-confirmation'}
ld = lambda x: eval(x) if isinstance(x, str) else x


def match(m):
    card = json.load(open(m/'card.json'))
    vr = json.load(open(m/'0/validation_results.json')); d = vr['details']['0']; own = vr['own']; opp_side = 'Blue' if own == 'Red' else 'Red'
    sc = d['scores'][own]; res = 'W' if sc > .5 else ('L' if sc < .5 else 'D'); dg = d.get('diagnostics') or {}
    rows = [json.loads(l) for l in lzma.open(m/'s1_legal.jsonl.xz', 'rt')]
    last = {}; alt_last = {}; tmax = 0.0; strikers0 = None; esc_seen = None; esc_gone = None; launches = []; hg_t = None; hr_g = False; hold = 0; hold_alt = []
    sees_escort = None; min_esc_d = {}
    for r in rows:
        i = r['input']; t = float(i['t']); me = i['own']; tmax = max(tmax, t); last[me] = t
        fr = ld(i['friends']); en = ld(i['enemies']) or []; esc = ld(i['escort']); dec = r['decision']
        myp = next(f['p'] for f in fr if f['name'] == me); alt_last[me] = -myp[2]
        st = ld(dec.get('strikers')) or []
        if strikers0 is None and st: strikers0 = list(st)
        if esc is not None: esc_seen = t
        elif esc_seen is not None and esc_gone is None: esc_gone = t
        hg = ld(dec.get('hg')); hr = ld(dec.get('hr')); hh = ld(dec.get('hr_hold'))
        if hg and hg.get('active') and hg_t is None: hg_t = hg['trigger_time']
        if hr and hr.get('gated'): hr_g = True
        if hh and hh.get('applied'): hold += 1; hold_alt.append(-myp[2])
        ed = [math.dist(myp, p) for p, v in en if is_escort_track(p, v)]
        if ed:
            if sees_escort is None: sees_escort = t
            if me in st: min_esc_d[me] = min(min_esc_d.get(me, 1e9), min(ed))
        if r.get('launch_flag'):
            k = r['applied_action']['target']; kind = None; rng = None
            if 1 <= k <= len(en):
                p, v = en[k-1]; kind = 'escort' if is_escort_track(p, v) else ('high' if -p[2] >= 10500 else 'low'); rng = round(math.dist(myp, p))
            launches.append(dict(t=t, by=me, striker=me in st, kind=kind, range=rng, alt=round(-myp[2])))
    t_end = float(dg.get('spent_time') or tmax + 1.0)
    dead = {k: v for k, v in last.items() if v + 3.0 < t_end - 1e-6}
    s = strikers0[0] if strikers0 else None
    el = [x for x in launches if x['kind'] == 'escort']
    return dict(src=None, opp=card['opponent'], color=card['color'], arm=card['variant'], unit=card['unit'], job=card['job'], seed=card['seed'],
                res=res, score=sc, end=d['endReason'], t_end=t_end, alive_own=d['numAlives'][own], alive_opp=d['numAlives'][opp_side],
                hits_own=(dg.get('hit_counts') or {}).get(own), hits_opp=(dg.get('hit_counts') or {}).get(opp_side),
                shots_own=(dg.get('launched_missiles') or {}).get(own), shots_opp=(dg.get('launched_missiles') or {}).get(opp_side),
                striker=s, striker_dead=dead.get(s), striker_alt_last=round(alt_last.get(s, 0)), dead=dead, own_escort_gone=esc_gone,
                first_escort_launch=el[0]['t'] if el else None, escort_launches=len(el), escort_launches_by_striker=sum(x['striker'] for x in el),
                first_escort_launch_range=el[0]['range'] if el else None, first_escort_launch_alt=el[0]['alt'] if el else None,
                launches=len(launches), sees_escort=sees_escort, striker_min_escort_dist=round(min_esc_d[s]) if s in min_esc_d else None,
                hg_trigger=hg_t, hr_gated=hr_g, hold_rows=hold, hold_alt_med=sorted(hold_alt)[len(hold_alt)//2] if hold_alt else None)


def main(out):
    w = open(out, 'w'); n = 0
    for tag, D in SRC.items():
        for m in sorted(glob.glob(str(D/'runs/*/job01/recovered/files/*/matches/*_G_*_normal'))):
            r = match(Path(m)); r['src'] = tag; w.write(json.dumps(r) + '\n'); n += 1
    w.close(); print('matches', n)


if __name__ == '__main__':
    main(sys.argv[1])
