import json,sys,collections,statistics as st
rows=[json.loads(l) for l in open(sys.argv[1])]
by=collections.defaultdict(list)
for r in rows:by[r['opp']].append(r)
def med(x):return None if not x else round(st.median(x))
keys=['T0','R250','R200','R150','R120','R100','R80','X50','X0','X-30','X-60','C250','C200','C150','C120','C100','C80']
print('opp n  win loss  esc-loss(ELIM & our alive>0)  t_end loss median')
for o in sorted(by):
    v=by[o];W=[r for r in v if r['score']>0.5];L=[r for r in v if r['score']<0.5]
    own=lambda r:r['m'].split('_')[6]
    el=[r for r in L if r['end']=='ELIMINATION']
    print(o,len(v),len(W),len(L),collections.Counter(r['end'] for r in L).most_common(3),med([r['t_end'] for r in L]))
print()
print('key: per opp  fired% / median t / losses fired >=120s before end % / wins fired %')
for k in keys:
    s=[]
    for o in sorted(by):
        v=by[o];L=[r for r in v if r['score']<0.5];W=[r for r in v if r['score']>0.5]
        f=[r for r in v if k in r['first']]
        lead=[r for r in L if k in r['first'] and r['t_end']-r['first'][k][0]>=120]
        wf=[r for r in W if k in r['first']]
        s.append(f"{o}:{100*len(f)/len(v):.0f}%/{med([r['first'][k][0] for r in f])}/L{100*len(lead)/max(1,len(L)):.0f}%/W{100*len(wf)/max(1,len(W)):.0f}%")
    print(k.ljust(5),'  '.join(s))
