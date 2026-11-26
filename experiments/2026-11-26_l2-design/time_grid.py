"""L2設計の記録4：切り替え時刻 T ごとの代償・到着・公開の長い負けへの間に合い方・仕組みの確認の見込み（新しい対戦0、判定に使わない）。
入力：trigger_records.json.xz、公開パッチ原票（public_steps.py と同じ読み方・重複除き）。出力 time_grid.json。
- exposed_wins：土台Q1の勝ちのうち、T までに自軍が相手護衛へ一度も撃っていない（攻めが届く前に1機を後ろへ回す）。L1は全部の勝ちがこれ。
- decisive_guard_wins：勝ちの最後の120秒の相手護衛への発射に突破役が無く、T以降に守り役の候補が撃っている（守りに回すと失う決め手）。
- arrival：T に弾のある支援機がいる試合で T＋(守りの位置への最寄り距離−15km)÷戻る速さ（L1の実測の中央値）。
- public_cover：公開の約1,050秒以上の負けそれぞれについて、到着が試合の終わりより前の割合（手元の到着の分布と独立と仮定した平均）。
- projected_rows：L2の差し替え行の見込み（Tから、到着か試合の終わりまで、守り役がD2担当でない3秒ごとの行。軌跡は土台のまま）、1試合平均（全試合で割る）。
- active_games・rows_per_active_game：T より後まで続き、T に弾のある支援機がいる試合（守りが働く試合）と、その1試合あたりの見込みの差し替え行。
- closing90：T＋90秒まで続き、T と T＋90 に弾のある支援機がいる試合で、最寄り距離の (Tの値 − T＋90の値)（判定の仕組みの確認(2)と同じ窓）。L2では約+31km の見込み。
- closing：T＋120秒まで続き、T と T＋120 に弾のある支援機がいる試合で、最寄り距離の (Tの値 − T＋120の値)。土台Q1の実際の値（L2では約+42km の見込み）。"""
import json,lzma,glob,statistics as st
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
R=json.load(lzma.open(HERE/'trigger_records.json.xz','rt'));G=R['games']
SP=st.median([v for v,d in R['l1_return_speed'] if d>30000])
F=lambda g:min([x['t'] for x in g['shots'] if x['escort']],default=None)
at=lambda g,t:next((f for f in g['frames'] if f['t']>=t),None)
seen=set();pub=[]
for f in sorted(glob.glob(str(ROOT/'experiments/2026-11-1[2-9]*public*/recovered/**/*.txt'),recursive=True)+glob.glob(str(ROOT/'experiments/2026-11-2*public*/recovered/**/*.txt'),recursive=True)):
    try:data=json.load(open(f))
    except Exception:continue
    if not isinstance(data,list):continue
    for x in data[1:]:
        if not isinstance(x,dict) or 'detail' not in x:continue
        d=x['detail']
        if not isinstance(d.get('numAlives'),dict) or x['own'] not in d['numAlives']:continue
        k=json.dumps(x,sort_keys=True)
        if k in seen:continue
        seen.add(k);pub.append((d['step_count']*2.98,x['result']))
long_losses=[s for s,r in pub if r=='Lose' and s>=1050]
W=[g for g in G if g['res']=='win']
out=dict(return_speed_mps=SP,public_matches=len(pub),public_losses_ge1050s=len(long_losses),
         public_by_150s={f'{b}-{b+150}':dict(win=sum(1 for s,r in pub if b<=s<b+150 and r=='Win'),lose=sum(1 for s,r in pub if b<=s<b+150 and r=='Lose')) for b in range(300,2250,150)},grid={})
for T in (450,480,510,540,570,600,615,630,645,660,720):
    run=[g for g in G if g['T']>T]
    exp=[g for g in W if g['T']>T and (F(g) is None or F(g)>T)]
    dec=sum(1 for g in W if (late:=[s for s in g['shots'] if s['escort'] and s['t']>=g['T']-120]) and not any(s['role']=='striker' for s in late) and any(s['guard_cand'] and s['t']>=T for s in late))
    arr=[];rows=0;clos=[];c90=[];act_rows=[]
    for g in run:
        f=at(g,T)
        if not f or f['armed']==0:continue
        a=T+max(0,f['dist']-15000)/SP;arr.append(a)
        n=sum(1 for x in g['frames'] if T<=x['t']<min(a,g['T']) and x['armed'] and not x['guard_assigned']);rows+=n;act_rows.append(n)
        f2=at(g,T+120)
        if g['T']>=T+120 and f2 and f2['armed']:clos.append((f['dist']-f2['dist'])/1e3)
        f3=at(g,T+90)
        if g['T']>=T+90 and f3 and f3['armed']:c90.append((f['dist']-f3['dist'])/1e3)
    cover=st.mean(sum(a<=s for a in arr)/len(arr) for s in long_losses)
    out['grid'][T]=dict(running=len(run),exposed_wins=len(exp),exposed_share_of_wins=round(len(exp)/len(W),3),decisive_guard_wins=dec,
        arrival_q=[round(x) for x in st.quantiles(arr,n=4)],public_cover=round(cover,3),projected_rows_per_game=round(rows/len(G),1),
        active_games=len(act_rows),rows_per_active_game=round(st.mean(act_rows),1),rows_per_active_q=st.quantiles(act_rows,n=4),
        closing90_games=len(c90),closing90_km_baseline_median=round(st.median(c90),1),closing90_km_baseline_q=[round(x,1) for x in st.quantiles(c90,n=4)],
        closing90_km_baseline_share_ge10=round(sum(c>=10 for c in c90)/len(c90),3),
        closing_games=len(clos),closing_km_baseline_median=round(st.median(clos),1) if clos else None,
        closing_km_baseline_q=[round(x,1) for x in st.quantiles(clos,n=4)] if len(clos)>3 else None,
        closing_km_baseline_share_ge20=round(sum(c>=20 for c in clos)/len(clos),3) if clos else None)
(HERE/'time_grid.json').write_text(json.dumps(out,indent=1)+'\n');print(json.dumps(out['grid'],indent=0));print(out['public_losses_ge1050s'],out['return_speed_mps'])
