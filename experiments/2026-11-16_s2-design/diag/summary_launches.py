import json,collections,statistics as st
D=json.load(open('detail.json'));L=D['launches'];K=D['kin'];T=D['tgt']
def qs(x,ps=(.1,.25,.5,.75,.9)):
    x=sorted(x);return [x[int(p*(len(x)-1))] for p in ps] if x else None
print('== level-flight speed by altitude band (km): n, q50,q90,q99')
for k in sorted(K,key=int):
    v=K[k];print(' ',k,len(v),qs(v,(.5,.9,.99)))
E=[l for l in L if l['esc']]
print('== launches total',len(L),'at escort track',len(E))
print(' escort launches by shooter altitude band: n, dist q10/25/50/75/90 (km), speed med')
for lo,hi in ((0,3000),(3000,5000),(5000,7000),(7000,9000),(9000,11000),(11000,16000)):
    e=[l for l in E if lo<=l['alt']<hi]
    if e:print('  alt',lo,hi,'n',len(e),[round(x/1000) for x in qs([l['d'] for l in e])],'spd',qs([l['spd'] for l in e],(.5,)),'thr',collections.Counter(l['thr'] for l in e).most_common(3))
# kill proxy: launch at escort, match won and ended within window
print('== escort launches: outcome by distance band (win & end within 20..d/600+25 s)')
for lo,hi in ((0,20),(20,30),(30,40),(40,60),(60,80),(80,100),(100,200)):
    e=[l for l in E if lo*1000<=l['d']<hi*1000]
    if not e:continue
    hit=[l for l in e if l['S']>.5 and l['to_end']<=l['d']/600+25]
    print('  d',lo,hi,'n',len(e),'win&soon',len(hit),round(len(hit)/len(e),2),'to_end med',qs([l['to_end'] for l in hit],(.5,)) if hit else None,'alt med',qs([l['alt'] for l in e],(.5,)))
# first escort launch per match
first={}
for l in E:
    if l['card'] not in first or l['t']<first[l['card']]['t']:first[l['card']]=l
for var in ('R0','S1a'):
    f=[l for l in first.values() if l['variant']==var]
    print('== first escort launch',var,'n',len(f),'t',qs([l['t'] for l in f]),'d km',[round(x/1000) for x in qs([l['d'] for l in f])],'alt',qs([l['alt'] for l in f]),'won share',round(sum(l['S']>.5 for l in f)/len(f),2),'to_end(wins)',qs([l['to_end'] for l in f if l['S']>.5]))
# striker targeting within distance bands (S1a strikers, no MWS)
print('== S1a striker frames with escort tracked: by distance band: n, share target=escort, share any target, share launch, alt med')
for lo,hi in ((0,20),(20,30),(30,40),(40,50),(50,60),(60,80),(80,120)):
    x=[r for r in T if r[0]=='S1a' and r[1]==1 and lo<=r[2]<hi and r[9]==0]
    if x:print('  d',lo,hi,'n',len(x),'tgt=esc',round(sum(r[4] for r in x)/len(x),2),'anytgt',round(sum(r[5] for r in x)/len(x),2),'launch',round(sum(r[7] for r in x)/len(x),3),'alt med',qs([r[3] for r in x],(.5,)),'thr',collections.Counter(r[6] for r in x).most_common(3),'ntracks med',qs([r[8] for r in x],(.5,)))
