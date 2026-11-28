"""次の案の診断3：弾のある機体が相手護衛の航跡から25km以内にいる行で、NNが相手護衛を狙っているか（新しい対戦0、判定に使わない）。
escort_shots.py と同じ試合。行ごとに：自機に弾があり、相手護衛と識別できる航跡までの3次元距離が25km以内。その行の nn_action.target・applied_action.target が
その航跡か。試合ごとに、そうした行が最初に出た時刻と、相手護衛への最初の25km以内の発射の時刻。出力 close_window.json。"""
import json,lzma,math,sys,statistics as st
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT/'experiments/2026-11-27_l2-exploration/helpers'))
from s1_reference import is_escort_track
from escort_shots import DIRS,frames_of
rows=Counter();games=[]
for d in DIRS:
    for m in sorted((ROOT/d).glob('runs/*/job01/recovered/files/*/matches/*')):
        if not (m/'s1_legal.jsonl.xz').exists():continue
        card=json.loads((m/'card.json').read_text())
        if card['variant']!='Q1' or (d.endswith(('l1-exploration','l2-exploration','l2-confirmation')) and card['block']!='G'):continue
        chk=json.loads((m/'check.json').read_text());fr=frames_of(m);ts=sorted(fr)
        team=next(iter(fr[ts[0]].values()))['team'];score=chk['scores'][team]
        first_close=None;first_target=None;n_close=0;n_target=0;n_mws=0
        for t in ts:
            for name,r in fr[t].items():
                inp=r['input'];me=next(f for f in inp['friends'] if f['name']==inp['own'])
                if me['ammo']<1:continue
                en=inp['enemies'];idx=[i for i,(p,v) in enumerate(en) if is_escort_track(p,v) and math.dist(me['p'],p)<=25000]
                if not idx:continue
                n_close+=1;rows['close_rows']+=1
                if first_close is None:first_close=t
                k=int(r['applied_action'].get('target',0))
                on=k-1 in idx
                rows['applied_on_escort']+=on;rows['nn_on_escort']+=int(r['nn_action'].get('target',0))-1 in idx
                rows['own_mws']+=bool(inp.get('own_mws'))
                if on:
                    n_target+=1
                    if first_target is None:first_target=t
        games.append(dict(card=card['card_id'],score=score,T=ts[-1],first_close=first_close,first_target=first_target,n_close=n_close,n_target=n_target))
res=lambda x:'W' if x>.5 else 'L' if x<.5 else 'D'
c=Counter()
for g in games:
    if g['first_close'] is None:continue
    c[(res(g['score']),'close')]+=1
    c[(res(g['score']),'never targeted while close')]+=g['first_target'] is None
gap=[g['first_target']-g['first_close'] for g in games if g['first_close'] is not None and g['first_target'] is not None]
out=dict(games=len(games),rows=dict(rows),by_result={'%s %s'%k:v for k,v in c.items()},first_target_minus_first_close_q=st.quantiles(gap,n=4) if gap else None,
         close_rows_per_close_game=rows['close_rows']/max(1,sum(1 for g in games if g['first_close'] is not None)))
(HERE/'close_window.json').write_text(json.dumps(out,indent=1)+'\n');print(json.dumps(out,indent=1))
