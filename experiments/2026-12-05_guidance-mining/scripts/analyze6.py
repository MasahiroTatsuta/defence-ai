"""撃った機体の生存：発射後の最初の3回の deploy（約9秒）の機首のずれで分け、その後60秒・120秒以内の撃墜を比べる（層：発射距離×目標の向き×相手）。"""
import json,sys,collections,math
recs=json.load(open(sys.argv[1]))
def strat(rows,key,tr,ct,out,label):
    tab=collections.defaultdict(lambda:{'t':[0,0],'c':[0,0]})
    for x in rows:
        g='t' if tr(x) else 'c' if ct(x) else None
        if g is None:continue
        tab[key(x)][g][0]+=1;tab[key(x)][g][1]+=out(x)
    num=den=var=0;nt=nc=ht=hc=0
    for k,v in tab.items():
        n1,h1=v['t'];n2,h2=v['c']
        if n1<5 or n2<5:continue
        p1=h1/n1;p2=h2/n2;w=n1*n2/(n1+n2)
        num+=w*(p1-p2);den+=w;var+=w*w*(max(p1*(1-p1),1e-4)/n1+max(p2*(1-p2),1e-4)/n2)
        nt+=n1;nc+=n2;ht+=h1;hc+=h2
    se=math.sqrt(var)/den
    print(f'{label}: treated n {nt} rate {ht/nt:.3f} | control n {nc} rate {hc/nc:.3f} | diff {num/den:+.4f} SE {se:.4f} t {num/den/se:.2f}')
rows=[]
for r in recs:
    s=r['seq']
    if r['d0'] is None or len(s)<4:continue
    w=s[1:4]
    if not all(x['alive'] and 'dev0' in x for x in w):continue
    nnonly=all(x.get('nn_turn')==x.get('applied_turn') for x in s[:4] if 'nn_turn' in x)
    t_end=w[-1]['t'];dt=r['shooter_death_t']
    if dt is not None and dt<=t_end:continue
    if r['end_t']-t_end<120:continue
    asp=r['aspect'];ab=None if asp is None else (0 if asp<60 else 1 if asp<120 else 2)
    rows.append(dict(striker=r['striker'],nnonly=nnonly,d=min(int(r['d0']//10000),5),ab=ab,opp=r['opp'],dev=max(x['dev0'] for x in w),
        die60=int(dt is not None and dt<=t_end+60),die120=int(dt is not None and dt<=t_end+120)))
key=lambda x:(x['d'],x['ab'],x['opp'])
for lab,pop in (('support NN-only',[x for x in rows if x['striker'] is False and x['nnonly']]),('striker',[x for x in rows if x['striker']]),('all',rows)):
    for o in ('die60','die120'):
        strat(pop,key,lambda x:x['dev']<60,lambda x:x['dev']>=90,lambda x,o=o:x[o],f'{lab} | {o} | dev<60 vs >=90 (first 9 s)')
