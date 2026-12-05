"""発射後9秒の機首のずれ（cold＝90°以上 対 hot＝60°未満）で、窓 [t9, t9+60] と [t9, t9+120] の陣営の結果を比べる：
自軍の撃墜（撃った機体・ほかの機体）、自軍の推定命中（撃った弾・ほかの弾）。層：発射距離×目標の向き×相手。"""
import json,sys,collections,math
recs=json.load(open(sys.argv[1]));deaths=json.load(open(sys.argv[2]))
hits_by_match=collections.defaultdict(list)
for r in recs:
    if r['gone'] and r['hit']:hits_by_match[r['match']].append((r['seq'][-1]['t']+1.5,r['launch_t']))
rows=[]
for r in recs:
    s=r['seq']
    if r['d0'] is None or len(s)<4:continue
    w=s[1:4]
    if not all(x['alive'] and 'dev0' in x for x in w):continue
    nnonly=all(x.get('nn_turn')==x.get('applied_turn') for x in s[:4] if 'nn_turn' in x)
    t9=w[-1]['t'];dm=deaths[r['match']]
    if dm['death'].get(r['shooter']) is not None and dm['death'][r['shooter']]<=t9:continue
    asp=r['aspect'];ab=None if asp is None else (0 if asp<60 else 1 if asp<120 else 2)
    dev=max(x['dev0'] for x in w)
    o={}
    for W in (60,120):
        if dm['end']-t9<W:o[W]=None;continue
        sh=int(dm['death'].get(r['shooter']) is not None and t9<dm['death'][r['shooter']]<=t9+W)
        oth=sum(1 for n,t in dm['death'].items() if n!=r['shooter'] and t is not None and t9<t<=t9+W)
        own=int(bool(r['gone'] and r['hit']))
        hits_other=sum(1 for (ht,lt) in hits_by_match[r['match']] if t9<ht<=t9+W and abs(lt-r['launch_t'])>0.5)
        o[W]=dict(sh=sh,oth=oth,own=own,hoth=hits_other)
    rows.append(dict(striker=r['striker'],nnonly=nnonly,key=(min(int(r['d0']//10000),5),ab,r['opp']),dev=dev,o=o))
def strat(pop,f,label):
    tab=collections.defaultdict(lambda:{'t':[],'c':[]})
    for x in pop:
        v=f(x)
        if v is None:continue
        g='t' if x['dev']>=90 else 'c' if x['dev']<60 else None
        if g:tab[x['key']][g].append(v)
    num=den=var=0;nt=nc=0;mt=mc=0
    for k,v in tab.items():
        a=v['t'];b=v['c']
        if len(a)<4 or len(b)<4:continue
        ma=sum(a)/len(a);mb=sum(b)/len(b)
        va=sum((x-ma)**2 for x in a)/(len(a)-1);vb=sum((x-mb)**2 for x in b)/(len(b)-1)
        w=len(a)*len(b)/(len(a)+len(b));num+=w*(ma-mb);den+=w;var+=w*w*(max(va,1e-4)/len(a)+max(vb,1e-4)/len(b))
        nt+=len(a);nc+=len(b);mt+=sum(a);mc+=sum(b)
    se=math.sqrt(var)/den
    print(f'  {label}: cold n {nt} mean {mt/nt:.3f} | hot n {nc} mean {mc/nc:.3f} | cold−hot {num/den:+.4f} SE {se:.4f} t {num/den/se:.2f}')
for lab,pop in (('support NN-only',[x for x in rows if x['striker'] is False and x['nnonly']]),('support all',[x for x in rows if x['striker'] is False]),('striker',[x for x in rows if x['striker']])):
    print(lab)
    for W in (60,120):
        strat(pop,lambda x,W=W:None if x['o'][W] is None else x['o'][W]['sh'],f'W{W} shooter killed')
        strat(pop,lambda x,W=W:None if x['o'][W] is None else x['o'][W]['oth'],f'W{W} other friendlies killed')
        strat(pop,lambda x,W=W:None if x['o'][W] is None else x['o'][W]['own'],f'W{W} this missile hit')
        strat(pop,lambda x,W=W:None if x['o'][W] is None else x['o'][W]['hoth'],f'W{W} other team hits')
        strat(pop,lambda x,W=W:None if x['o'][W] is None else 0.063*(x['o'][W]['own']+x['o'][W]['hoth'])-0.122*(x['o'][W]['sh']+x['o'][W]['oth']),f'W{W} score proxy (.063 hits − .122 losses)')
