import json,lzma,statistics as st
from collections import Counter,defaultdict
A=json.load(lzma.open('series.json.xz','rt'))
med=lambda xs:(round(st.median(xs),1) if xs else None)
G=[a for a in A if a['block']=='G']
print('G sides',len(G),'H sides',len(A)-len(G))
def bucket(T):return '<600' if T<600 else ('600-900' if T<900 else '>=900')
tab=defaultdict(Counter)
for a in A:tab[(a['block'],bucket(a['T']))][a['result']]+=1
for k in sorted(tab):print(k,dict(tab[k]))
# 負けの最後のフレーム
def lastinfo(a):
    s=a['last'][-1];return s
print('--- loss final frame (G)')
for b in ('<600','600-900','>=900'):
    L=[lastinfo(a) for a in A if a['result']=='loss' and bucket(a['T'])==b]
    if not L:continue
    print(b,len(L),'friends',Counter(s['n_friends'] for s in L),'support alive',Counter(s['n_support'] for s in L),
      'min sup dist km',med([s['sup_dist'][0]/1e3 for s in L if s['sup_dist']]),'sup ammo sum',med([sum(s['sup_ammo']) for s in L]),
      'all ammo',med([s['all_ammo'] for s in L]),'inc',Counter(s['n_inc'] for s in L),'uncovered',Counter(s['n_inc_uncovered'] for s in L),'near<60km',Counter(s['n_near'] for s in L))
# 時間帯ごとの支援機の距離（全試合）
print('--- by time: support min dist to escort (km), sup ammo, rows with uncovered incoming')
rows=defaultdict(list)
for a in A:
    for s in a['series']:
        rows[min(int(s['t']//300),4)].append(s)
for k in sorted(rows):
    R=rows[k];print(k*300,len(R),'min sup dist',med([s['sup_dist'][0]/1e3 for s in R if s['sup_dist']]),'median sup dist',med([st.median(s['sup_dist'])/1e3 for s in R if s['sup_dist']]),
      'sup ammo',med([sum(s['sup_ammo']) for s in R]),'inc rows',round(sum(s['n_inc']>0 for s in R)/len(R),3),'uncov rows',round(sum(s['n_inc_uncovered']>0 for s in R)/len(R),3),
      'uncov|inc',round(sum(s['n_inc_uncovered']>0 for s in R)/max(1,sum(s['n_inc']>0 for s in R)),3),'sup x med km',med([x/1e3 for s in R for x in s['sup_x']]))
