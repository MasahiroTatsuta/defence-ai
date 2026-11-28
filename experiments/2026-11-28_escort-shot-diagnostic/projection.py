"""E1設計の見込み：土台の記録にE1の規則（相手護衛と識別できる航跡を狙い、その3次元距離が40kmを越える行は target を0）を当てたときの
差し替え行数（自機に弾があり、適用後の target が相手護衛の航跡で、距離が40km超）。軌跡を変えた反実は作れないので目安。出力 projection.json。"""
import json,lzma,math,sys,statistics as st
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT/'experiments/2026-11-27_l2-exploration/helpers'))
from s1_reference import is_escort_track
from escort_shots import DIRS,frames_of
per=[];by=Counter();launch_rows=0
for d in DIRS:
    for m in sorted((ROOT/d).glob('runs/*/job01/recovered/files/*/matches/*')):
        if not (m/'s1_legal.jsonl.xz').exists():continue
        card=json.loads((m/'card.json').read_text())
        if card['variant']!='Q1' or (d.endswith(('l1-exploration','l2-exploration','l2-confirmation')) and card['block']!='G'):continue
        n=0
        for line in lzma.open(m/'s1_legal.jsonl.xz'):
            r=json.loads(line)
            if r['kind']!='deploy' or not r.get('S1'):continue
            inp=r['input'];k=int(r['applied_action'].get('target',0));en=inp['enemies']
            if not 1<=k<=len(en):continue
            p,v=en[k-1]
            if not is_escort_track(p,v):continue
            me=next(f for f in inp['friends'] if f['name']==inp['own'])
            rng=math.dist(me['p'],p)
            if rng>40000:
                n+=1;by['striker' if inp['own'] in (r['decision'].get('strikers') or []) else 'support']+=1
                launch_rows+=bool(r.get('launch_flag'))
        per.append(n)
out=dict(games=len(per),rows_per_game=sum(per)/len(per),median=st.median(per),q=st.quantiles(per,n=4),games_with_rows=sum(x>0 for x in per),by_role=dict(by),launch_flag_rows=launch_rows)
(HERE/'projection.json').write_text(json.dumps(out,indent=1)+'\n');print(out)
