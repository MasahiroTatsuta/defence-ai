"""速攻型（HS3・HK2）の組を、LC→LCR の勝敗の変わり方で分け、各群の中央値を比べる。"""
import json, collections, statistics as st
rows = [json.loads(l) for l in open('pairs.jsonl')]
P = collections.defaultdict(dict)
for r in rows: P[(r['src'], r['seed'], r['opp'], r['color'])][r['arm']] = r
pairs = [(k, v['LC'], v['LCR']) for k, v in P.items() if 'LC' in v and 'LCR' in v and k[2] in ('HS3', 'HK2') and v['LCR']['hr_gated']]
def med(xs):
    xs = [x for x in xs if x is not None]
    return (round(st.median(xs), 1) if xs else None, len(xs))
groups = collections.defaultdict(list)
for k, a, b in pairs:
    g = {('W', 'L'): 'hurt W->L', ('L', 'W'): 'help L->W', ('W', 'W'): 'both W', ('L', 'L'): 'both L'}.get((a['res'], b['res']), 'draw-ish')
    groups[g].append((a, b))
F = ['t_end', 'first_escort_launch', 'first_escort_launch_range', 'first_escort_launch_alt', 'escort_launches', 'escort_launches_by_striker', 'striker_dead', 'striker_alt_last',
     'own_escort_gone', 'alive_own', 'alive_opp', 'hits_own', 'hits_opp', 'shots_own', 'shots_opp', 'sees_escort', 'striker_min_escort_dist']
for g in ('hurt W->L', 'help L->W', 'both W', 'both L'):
    xs = groups[g]; print(f'== {g} n={len(xs)}  hg_trigger med {med([b["hg_trigger"] for a,b in xs])}')
    for f in F:
        print(f'   {f:30s} LC {med([a[f] for a,b in xs])}  LCR {med([b[f] for a,b in xs])}')
    print('   striker died LC', sum(a['striker_dead'] is not None for a,b in xs), 'LCR', sum(b['striker_dead'] is not None for a,b in xs),
          '| end LC', collections.Counter(a['end'] for a,b in xs), 'LCR', collections.Counter(b['end'] for a,b in xs))
