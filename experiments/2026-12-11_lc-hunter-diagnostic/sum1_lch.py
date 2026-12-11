import json,statistics as st,collections,sys
R=[json.loads(l) for l in open('race_lch.jsonl')]
print('mapping_bad',sum(r['mapping_bad'] for r in R))
q=lambda xs:[round(v) for v in st.quantiles(xs,n=4)] if len(xs)>=4 else sorted(round(x) for x in xs)
for o in ('HS3','HK2','BMR','B26','A25'):
    for res in ('W','L'):
        v=[r for r in R if r['opp']==o and r['res']==res]
        if not v:continue
        def fq(k):
            xs=[r[k] for r in v if r[k] is not None];return f"{len(xs)}/{len(v)} {q(xs)}"
        esc_shot=[min([l['t'] for l in r['launches'] if l['kind']=='escort'],default=None) for r in v]
        es=[x for x in esc_shot if x is not None]
        print(f"{o} {res} n={len(v)} end {q([r['t_end'] for r in v])} | s60 {fq('s60')} s40 {fq('s40')} s30 {fq('s30')} | firstEscShot {len(es)}/{len(v)} {q(es)} | e60 {fq('e60')} e40 {fq('e40')} hf_seen {fq('hf_seen')} | strkAlt {q([r['striker_alt_med'] for r in v if r['striker_alt_med']])}")
