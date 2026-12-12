"""LCR の速攻型の試合で、引き金以降の各突破役（その行の strikers に入っている機）の行ごとに、護衛以外の相手航跡のうち前方（水平の向きの cos）にいる最も近いものの
距離・高度・速さ・cos、MWS、HR(a) が当たったか、高度を threat.jsonl に書く（1試合1行）。突破役ごとの最後の行の時刻（落ちたか）も残す。"""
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
    hg_t = None; seq = {}; last = {}
    for r in rows:
        i = r['input']; t = float(i['t']); me = i['own']; dec = r['decision']; last[me] = t
        hg = ld(dec.get('hg'))
        if hg and hg.get('active') and hg_t is None: hg_t = hg['trigger_time']
        st = ld(dec.get('strikers')) or []
        if hg_t is None or me not in st: continue
        fr = ld(i['friends']); en = ld(i['enemies']) or []; f = next(x for x in fr if x['name'] == me); myp, myv = f['p'], f['v']
        best = None
        for p, v in en:
            if is_escort_track(p, v): continue
            rel = [a - b for a, b in zip(p, myp)]; dist = math.sqrt(sum(x*x for x in rel))
            cos = sum(a*b for a, b in zip(rel[:2], myv[:2])) / max(math.hypot(*rel[:2]) * math.hypot(*myv[:2]), 1e-9)
            if best is None or dist < best[0]: best = (dist, -p[2], spd(v), cos)
        hh = ld(dec.get('hr_hold')) or {}
        seq.setdefault(me, []).append([t, round(-myp[2]), [round(best[0]), round(best[1]), round(best[2]), round(best[3], 2)] if best else None, ld(i['own_mws']), bool(hh.get('applied'))])
    dead = {k: last[k] for k in seq if last[k] + 3.0 < t_end - 1e-6}
    return dict(opp=card['opponent'], color=card['color'], seed=card['seed'], score=sc, res='W' if sc > .5 else ('L' if sc < .5 else 'D'), hg_trigger=hg_t, t_end=t_end, dead=dead, seq=seq)


def main(out):
    w = open(out, 'w'); n = 0
    for tag, D in SRC.items():
        for opp in ('HS3', 'HK2'):
            for m in sorted(glob.glob(str(D/f'runs/*/job01/recovered/files/*/matches/*_G_S_{opp}_*_LCR_normal'))):
                r = match(Path(m)); r['src'] = tag; w.write(json.dumps(r) + '\n'); n += 1
    w.close(); print('matches', n)


if __name__ == '__main__':
    main(sys.argv[1])
