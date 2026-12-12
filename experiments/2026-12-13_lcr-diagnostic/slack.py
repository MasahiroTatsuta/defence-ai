"""LCR の速攻型の試合で、相手護衛へ最初に撃った機（その行の突破役）について、引き金の後に初めて10,000m以上になった時刻 t10、
相手護衛の航跡が初めて60km以内に入った時刻 t60、最初の発射の時刻を求め、上昇と射程のどちらが発射を縛ったかを slack.jsonl に書く。新しい対戦0。"""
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
    hg_t = None; per = {}; first = None; became = {}
    for r in rows:
        i = r['input']; t = float(i['t']); me = i['own']; dec = r['decision']
        hg = ld(dec.get('hg'))
        if isinstance(hg, dict) and hg.get('active') and hg_t is None: hg_t = hg['trigger_time']
        st = ld(dec.get('strikers')) or []
        if me in st and me not in became: became[me] = t
        en = ld(i['enemies']) or []; fr = ld(i['friends']); f = next(x for x in fr if x['name'] == me)
        ed = [math.dist(f['p'], p) for p, v in en if is_escort_track(p, v)]
        hh = ld(dec.get('hr_hold')) or {}
        per.setdefault(me, []).append((t, -f['p'][2], min(ed) if ed else None, bool(isinstance(hh, dict) and hh.get('applied'))))
        if first is None and r.get('launch_flag'):
            k = r['applied_action']['target']
            if 1 <= k <= len(en) and is_escort_track(*en[k-1]): first = (t, me, -f['p'][2], math.dist(f['p'], en[k-1][0]))
    out = dict(opp=card['opponent'], color=card['color'], seed=card['seed'], res='W' if sc > .5 else ('L' if sc < .5 else 'D'), score=sc, hg_trigger=hg_t, first=first)
    if first and hg_t is not None:
        s = [x for x in per[first[1]] if x[0] >= hg_t]
        out['t10'] = next((x[0] for x in s if x[1] >= 10000), None)
        out['t60'] = next((x[0] for x in s if x[2] is not None and x[2] <= 60000), None)
        out['hold_start'] = next((x[0] for x in s if x[3]), None)
        out['became_striker'] = became.get(first[1])
        out['alt_at_trigger'] = next((x[1] for x in s), None)
    return out


def main(o):
    w = open(o, 'w')
    for tag, D in SRC.items():
        for opp in ('HS3', 'HK2'):
            for m in sorted(glob.glob(str(D/f'runs/*/job01/recovered/files/*/matches/*_G_S_{opp}_*_LCR_normal'))):
                r = match(Path(m)); r['src'] = tag; w.write(json.dumps(r) + '\n')
    w.close()


if __name__ == '__main__':
    main(sys.argv[1])
