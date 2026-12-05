"""発射後9秒までの「機首と目標の視線のずれ」off_h（3〜9秒の最大）で3群に分ける：hot（<30°）、crank（45〜80°：目標がレーダーの視野内で機首から外れる）、cold（≥100°）。
支援機（NNのturnのまま）について、各群と hot の差を層（発射距離×目標の向き×相手）ごとに重みづけて比べる（analyze8 と同じ式）。
結果：撃った機体の撃墜（W60）、この弾の命中、ほかの味方の撃墜、陣営のほかの命中、得点の目安。あわせて、各群の弾が SELF 前に MEMORY を経た割合。"""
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
    if not all(x['alive'] and 'off_h' in x for x in w):continue
    nnonly=all(x.get('nn_turn')==x.get('applied_turn') for x in s[:4] if 'nn_turn' in x)
    t9=w[-1]['t'];dm=deaths[r['match']]
    if dm['death'].get(r['shooter']) is not None and dm['death'][r['shooter']]<=t9:continue
    asp=r['aspect'];ab=None if asp is None else (0 if asp<60 else 1 if asp<120 else 2)
    off=max(x['off_h'] for x in w)
    modes=[x['mode'] for x in s]
    mem_before_self=False
    for m in modes:
        if m=='SELF':break
        if m=='MEMORY':mem_before_self=True;break
    W=60
    if dm['end']-t9<W:continue
    sh=int(dm['death'].get(r['shooter']) is not None and t9<dm['death'][r['shooter']]<=t9+W)
    oth=sum(1 for n,t in dm['death'].items() if n!=r['shooter'] and t is not None and t9<t<=t9+W)
    own=int(bool(r['gone'] and r['hit'])) if r['gone'] else None
    hoth=sum(1 for (ht,lt) in hits_by_match[r['match']] if t9<ht<=t9+W and abs(lt-r['launch_t'])>0.5)
    g='hot' if off<30 else 'crank' if 45<=off<80 else 'cold' if off>=100 else None
    rows.append(dict(striker=r['striker'],nnonly=nnonly,key=(min(int(r['d0']//10000),5),ab,r['opp']),g=g,sh=sh,oth=oth,own=own,hoth=hoth,mem=mem_before_self))
def comp(pop,f,label,A,B):
    tab=collections.defaultdict(lambda:{A:[],B:[]})
    for x in pop:
        v=f(x)
        if v is None or x['g'] not in (A,B):continue
        tab[x['key']][x['g']].append(v)
    num=den=var=0;na=nb=0;sa=sb=0
    for k,v in tab.items():
        a=v[A];b=v[B]
        if len(a)<4 or len(b)<4:continue
        ma=sum(a)/len(a);mb=sum(b)/len(b)
        va=sum((x-ma)**2 for x in a)/(len(a)-1);vb=sum((x-mb)**2 for x in b)/(len(b)-1)
        w=len(a)*len(b)/(len(a)+len(b));num+=w*(ma-mb);den+=w;var+=w*w*(max(va,1e-4)/len(a)+max(vb,1e-4)/len(b))
        na+=len(a);nb+=len(b);sa+=sum(a);sb+=sum(b)
    if den==0:print('  ',label,'no strata');return
    se=math.sqrt(var)/den
    print(f'  {label}: {A} n {na} mean {sa/na:.3f} | {B} n {nb} mean {sb/nb:.3f} | {A}−{B} {num/den:+.4f} SE {se:.4f} t {num/den/se:.2f}')
pop=[x for x in rows if x['striker'] is False and x['nnonly']]
cnt=collections.Counter(x['g'] for x in pop);print('support NN-only groups',dict(cnt))
for g in ('hot','crank','cold'):
    xs=[x for x in pop if x['g']==g];print(f'  {g}: MEMORY before SELF {sum(x["mem"] for x in xs)/max(1,len(xs)):.3f}, own hit (gone) {sum(x["own"] for x in xs if x["own"] is not None)/max(1,sum(1 for x in xs if x["own"] is not None)):.3f}')
for A,B in (('crank','hot'),('cold','hot'),('cold','crank')):
    print(f'{A} vs {B}')
    comp(pop,lambda x:x['sh'],'W60 shooter killed',A,B)
    comp(pop,lambda x:x['own'],'this missile hit',A,B)
    comp(pop,lambda x:x['oth'],'W60 other friendlies killed',A,B)
    comp(pop,lambda x:x['hoth'],'W60 other team hits',A,B)
    comp(pop,lambda x:None if x['own'] is None else 0.063*(x['own']+x['hoth'])-0.122*(x['sh']+x['oth']),'W60 score proxy',A,B)
