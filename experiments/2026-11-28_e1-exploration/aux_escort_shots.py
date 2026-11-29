"""補助集計（判定に使わない、design.md 5章）：相手護衛と識別できる航跡への発射の距離の分布を、Gブロックの L2・E1 腕で比べる。
発射の数え方は診断（../2026-11-28_escort-shot-diagnostic/escort_shots.py）と同じ（味方一覧の残弾の減り、直前2フレームの applied_action.target）。"""
import json,lzma,math,sys
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'helpers'))
from s1_reference import is_escort_track
sys.path.insert(0,str(HERE.parent/'2026-11-28_escort-shot-diagnostic'))
from escort_shots import frames_of
BINS=[(0,30e3,'<30km'),(30e3,40e3,'30-40km'),(40e3,50e3,'40-50km'),(50e3,1e9,'>=50km')]
agg={};
for m in sorted(HERE.glob('runs/*/job01/recovered/files/*/matches/*')):
    card=json.loads((m/'card.json').read_text())
    if card['block']!='G':continue
    v=card['variant'];a=agg.setdefault(v,dict(matches=0,escort_shots=0,bins={b[2]:0 for b in BINS},launches=0))
    fr=frames_of(m);ts=sorted(fr);a['matches']+=1;prev={};hist=defaultdict(list)
    for t in ts:
        rows=fr[t];inp=next(iter(rows.values()))['input']
        for f in inp['friends']:
            n=f['name'];am=f['ammo']
            if n in prev and am<prev[n]:
                a['launches']+=prev[n]-am
                for r in reversed(hist[n][-2:]):
                    k=int(r['applied_action'].get('target',0));en=r['input']['enemies']
                    if 1<=k<=len(en):
                        p,vv=en[k-1]
                        if is_escort_track(p,vv):
                            own=next(x for x in r['input']['friends'] if x['name']==n);rng=math.dist(p,own['p'])
                            a['escort_shots']+=1;a['bins'][next(b[2] for b in BINS if b[0]<=rng<b[1])]+=1
                        break
            prev[n]=am
        for n,r in rows.items():hist[n].append(r)
for v in agg.values():
    v['escort_shots_per_match']=v['escort_shots']/v['matches'];v['bins_per_match']={k:x/v['matches'] for k,x in v['bins'].items()}
(HERE/'aux_escort_shots.json').write_text(json.dumps(agg,indent=1)+'\n');print(json.dumps(agg,indent=1))
