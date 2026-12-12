"""速攻型の試合（LC・LCR）の、相手護衛の航跡への発射を、撃った機の役（突破役・守り役・ほかの支援機）・高度・距離・時刻で roles.jsonl に書く。新しい対戦0。"""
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
    sc = d['scores'][own]
    rows = [json.loads(l) for l in lzma.open(m/'s1_legal.jsonl.xz', 'rt')]
    hg_t = None; out = []
    for r in rows:
        i = r['input']; t = float(i['t']); me = i['own']; dec = r['decision']
        hg = ld(dec.get('hg'))
        if isinstance(hg, dict) and hg.get('active') and hg_t is None: hg_t = hg['trigger_time']
        if not r.get('launch_flag'): continue
        en = ld(i['enemies']) or []; k = r['applied_action']['target']
        if not (1 <= k <= len(en)): continue
        p, v = en[k-1]
        if not is_escort_track(p, v): continue
        fr = ld(i['friends']); f = next(x for x in fr if x['name'] == me)
        st = ld(dec.get('strikers')) or []; l1 = ld(dec.get('l1')) or {}; g2 = ld(dec.get('g2')) or {}; e1 = ld(dec.get('e1')) or {}
        guard = (l1.get('guard') if isinstance(l1, dict) else None) or (g2.get('guard') if isinstance(g2, dict) else None)
        role = 'striker' if me in st else ('guard' if guard == me else 'support')
        out.append(dict(t=t, by=me, role=role, alt=round(-f['p'][2]), range=round(math.dist(f['p'], p)), limit=e1.get('limit') if isinstance(e1, dict) else None,
                        e1_reason=e1.get('reason') if isinstance(e1, dict) else None))
    return dict(opp=card['opponent'], color=card['color'], seed=card['seed'], arm=card['variant'], score=sc, res='W' if sc > .5 else ('L' if sc < .5 else 'D'),
                hg_trigger=hg_t, launches=out)


def main(o):
    w = open(o, 'w'); n = 0
    for tag, D in SRC.items():
        for opp in ('HS3', 'HK2', 'BMR', 'B26'):
            for m in sorted(glob.glob(str(D/f'runs/*/job01/recovered/files/*/matches/*_G_S_{opp}_*_normal'))):
                r = match(Path(m)); r['src'] = tag; w.write(json.dumps(r) + '\n'); n += 1
    w.close(); print('matches', n)


if __name__ == '__main__':
    main(sys.argv[1])
