"""LC・LCR の G の全試合で、こちらの発射（s1_legal の launch_flag）を、狙った航跡の種類（相手護衛・高い〈8,000m以上〉・低い）・距離・撃った機の高度・
接近の速さ（相手の速度の自機向き成分＋自機の速度の相手向き成分）・射撃閾値（適用後）で shots.jsonl に書く（1試合1行）。公式の発射数・命中数も添える。新しい対戦0。"""
import glob, json, lzma, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'2026-12-12_lcr-confirmation/helpers'))
from s1_reference import is_escort_track
SRC = {'X': ROOT/'2026-12-11_lcr-exploration', 'C': ROOT/'2026-12-12_lcr-confirmation'}
TH = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
def ld(x):
    if not isinstance(x, str): return x
    try: return eval(x)
    except Exception: return x


def match(m):
    card = json.load(open(m/'card.json')); vr = json.load(open(m/'0/validation_results.json')); d = vr['details']['0']; own = vr['own']
    opp_side = 'Blue' if own == 'Red' else 'Red'; dg = d.get('diagnostics') or {}; sc = d['scores'][own]
    rows = [json.loads(l) for l in lzma.open(m/'s1_legal.jsonl.xz', 'rt')]
    shots = []
    for r in rows:
        if not r.get('launch_flag'): continue
        i = r['input']; t = float(i['t']); me = i['own']; en = ld(i['enemies']) or []; fr = ld(i['friends'])
        f = next(x for x in fr if x['name'] == me); k = r['applied_action']['target']
        if not (1 <= k <= len(en)): shots.append(dict(t=t, kind='none')); continue
        p, v = en[k-1]; rel = [a - b for a, b in zip(p, f['p'])]; rng = math.sqrt(sum(x*x for x in rel)); u = [x / max(rng, 1e-9) for x in rel]
        closing = sum(a*b for a, b in zip(f['v'], u)) - sum(a*b for a, b in zip(v, u))
        kind = 'escort' if is_escort_track(p, v) else ('high' if -p[2] >= 8000 else 'low')
        st = ld(r['decision'].get('strikers')) or []
        shots.append(dict(t=t, kind=kind, range=round(rng), own_alt=round(-f['p'][2]), tgt_alt=round(-p[2]), closing=round(closing),
                          thr=TH[r['applied_action']['shotThreshold']], striker=me in st, mws=bool(ld(i['own_mws']))))
    return dict(opp=card['opponent'], color=card['color'], seed=card['seed'], arm=card['variant'], score=sc, res='W' if sc > .5 else ('L' if sc < .5 else 'D'),
                hits=(dg.get('hit_counts') or {}).get(own), launched=(dg.get('launched_missiles') or {}).get(own), opp_hits=(dg.get('hit_counts') or {}).get(opp_side),
                alive_own=d['numAlives'][own], alive_opp=d['numAlives'][opp_side], t_end=float(dg.get('spent_time') or 0), shots=shots)


def main(o):
    w = open(o, 'w'); n = 0
    for tag, D in SRC.items():
        for m in sorted(glob.glob(str(D/'runs/*/job01/recovered/files/*/matches/*_G_*_normal'))):
            r = match(Path(m)); r['src'] = tag; w.write(json.dumps(r) + '\n'); n += 1
    w.close(); print('matches', n)


if __name__ == '__main__':
    main(sys.argv[1])
