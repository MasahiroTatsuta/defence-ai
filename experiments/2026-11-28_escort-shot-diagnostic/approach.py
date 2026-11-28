"""次の案の診断2：自軍の機体が相手護衛にどこまで近づけたか、そのとき弾があったか（新しい対戦0、判定に使わない）。
escort_shots.py と同じ記録・同じ試合。フレームごとに、自軍の各機体から相手護衛と識別できる航跡（観測されている時だけ）までの3次元距離と残弾。
試合ごとに：弾のある機体の最接近距離、弾の無い機体の最接近距離、相手護衛への発射の距離の一覧。出力 approach.json.xz。"""
import json,lzma,math,sys
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'experiments/2026-11-27_l2-exploration/helpers'))
from s1_reference import is_escort_track
from escort_shots import DIRS,frames_of
out=[]
for d in DIRS:
    for m in sorted((ROOT/d).glob('runs/*/job01/recovered/files/*/matches/*')):
        if not (m/'s1_legal.jsonl.xz').exists():continue
        card=json.loads((m/'card.json').read_text())
        if card['variant']!='Q1' or (d.endswith(('l1-exploration','l2-exploration','l2-confirmation')) and card['block']!='G'):continue
        chk=json.loads((m/'check.json').read_text());fr=frames_of(m);ts=sorted(fr)
        if not ts:continue
        team=next(iter(fr[ts[0]].values()))['team'];score=chk['scores'][team]
        best_armed=None;best_empty=None;first_seen=None;t_armed30=None;t_empty30=None
        for t in ts:
            inp=next(iter(fr[t].values()))['input']
            esc=[(p,v) for p,v in inp['enemies'] if is_escort_track(p,v)]
            if not esc:continue
            if first_seen is None:first_seen=t
            for f in inp['friends']:
                d3=min(math.dist(f['p'],p) for p,v in esc)
                if f['ammo']>0:
                    best_armed=d3 if best_armed is None else min(best_armed,d3)
                    if d3<=30000 and t_armed30 is None:t_armed30=t
                else:
                    best_empty=d3 if best_empty is None else min(best_empty,d3)
                    if d3<=30000 and t_empty30 is None:t_empty30=t
        out.append(dict(card=card['card_id'],dir=d.split('/')[-1],opponent=card['opponent'],block=card['block'],score=score,T=ts[-1],first_seen=first_seen,
                        best_armed=best_armed,best_empty=best_empty,t_armed30=t_armed30,t_empty30=t_empty30))
json.dump(out,lzma.open(HERE/'approach.json.xz','wt'));print('games',len(out))
