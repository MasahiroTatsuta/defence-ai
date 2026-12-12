"""pairs.jsonl の LC と LCR の組の集計（同じ src・seed・相手・色）。"""
import json, collections, statistics as st
rows = [json.loads(l) for l in open('pairs.jsonl')]
key = lambda r: (r['src'], r['seed'], r['opp'], r['color'])
P = collections.defaultdict(dict)
for r in rows: P[key(r)][r['arm']] = r
pairs = [(k, v['LC'], v['LCR']) for k, v in P.items() if 'LC' in v and 'LCR' in v]
print('pairs', len(pairs))
for opp in ('HS3', 'HK2', 'BMR', 'B26', 'A25'):
    ps = [(a, b) for k, a, b in pairs if k[2] == opp]
    tab = collections.Counter((a['res'], b['res']) for a, b in ps)
    trig = [(a, b) for a, b in ps if b['hg_trigger'] is not None]
    gated = [(a, b) for a, b in ps if b['hr_gated']]
    held = [(a, b) for a, b in ps if b['hold_rows'] > 0]
    same = sum(abs(a['score'] - b['score']) < 1e-9 for a, b in ps)
    d = lambda xs: (round(sum(b['score'] - a['score'] for a, b in xs) / len(xs), 4) if xs else None, len(xs))
    nott = [(a, b) for a, b in ps if b['hg_trigger'] is None]
    print(f"{opp}: n {len(ps)} LC W/L/D->LCR {dict(sorted(tab.items()))} identical score {same}")
    print(f"   mean diff all {d(ps)} | HG trig {d(trig)} | HR gated {d(gated)} | HR hold>0 {d(held)} | no trig {d(nott)}")
