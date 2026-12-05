import json,sys,collections,math
recs=json.load(open(sys.argv[1]))
def mid(seq):
    out=[]
    for s in seq:
        if s['mode']=='SELF':break
        out.append(s)
    return out
def strat_diff(rows,key,treat,ctrl,label):
    tab=collections.defaultdict(lambda:{'t':[0,0],'c':[0,0]})
    for x in rows:
        g='t' if treat(x) else 'c' if ctrl(x) else None
        if g is None:continue
        tab[key(x)][g][0]+=1;tab[key(x)][g][1]+=x['hit']
    num=den=var=0;nt=nc=ht=hc=0
    for k,v in tab.items():
        n1,h1=v['t'];n2,h2=v['c']
        if n1<5 or n2<5:continue
        p1=h1/n1;p2=h2/n2;w=n1*n2/(n1+n2)
        num+=w*(p1-p2);den+=w;var+=w*w*(max(p1*(1-p1),1e-4)/n1+max(p2*(1-p2),1e-4)/n2)
        nt+=n1;nc+=n2;ht+=h1;hc+=h2
    if den==0:print(label,'no strata');return
    print(f'{label}: treated n {nt} hit {ht/nt:.3f} | control n {nc} hit {hc/nc:.3f} | stratified diff {num/den:+.4f} SE {math.sqrt(var)/den:.4f} t {num/den/(math.sqrt(var)/den):.2f}')
rows=[]
for r in recs:
    if not r['gone'] or r['d0'] is None:continue
    m=mid(r['seq'])
    if len(m)<2 or not all(s['alive'] and 'dev0' in s for s in m):continue
    nnonly=all(s.get('nn_turn')==s.get('applied_turn') for s in m)
    anymws=any(s.get('mws') for s in m)
    asp=r['aspect'];ab=None if asp is None else (0 if asp<60 else 1 if asp<120 else 2)
    rows.append(dict(hit=r['hit'],striker=r['striker'],nnonly=nnonly,anymws=anymws,d=min(int(r['d0']//10000),5),ab=ab,opp=r['opp'],
        dev_max=max(s['dev0'] for s in m[1:]),off_max=max(s['off_h'] for s in m[1:]),mem=any(s['mode']=='MEMORY' for s in m),n=len(m)))
print('rows',len(rows),'supports',sum(not x['striker'] for x in rows),'support nn-only',sum((not x['striker']) and x['nnonly'] for x in rows))
key=lambda x:(x['d'],x['ab'],x['opp'])
sup=[x for x in rows if x['striker'] is False and x['nnonly']]
strike=[x for x in rows if x['striker'] is True]
for lab,pop in (('support, NN turns only',sup),('support, NN turns only, no MWS',[x for x in sup if not x['anymws']]),('striker',strike),('all',rows)):
    strat_diff(pop,key,lambda x:x['dev_max']<60,lambda x:x['dev_max']>=90,lab+' | shooter heading dev from launch LOS <60 vs >=90')
    strat_diff(pop,key,lambda x:x['off_max']<75,lambda x:x['off_max']>=90,lab+' | actual off <75 vs >=90')
# 用量反応：dev_max の帯ごとの命中（支援機・NNのみ）
print('support NN-only: hit by dev_max band (pooled, not stratified)')
for lo,hi in ((0,30),(30,60),(60,90),(90,120),(120,180)):
    a=[x for x in sup if lo<=x['dev_max']<hi]
    if a:print(f'  {lo}-{hi}: n {len(a)} hit {sum(x["hit"] for x in a)/len(a):.3f} mem {sum(x["mem"] for x in a)/len(a):.2f}')
