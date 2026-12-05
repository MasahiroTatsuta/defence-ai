import json,sys,collections,math
recs=json.load(open(sys.argv[1]))
def mid(seq):
    out=[]
    for s in seq:
        if s['mode']=='SELF':break
        out.append(s)
    return out
# MEMORY に入った最初の観測で、撃った機体の状態
cause=collections.Counter();offs=collections.Counter();rngs=collections.Counter()
for r in recs:
    m=mid(r['seq'])
    for i,s in enumerate(m):
        if s['mode']=='MEMORY':
            if not s['shooter_alive']:k='shooter_dead'
            elif s['shooter_off'] is None:k='?'
            elif s['shooter_off']>=90:k='shooter_off>=90'
            elif s['shooter_rng']>=80000:k='shooter_in_FOR_range>=80k'
            else:k='shooter_in_FOR_and_<80k'
            cause[k]+=1
            if s['shooter_off'] is not None and s['shooter_alive']:offs[int(s['shooter_off']//15*15)]+=1
            break
print('first MEMORY obs cause',dict(cause))
print('shooter off-boresight at first MEMORY (15deg bins)',sorted(offs.items()))
# GUIDED観測での撃った機体の off の分布（比較）
g=collections.Counter()
for r in recs:
    for s in mid(r['seq']):
        if s['mode']=='GUIDED' and s['shooter_alive'] and s['shooter_off'] is not None:g[int(s['shooter_off']//15*15)]+=1
print('shooter off-boresight during GUIDED (15deg bins)',sorted(g.items()))
# 撃った機体の off と MEMORY の割合（撃った機体が生きている中間観測）
tab=collections.defaultdict(lambda:[0,0])
for r in recs:
    for s in mid(r['seq']):
        if s['shooter_alive'] and s['shooter_off'] is not None:
            k=int(s['shooter_off']//15*15);tab[k][0]+=1;tab[k][1]+=(s['mode']=='MEMORY')
print('P(MEMORY | shooter off bin):',[(k,n,round(m/n,3)) for k,(n,m) in sorted(tab.items())])
# 中間の長さ（発射からSELFまで）
