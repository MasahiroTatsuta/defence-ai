import json,sys,collections,math
recs=json.load(open(sys.argv[1]))
def mid(seq):
    out=[]
    for s in seq:
        if s['mode']=='SELF':break
        out.append(s)
    return out
def dbin(r):
    d=r['seq'][0]['dist']
    if d is None:return None
    return min(int(d//10000),6)
rows=[]
for r in recs:
    if not r['gone']:continue
    m=mid(r['seq'])
    if len(m)<2:continue          # 発射直後にSELF（中間が無い）は除く
    al=[s for s in m if s['shooter_alive'] and s['shooter_off'] is not None]
    if len(al)<len(m):continue    # 中間で撃った機体が死んだ弾は別に
    mx=max(s['shooter_off'] for s in al[1:]) if len(al)>1 else al[0]['shooter_off']
    rows.append(dict(d=dbin(r),mx=mx,hit=r['hit'],n=len(m),mem=any(s['mode']=='MEMORY' for s in m),opp=r['opp']))
print('missiles with >=2 mid-course obs and shooter alive throughout:',len(rows))
def grp(x):
    return '<45' if x<45 else '<60' if x<60 else '<90' if x<90 else '>=90'
tab=collections.defaultdict(lambda:[0,0,0])
for x in rows:
    k=(x['d'],grp(x['mx']));tab[k][0]+=1;tab[k][1]+=x['hit'];tab[k][2]+=x['mem']
print('launch dist bin (10km) | max shooter off after first obs: n, hit rate, MEMORY rate')
for d in range(0,7):
    line=[]
    for g in ('<45','<60','<90','>=90'):
        n,h,m=tab[(d,g)]
        line.append(f'{g}: {n:4d} {h/max(n,1):.3f} mem {m/max(n,1):.2f}')
    print(d*10,'km |',' | '.join(line))
# 層で重みをそろえた差（<60 対 >=90）
num=0;den=0;var=0
for d in range(0,7):
    a=tab[(d,'<45')];b=tab[(d,'<60')];c=tab[(d,'>=90')]
    n1=a[0]+b[0];h1=a[1]+b[1];n2=c[0];h2=c[1]
    if n1<10 or n2<10:continue
    p1=h1/n1;p2=h2/n2;w=n1*n2/(n1+n2)
    num+=w*(p1-p2);den+=w;var+=w*w*(p1*(1-p1)/n1+p2*(1-p2)/n2)
print('stratified diff (max off <60 minus >=90):',round(num/den,4),'SE',round(math.sqrt(var)/den,4))
