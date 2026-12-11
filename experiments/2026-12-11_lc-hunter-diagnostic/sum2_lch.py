import json,statistics as st
R=[json.loads(l) for l in open('race_lch.jsonl')]
q=lambda xs:[round(v) for v in st.quantiles(xs,n=4)] if len(xs)>=4 else sorted(round(x) for x in xs)
mean=lambda xs:round(st.mean(xs),2) if xs else None
for o in ('HS3','HK2','BMR','B26','A25'):
    for res in ('W','L'):
        v=[r for r in R if r['opp']==o and r['res']==res]
        if not v:continue
        L=lambda pred:[l for r in v for l in r['launches'] if pred(l)]
        hi_s=L(lambda l:l['kind']=='high' and not l['striker']);hi_k=L(lambda l:l['kind']=='high' and l['striker'])
        lo_s=L(lambda l:l['kind']=='low' and not l['striker']);lo_k=L(lambda l:l['kind']=='low' and l['striker'])
        firsthi=[min([l['t'] for l in r['launches'] if l['kind']=='high'],default=None) for r in v];fh=[x for x in firsthi if x]
        own_alive=[r['alive'][r['own']]-(0 if res=='L' else 1) for r in v]
        opp_alive=[r['alive'][[k for k in r['alive'] if k!=r['own']][0]]-(0 if res=='W' else 1) for r in v]
        dead_strk=[sum(1 for t,names in r['striker_changes'] for nm in names[:1] if nm in r['dead']) for r in v]
        print(f"{o} {res} n={len(v)} perMatch: hiSup {len(hi_s)/len(v):.2f} (rng {q([l['range'] for l in hi_s])}, supAlt {q([l['alt'] for l in hi_s])}) hiStrk {len(hi_k)/len(v):.2f} loSup {len(lo_s)/len(v):.2f} loStrk {len(lo_k)/len(v):.2f} esc {len(L(lambda l:l['kind']=='escort'))/len(v):.2f} | firstHi {len(fh)}/{len(v)} {q(fh)} | ownAlive {mean(own_alive)} oppAlive {mean(opp_alive)} strikerChanges {mean([len(r['striker_changes'])-1 for r in v])}")
