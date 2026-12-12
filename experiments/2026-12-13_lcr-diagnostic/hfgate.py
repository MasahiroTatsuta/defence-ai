"""LC・LCR の速攻型の試合で、最初の突破役 s0 の行ごとに、高く速い航跡（hg_reference の定義：護衛でない・10,500m以上・400m/s以上）の
距離と前後（自機の水平の速度の向きとの cos）を hfgate.jsonl に書く（引き金は LCR の同じ組の時刻）。新しい対戦0。"""
import glob, json, lzma, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'2026-12-12_lcr-confirmation/helpers'))
from s1_reference import is_escort_track
SRC = {'X': ROOT/'2026-12-11_lcr-exploration', 'C': ROOT/'2026-12-12_lcr-confirmation'}
def ld(x):
    if not isinstance(x, str): return x
    try: return eval(x)
    except Exception: return x


def match(m):
    card = json.load(open(m/'card.json')); vr = json.load(open(m/'0/validation_results.json')); d = vr['details']['0']; own = vr['own']
    sc = d['scores'][own]; t_end = float((d.get('diagnostics') or {}).get('spent_time') or 0)
    rows = [json.loads(l) for l in lzma.open(m/'s1_legal.jsonl.xz', 'rt')]
    s0 = None; seq = []; hg_t = None; last = None
    for r in rows:
        i = r['input']; t = float(i['t']); me = i['own']; dec = r['decision']
        hg = ld(dec.get('hg'))
        if isinstance(hg, dict) and hg.get('active') and hg_t is None: hg_t = hg['trigger_time']
        st = ld(dec.get('strikers')) or []
        if s0 is None and st and not isinstance(st, str): s0 = st[0]
        if me != s0: continue
        last = t
        fr = ld(i['friends']); f = next(x for x in fr if x['name'] == me); en = ld(i['enemies']) or []
        hf = []
        for p, v in en:
            if is_escort_track(p, v): continue
            if -p[2] >= 10500 and math.sqrt(sum(x*x for x in v)) >= 400:
                rel = [a - b for a, b in zip(p, f['p'])]; h = math.hypot(rel[0], rel[1]); vh = math.hypot(f['v'][0], f['v'][1])
                cos = (rel[0]*f['v'][0] + rel[1]*f['v'][1]) / max(h*vh, 1e-9)
                hf.append([round(math.sqrt(sum(x*x for x in rel))), round(cos, 2)])
        hh = ld(dec.get('hr_hold')) or {}
        seq.append([t, round(-f['p'][2]), hf, bool(ld(i['own_mws'])), bool(isinstance(hh, dict) and hh.get('applied'))])
    dead = last is not None and last + 3.0 < t_end - 1e-6
    return dict(opp=card['opponent'], color=card['color'], seed=card['seed'], arm=card['variant'], score=sc, res='W' if sc > .5 else ('L' if sc < .5 else 'D'),
                hg_trigger=hg_t, t_end=t_end, s0=s0, s0_dead=last if dead else None, seq=seq)


def main(o):
    w = open(o, 'w')
    for tag, D in SRC.items():
        for opp in ('HS3', 'HK2'):
            for m in sorted(glob.glob(str(D/f'runs/*/job01/recovered/files/*/matches/*_G_S_{opp}_*_normal'))):
                r = match(Path(m)); r['src'] = tag; w.write(json.dumps(r) + '\n')
    w.close()


if __name__ == '__main__':
    main(sys.argv[1])
