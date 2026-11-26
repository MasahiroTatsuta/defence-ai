"""L2設計の記録2：切り替えの条件の候補ごとに、守りが働く試合・代償にさらされる勝ち・間に合う負けを数える（新しい対戦0、判定に使わない）。
入力 trigger_records.json.xz（trigger_records.py）。出力 trigger_summary.json。
候補（試合ごとの切り替え時刻 τ。τ より後だけ L1 の規則を使う）：
- T300〜T900：一定の時刻。
- F：自軍が相手護衛の航跡へ最初に撃った時刻（offense.py と同じ発射の数え方）。F+60。
- C：最初の突破役（t=0の並び順の先頭）が突破役でなくなった時刻（撃墜・撃ち切り）。
- minF_T600：F と 600秒の早いほう。
数える量（土台Q1の実際の軌跡に当てる。軌跡を変えた反実は作れない）：
- active：τ が試合の終わりより前。
- exposed_wins：勝ちのうち、τ が自軍の最初の相手護衛への発射 F より前（F が無い勝ちも含む）。L1（τ=0）は全部の勝ちがこれで、攻めが遅れた。
- guard_shot_wins：勝ちのうち、τ 以降に守り役の候補が相手護衛の航跡へ撃った（守りに回すと失う決め手の上限）。
- in_time_losses：負けのうち、τ に弾のある支援機がいて、τ＋到着時間（(距離−15km)÷戻る速さ）より後に試合が終わった（守りの位置に着いてから護衛が落ちた）。
戻る速さは L1 の差し替え行で測った、守りの位置への距離の縮みの中央値（守りの位置から30km超の行）。"""
import json,lzma,statistics as st
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
R=json.load(lzma.open(HERE/'trigger_records.json.xz','rt'));G=R['games']
sp=[v for v,d in R['l1_return_speed'] if d>30000];SPEED=st.median(sp)
q=lambda a:[round(x,1) for x in st.quantiles(a,n=4)] if len(a)>=4 else None
def F(g):
    s=[x['t'] for x in g['shots'] if x['escort']];return min(s) if s else None
def C(g):
    s=[f['t'] for f in g['frames'] if not f['first_striker_on']];return min(s) if s else None
CANDS={**{f'T{T}':(lambda g,T=T:T) for T in (300,450,600,750,900)},
       'F':F,'F+60':lambda g:None if F(g) is None else F(g)+60,'C':C,
       'minF_T600':lambda g:600 if F(g) is None else min(F(g),600)}
def at(g,tau):
    return next((f for f in g['frames'] if f['t']>=tau),None)
out=dict(return_speed_mps=dict(median=round(SPEED,1),q=q(sp),n=len(sp)),games=len(G),
         results=dict(Counter(g['res'] for g in G)),
         end_time=dict(q=q([g['T'] for g in G]),share_ge600=round(sum(g['T']>=600 for g in G)/len(G),3),share_ge900=round(sum(g['T']>=900 for g in G)/len(G),3)),
         losses_by_end=dict(Counter('<450' if g['T']<450 else '450-600' if g['T']<600 else '600-900' if g['T']<900 else '>=900' for g in G if g['res']=='loss')),
         first_escort_shot=dict(q=q([F(g) for g in G if F(g) is not None]),none_all=sum(F(g) is None for g in G),
                                none_losses=sum(F(g) is None for g in G if g['res']=='loss'),
                                none_losses_ge600=sum(F(g) is None for g in G if g['res']=='loss' and g['T']>=600),
                                losses_ge600=sum(g['res']=='loss' and g['T']>=600 for g in G)),
         striker_change=dict(q=q([C(g) for g in G if C(g) is not None]),none=sum(C(g) is None for g in G)))
W=[g for g in G if g['res']=='win'];L=[g for g in G if g['res']=='loss']
cand={}
for name,fn in CANDS.items():
    act=[g for g in G if fn(g) is not None and fn(g)<g['T']]
    exp=[g for g in W if fn(g) is not None and fn(g)<g['T'] and (F(g) is None or fn(g)<F(g))]
    gs=[g for g in W if fn(g) is not None and any(s['escort'] and s['guard_cand'] and s['t']>=fn(g) for s in g['shots'])]
    dist=[];ammo=[];intime=[];noarmed=0
    for g in L:
        tau=fn(g)
        if tau is None or tau>=g['T']:continue
        f=at(g,tau)
        if f is None or f['armed']==0:noarmed+=1;continue
        dist.append(f['dist']);ammo.append(f['guard_ammo'])
        if g['T']>=tau+max(0.,f['dist']-15000)/SPEED:intime.append(g)
    tau_all=[fn(g) for g in G if fn(g) is not None]
    cand[name]=dict(tau=q(tau_all) if name not in ('T300','T450','T600','T750','T900') else None,
                    active_games=len(act),active_share=round(len(act)/len(G),3),
                    exposed_wins=len(exp),guard_shot_wins=len(gs),
                    losses_active=sum(1 for g in L if fn(g) is not None and fn(g)<g['T']),losses_no_armed_support=noarmed,
                    guard_dist_km_at_tau_losses=q([d/1e3 for d in dist]),guard_ammo_at_tau_losses=q(ammo),
                    in_time_losses=len(intime),in_time_losses_ge600=sum(g['T']>=600 for g in intime))
out['candidates']=cand;out['wins']=len(W);out['losses']=len(L)
# 一定時刻ごとの状態（全試合のそのフレーム）
snap={}
for T in (450,600,750,900):
    fs=[at(g,T) for g in G if g['T']>T];fs=[f for f in fs if f]
    snap[T]=dict(games_running=len(fs),armed_ge1=round(sum(f['armed']>=1 for f in fs)/len(fs),3) if fs else None,
                 guard_dist_km=q([f['dist']/1e3 for f in fs if f['dist'] is not None]),team_ammo=q([f['team_ammo'] for f in fs]),
                 guard_ammo=q([f['guard_ammo'] for f in fs if f['armed']]),
                 offense_not_reached=sum(1 for g in G if g['T']>T and (F(g) is None or F(g)>T)))
out['snapshot']=snap
(HERE/'trigger_summary.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n');print(json.dumps(out,indent=1,ensure_ascii=False))
