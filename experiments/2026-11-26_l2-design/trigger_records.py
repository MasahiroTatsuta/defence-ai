"""L2設計の記録1：切り替えの時刻と条件を選ぶための、試合ごとの時系列の要約（新しい対戦0、判定に使わない）。
記録：Q1探索540・Q1追試720・L1探索540の合法記録 s1_legal（提出側の陣営、3秒ごと）。
- 土台Q1の試合（Q1探索・追試のQ1腕〔G・H〕、L1探索のGのQ1腕）：フレームごとに
  守り役の候補（弾のある支援機のうち S40＝自軍護衛＋(40km,0) に最も近い1機）・その距離・残弾・弾のある支援機の数・自軍の残弾の合計、
  最初の突破役（t=0の並び順の先頭）がまだ突破役か、を残す。発射は offense.py と同じ（味方一覧の ammo の減り、狙いは直前2フレームの target）。
- L1の試合（L1探索のL1腕〔G・H〕）：守り役が差し替えた行の、次のフレームまでの守りの位置への距離の縮み（戻る速さ）。
入力は合法観測だけ（相手の真値・内部オブジェクトは使わない）。出力 trigger_records.json.xz。"""
import json,lzma,math,sys
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/2026-11-26_l1-exploration/helpers'))
from s1_reference import is_escort_track
D=40000.
H=lambda a,b:math.hypot(float(a[0])-float(b[0]),float(a[1])-float(b[1]))
DIRS=['experiments/2026-11-24_q1-exploration','experiments/2026-11-24_q1-confirmation','experiments/2026-11-26_l1-exploration']
def matches():
    for d in DIRS:
        for m in sorted((ROOT/d).glob('runs/*/job01/recovered/files/*/matches/*')):
            if (m/'s1_legal.jsonl.xz').exists():yield d,m
def frames_of(m):
    fr=defaultdict(dict)
    for line in lzma.open(m/'s1_legal.jsonl.xz'):
        r=json.loads(line)
        if r['kind']!='deploy' or not r.get('S1'):continue
        fr[round(float(r['input']['t']))][r['input']['own']]=r
    return fr
def q1_game(d,m,card,score,fr):
    ts=sorted(fr);first_striker=None;prev_ammo={};hist=defaultdict(list);frames=[];shots=[]
    for t in ts:
        rows=fr[t];any_row=next(iter(rows.values()));inp=any_row['input']
        strikers=any_row['decision'].get('strikers') or []
        if first_striker is None and strikers:first_striker=strikers[0]
        esc=inp['escort']['p'];S=(float(esc[0])+D,float(esc[1]))
        sup=[f for f in inp['friends'] if f['name'] not in strikers and f['ammo']>0]
        g=min(sup,key=lambda f:(H(f['p'],S),f['name'])) if sup else None
        frames.append(dict(t=t,guard=g['name'] if g else None,dist=H(g['p'],S) if g else None,guard_ammo=g['ammo'] if g else 0,
                           armed=len(sup),team_ammo=sum(f['ammo'] for f in inp['friends']),alive=len(inp['friends']),
                           first_striker_on=first_striker in strikers,
                           guard_assigned=bool(((rows.get(g['name']) or {}).get('decision') or {}).get('p1',{}).get('applied')) if g else False))
        for f in inp['friends']:
            n=f['name'];a=f['ammo']
            if n in prev_ammo and a<prev_ammo[n]:
                tgt=None;role=None;wasg=None
                for (tp,r,gcp,stp) in reversed(hist[n][-2:]):
                    k=int(r['applied_action'].get('target',0));en=r['input']['enemies']
                    role='striker' if n in stp else 'support';wasg=(gcp==n)
                    if 1<=k<=len(en):
                        p,v=en[k-1];tgt=is_escort_track(p,v);break
                for _ in range(prev_ammo[n]-a):shots.append(dict(t=t,shooter=n,role=role,escort=tgt,guard_cand=wasg))
            prev_ammo[n]=a
        for n,r in rows.items():hist[n].append((t,r,g['name'] if g else None,strikers))
    res='win' if score>0.5 else ('draw' if score==0.5 else 'loss')
    return dict(dir=d.split('/')[-1],card=card['card_id'],block=card['block'],opponent=card['opponent'],color=card['color'],
                res=res,score=score,T=ts[-1],frames=frames,shots=shots)
def l1_speed(fr):
    """L1の差し替え行の、次のフレーム（3秒後）までの守りの位置への距離の縮み（m/s）。"""
    out=[];ts=sorted(fr)
    for a,b in zip(ts,ts[1:]):
        for n,r in fr[a].items():
            l1=r['decision'].get('l1') or {}
            if not l1.get('applied'):continue
            r2=fr[b].get(n)
            if r2 is None:continue
            l2=r2['decision'].get('l1') or {}
            if l2.get('guard')!=n or l2.get('distance') is None:continue
            out.append(((l1['distance']-l2['distance'])/(b-a),l1['distance']))
    return out
if __name__=='__main__':
    games=[];speeds=[]
    for d,m in matches():
        card=json.loads((m/'card.json').read_text());chk=json.loads((m/'check.json').read_text())
        fr=frames_of(m)
        if not fr:continue
        team=next(iter(fr[min(fr)].values()))['team'];score=chk['scores'][team]
        if card['variant']=='Q1':games.append(q1_game(d,m,card,score,fr))
        elif card['variant']=='L1':speeds+=l1_speed(fr)
    json.dump(dict(games=games,l1_return_speed=speeds),lzma.open(Path(__file__).with_name('trigger_records.json.xz'),'wt'))
    print('Q1 games',len(games),'L1 applied-row speed samples',len(speeds))
