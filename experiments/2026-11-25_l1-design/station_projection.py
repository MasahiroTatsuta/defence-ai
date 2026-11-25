"""L1設計の見込み3：仕組みの確認に使う2つの量を、土台の実記録で測る（新しい対戦0、判定に使わない）。
記録：Q1探索540・Q1追試720の合法記録（提出側の陣営）。腕ごと（GブロックのW2・Q1、HブロックのQ1）に、
(i) 位置：300秒以降のフレーム（弾のある支援機が1機以上）で、守りの位置 S40＝自軍護衛＋(40km,0) に最も近い弾のある支援機までの距離の中央値。
(ii) L1の規則を実際の軌跡に当てたときの差し替え行（守り役で、D2の担当でなく、自機MWSが無く、S40から15km超の行）。
L1が飛べば守り役は守りの位置の近くに留まるので、(ii)は実際より多めに出る（軌跡を変えた反実は作れない）。入力は合法観測だけ。"""
import json,math,statistics as st,sys
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from offense import ROOT,frames_of,H
DIRS=['experiments/2026-11-24_q1-exploration','experiments/2026-11-24_q1-confirmation']
D,R=40000.,15000.
def matches():
    for d in DIRS:
        for m in sorted((ROOT/d).glob('runs/*/job01/recovered/files/*/matches/*')):
            if (m/'s1_legal.jsonl.xz').exists():yield d,m
dist=defaultdict(list);rows=defaultdict(list);trans=defaultdict(list)
for d,m in matches():
    card=json.loads((m/'card.json').read_text());arm=(card['block'],card['variant'])
    fr=frames_of(m);n=0;first=None
    for t in sorted(fr):
        any_row=next(iter(fr[t].values()));inp=any_row['input'];esc=inp['escort']['p'];S=(float(esc[0])+D,float(esc[1]))
        strikers=any_row['decision'].get('strikers')
        if strikers is None:continue
        sup=[f for f in inp['friends'] if f['name'] not in strikers and f['ammo']>0]
        if not sup:continue
        g=min(sup,key=lambda f:(H(f['p'],S),f['name']));dg=H(g['p'],S)
        if t>=300:dist[arm].append(dg)
        if first is None and dg<=R:first=t
        r=fr[t].get(g['name'])
        if r is None:continue
        dec=r['decision'];p1=dec.get('p1') or {}
        if r['input'].get('own_mws') or p1.get('applied'):continue
        if dg>R:n+=1
    rows[arm].append(n);trans[arm].append(first)
out={}
for arm in sorted(dist):
    a=dist[arm];f=[x for x in trans[arm] if x is not None]
    out['%s_%s'%arm]=dict(frames_t300=len(a),median_km=round(st.median(a)/1e3,1),q=[round(x/1e3,1) for x in st.quantiles(a,n=4)],
        share_within_30km=round(sum(x<=30000 for x in a)/len(a),3),
        projected_rows_per_match=round(st.mean(rows[arm]),1),projected_rows_median=st.median(rows[arm]),games=len(rows[arm]),
        games_guard_ever_within_15km=len(f),first_within_15km_median_s=st.median(f) if f else None)
(HERE/'station_projection.json').write_text(json.dumps(out,indent=1)+'\n');print(json.dumps(out,indent=1))
