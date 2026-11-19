"""全試合（G・H、S1a/P1）で、突破役の交代（死亡・弾切れ）と勝敗の関係を数える。判定後の診断。"""
import sys,math,json;sys.path.insert(0,'diag')
from flip import IDX,rows
from collections import defaultdict
def analyse(p,color):
    rs=rows(p);first=None;sw=[];prev=None;last={};ammo={}
    for r in rs:
        t=r['input']['t'];st=r['decision'].get('strikers')
        for f in r['input']['friends']:last[f['name']]=t;ammo[f['name']]=f['ammo']
        if st is None:continue
        st=tuple(st)
        if prev is None:first=st[0] if st else None
        if prev is not None and st!=prev:
            # 交代時、新しい突破役と他の残存機の、記憶した相手護衛の目標点までの距離
            sw.append((t,prev,st,r))
        prev=st
    return first,sw,last,ammo
stat=defaultdict(lambda:defaultdict(int));ex=[]
for key,(c,ch,p) in IDX.items():
    block,opp,color,seed,var,slot=key
    sc=ch['scores'][color];res='win' if sc>.5 else 'loss' if sc<.5 else 'draw'
    first,sw,last,ammo=analyse(p,color)
    g=f"{block}/{opp}/{var}"
    stat[g][res]+=1
    if sw:
        t0=sw[0][0];old=sw[0][1][0] if sw[0][1] else None
        cause='dead' if old and last.get(old,0)<t0 else 'ammo'
        stat[g][f'{res}_switch_{cause}']+=1
        stat[g][f'{res}_switch_t_sum']+=t0
print(json.dumps({g:dict(v) for g,v in sorted(stat.items())},indent=0))
