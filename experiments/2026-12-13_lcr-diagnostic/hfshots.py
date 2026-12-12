"""速攻型の試合（LC・LCR）で、高く速い航跡（相手の突破役）へのこちらの発射を、撃った機の役・高度・距離・時刻で数える。新しい対戦0。hfshots.jsonl。"""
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
    out = []; guard_rows = 0; guard_hf_seen = 0; guard_hf_target = 0; guard_alt = []
    for r in rows:
        i = r['input']; t = float(i['t']); me = i['own']; dec = r['decision']; en = ld(i['enemies']) or []
        fr = ld(i['friends']); f = next(x for x in fr if x['name'] == me)
        st = ld(dec.get('strikers')) or []; l1 = ld(dec.get('l1')) or {}; g2 = ld(dec.get('g2')) or {}
        guard = (l1.get('guard') if isinstance(l1, dict) else None) or (g2.get('guard') if isinstance(g2, dict) else None)
        role = 'striker' if (not isinstance(st, str) and me in st) else ('guard' if guard == me else 'support')
        hfi = [j for j, (p, v) in enumerate(en, 1) if not is_escort_track(p, v) and -p[2] >= 10500 and math.sqrt(sum(x*x for x in v)) >= 400]
        if role == 'guard':
            guard_rows += 1; guard_alt.append(-f['p'][2])
            if hfi: guard_hf_seen += 1
            if r['applied_action']['target'] in hfi: guard_hf_target += 1
        if r.get('launch_flag') and r['applied_action']['target'] in hfi:
            p, v = en[r['applied_action']['target'] - 1]
            out.append(dict(t=t, role=role, alt=round(-f['p'][2]), range=round(math.dist(f['p'], p))))
    return dict(opp=card['opponent'], seed=card['seed'], color=card['color'], arm=card['variant'], res='W' if sc > .5 else ('L' if sc < .5 else 'D'), score=sc,
                shots=out, guard_rows=guard_rows, guard_hf_seen=guard_hf_seen, guard_hf_target=guard_hf_target,
                guard_alt_med=sorted(guard_alt)[len(guard_alt)//2] if guard_alt else None)


def main(o):
    w = open(o, 'w')
    for tag, D in SRC.items():
        for opp in ('HS3', 'HK2'):
            for m in sorted(glob.glob(str(D/f'runs/*/job01/recovered/files/*/matches/*_G_S_{opp}_*_normal'))):
                r = match(Path(m)); r['src'] = tag; w.write(json.dumps(r) + '\n')
    w.close()


if __name__ == '__main__':
    main(sys.argv[1])
