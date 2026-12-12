import json, collections, statistics as st
rows = [json.loads(l) for l in open('deaths.jsonl')]
P = collections.defaultdict(dict)
for r in rows: P[(r['src'], r['seed'], r['opp'], r['color'])][r['arm']] = r
def med(xs):
    xs = [x for x in xs if x is not None]
    return (round(st.median(xs)), len(xs)) if xs else (None, 0)
groups = collections.defaultdict(list)
for k, v in P.items():
    if 'LC' in v and 'LCR' in v and v['LCR']['hg_trigger'] is not None:
        a, b = v['LC'], v['LCR']
        g = {('W', 'L'): 'hurt', ('L', 'W'): 'help', ('W', 'W'): 'bothW', ('L', 'L'): 'bothL'}.get((a['res'], b['res']), 'draw')
        groups[g].append((a, b))
for g in ('hurt', 'help', 'bothW', 'bothL'):
    xs = groups[g]; print(f'== {g} n={len(xs)}')
    for arm, idx in (('LC', 0), ('LCR', 1)):
        c = collections.Counter(); td = collections.defaultdict(list); ad = collections.defaultdict(list); nd = collections.defaultdict(list); mws = collections.Counter()
        for pair in xs:
            for f in pair[idx]['fighters']:
                if f['dead']:
                    c[f['role']] += 1; td[f['role']].append(f['t_dead']); ad[f['role']].append(f['alt_dead'])
                    if f['near_dead']: nd[f['role']].append(f['near_dead'])
                    mws[(f['role'], f['mws_last'])] += 1
        print(f'  {arm}: deaths {dict(c)}  t {{{", ".join(f"{k}:{med(v)[0]}" for k,v in td.items())}}}  alt {{{", ".join(f"{k}:{med(v)[0]}" for k,v in ad.items())}}}')
        s = [f for pair in xs for f in pair[idx]['fighters'] if f['role'] == 'striker']
        if s:
            print(f'      striker: alt@trigger {med([f["alt_at_trigger"] for f in s])} reach6k {med([f["reach"]["6000"] for f in s])} reach10k {med([f["reach"]["10000"] for f in s])} reach11.5k {med([f["reach"]["11500"] for f in s])} | dead {sum(f["dead"] for f in s)}/{len(s)}, MWS-at-death {mws[("striker",True)]}')
            nds = [f['near_dead'] for f in s if f['dead'] and f['near_dead']]
            if nds: print(f'      striker nearest enemy at death: dist {med([x[0] for x in nds])} alt {med([x[1] for x in nds])} speed {med([x[2] for x in nds])}')
            hdead = [f for f in s if f['dead'] and f['reach']['10000'] is None]
            print(f'      striker died before reaching 10km: {len(hdead)}; died after reaching 10km: {sum(1 for f in s if f["dead"] and f["reach"]["10000"] is not None)}')
