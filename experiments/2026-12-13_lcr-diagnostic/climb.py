"""LCR の速攻型の試合で、最初の突破役の行（引き金以降）ごとに、高度・最も近い「高く速い航跡」（護衛以外・高度≥10,500m・速さ≥400m/s）の距離と接近速度・
その航跡がこちらの突破役より前にいるか（突破役の速度方向との内積）・MWS・HR(a) が当たったかを climb.jsonl に書く（1試合1行、行の列）。"""
import glob, json, lzma, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'2026-12-12_lcr-confirmation/helpers'))
from s1_reference import is_escort_track
SRC = {'X': ROOT/'2026-12-11_lcr-exploration', 'C': ROOT/'2026-12-12_lcr-confirmation'}
ld = lambda x: eval(x) if isinstance(x, str) else x
spd = lambda v: math.sqrt(sum(x*x for x in v))


def match(m):
    card = json.load(open(m/'card.json')); vr = json.load(open(m/'0/validation_results.json')); d = vr['details']['0']; own = vr['own']
    sc = d['scores'][own]; t_end = float((d.get('diagnostics') or {}).get('spent_time') or 0)
    rows = [json.loads(l) for l in lzma.open(m/'s1_legal.jsonl.xz', 'rt')]
    s0 = None; hg_t = None; seq = []; last = {}
    for r in rows:
        i = r['input']; t = float(i['t']); me = i['own']; dec = r['decision']; last[me] = t
        st = ld(dec.get('strikers')) or []
        if s0 is None and st: s0 = st[0]
        hg = ld(dec.get('hg'))
        if hg and hg.get('active') and hg_t is None: hg_t = hg['trigger_time']
        if me != s0 or hg_t is None or t < hg_t - 30: continue
        fr = ld(i['friends']); en = ld(i['enemies']) or []; f = next(x for x in fr if x['name'] == me); myp, myv = f['p'], f['v']
        hf = []
        for p, v in en:
            if is_escort_track(p, v) or -p[2] < 10500 or spd(v) < 400: continue
            rel = [a - b for a, b in zip(p, myp)]; dist = math.sqrt(sum(x*x for x in rel)); rv = [a - b for a, b in zip(v, myv)]
            closing = -sum(a*b for a, b in zip(rel, rv)) / max(dist, 1.0)
            ahead = sum(a*b for a, b in zip(rel[:2], myv[:2])) / max(math.hypot(*rel[:2]) * math.hypot(*myv[:2]), 1e-9)
            hf.append((dist, closing, ahead))
        hh = ld(dec.get('hr_hold')) or {}
        near = min(hf) if hf else None
        seq.append([t, round(-myp[2]), round(near[0]) if near else None, round(near[1]) if near else None, round(near[2], 2) if near else None, ld(i['own_mws']), bool(hh.get('applied'))])
    dead = s0 in last and last[s0] + 3.0 < t_end - 1e-6
    return dict(opp=card['opponent'], color=card['color'], seed=card['seed'], score=sc, res='W' if sc > .5 else ('L' if sc < .5 else 'D'), hg_trigger=hg_t,
                striker=s0, striker_dead=last.get(s0) if dead else None, seq=seq)


def main(out):
    w = open(out, 'w'); n = 0
    for tag, D in SRC.items():
        for opp in ('HS3', 'HK2'):
            for m in sorted(glob.glob(str(D/f'runs/*/job01/recovered/files/*/matches/*_G_S_{opp}_*_LCR_normal'))):
                r = match(Path(m)); r['src'] = tag; w.write(json.dumps(r) + '\n'); n += 1
    w.close(); print('matches', n)


if __name__ == '__main__':
    main(sys.argv[1])
