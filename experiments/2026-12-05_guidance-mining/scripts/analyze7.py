"""発射後9秒の機首のずれ（発射時の目標方位から）の帯ごとに、その弾の命中・撃った機体の60秒以内の撃墜を並べる（層で重みをそろえる：発射距離×目標の向き×相手、基準帯との差）。"""
import json,sys,collections,math
recs=json.load(open(sys.argv[1]))
BANDS=((0,30),(30,60),(60,90),(90,120),(120,150),(150,181))
def band(x):
    for i,(lo,hi) in enumerate(BANDS):
        if lo<=x<hi:return i
rows=[]
for r in recs:
    s=r['seq']
    if r['d0'] is None or len(s)<4:continue
    w=s[1:4]
    if not all(x['alive'] and 'dev0' in x for x in w):continue
    nnonly=all(x.get('nn_turn')==x.get('applied_turn') for x in s[:4] if 'nn_turn' in x)
    t_end=w[-1]['t'];dt=r['shooter_death_t']
    if dt is not None and dt<=t_end:continue
    if r['end_t']-t_end<60:continue
    asp=r['aspect'];ab=None if asp is None else (0 if asp<60 else 1 if asp<120 else 2)
    rows.append(dict(striker=r['striker'],nnonly=nnonly,key=(min(int(r['d0']//10000),5),ab,r['opp']),b=band(max(x['dev0'] for x in w)),
        hit=(1 if r['hit'] else 0) if r['gone'] else None,die60=int(dt is not None and dt<=t_end+60)))
def table(pop,label):
    print(label,'n',len(pop))
    for out in ('hit','die60'):
        # 各帯を基準帯(90-120)と層内で比べる
        line=[]
        for bi in range(len(BANDS)):
            tab=collections.defaultdict(lambda:{'t':[0,0],'c':[0,0]})
            for x in pop:
                if x[out] is None:continue
                g='t' if x['b']==bi else 'c' if x['b']==3 else None
                if g is None or bi==3:continue
                tab[x['key']][g][0]+=1;tab[x['key']][g][1]+=x[out]
            raw=[x[out] for x in pop if x['b']==bi and x[out] is not None]
            if bi==3:line.append(f'{BANDS[bi][0]}-{BANDS[bi][1]}: {sum(raw)/max(len(raw),1):.3f} (n {len(raw)}) [ref]');continue
            num=den=var=0
            for k,v in tab.items():
                n1,h1=v['t'];n2,h2=v['c']
                if n1<3 or n2<3:continue
                p1=h1/n1;p2=h2/n2;ww=n1*n2/(n1+n2);num+=ww*(p1-p2);den+=ww;var+=ww*ww*(max(p1*(1-p1),1e-4)/n1+max(p2*(1-p2),1e-4)/n2)
            d=f'{num/den:+.3f}±{math.sqrt(var)/den:.3f}' if den else 'na'
            line.append(f'{BANDS[bi][0]}-{BANDS[bi][1]}: {sum(raw)/max(len(raw),1):.3f} (n {len(raw)}) Δ{d}')
        print(' ',out,' | '.join(line))
table([x for x in rows if x['striker'] is False and x['nnonly']],'support NN-only')
table([x for x in rows if x['striker'] is False],'support all')
table([x for x in rows if x['striker']],'striker')
