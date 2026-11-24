"""次の案のための診断：自機MWS中の機動（NNのturn・pitchはほぼ一様な乱択）と、その後の撃墜の関係。新しい対戦0、判定に使わない。
MWS区間：同じ機体の deploy 行で own_mws が真の連続（行の間隔が10秒以下）。撃墜：その機体の行が区間の終わりから60秒以内に途切れ、試合終了の10秒より前。
NNの選択がほぼ一様な乱択なので、区間の最初の数行の選択ごとの撃墜率は、ほぼ無作為化した比較になる（ただし adapter が上書きした行は除く）。"""
import json,lzma,math,sys
from collections import defaultdict,Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
DIRS=['experiments/2026-11-23_n1-exploration','experiments/2026-11-23_w2-exploration','experiments/2026-11-23_w2-confirmation']
def matches():
    for d in DIRS:
        for m in sorted((ROOT/d).glob('runs/*/job01/recovered/files/*/matches/*')):
            if (m/'s1_legal.jsonl.xz').exists():yield d,m
def episodes(m):
    rows=defaultdict(list);tmax=0.
    for line in lzma.open(m/'s1_legal.jsonl.xz'):
        r=json.loads(line)
        if r['kind']!='deploy':continue
        t=float(r['input']['t']);tmax=max(tmax,t);rows[(r['team'],r['fighter'])].append((t,r))
    card=json.loads((m/'card.json').read_text())
    out=[]
    for (team,f),rs in rows.items():
        rs.sort(key=lambda x:x[0]);last=rs[-1][0]
        died_t=last if last<tmax-10 else None
        i=0
        while i<len(rs):
            if not rs[i][1]['input'].get('own_mws') in (True,'True'):i+=1;continue
            j=i
            while j+1<len(rs) and rs[j+1][1]['input'].get('own_mws') in (True,'True') and rs[j+1][0]-rs[j][0]<=10:j+=1
            ep=[r for _,r in rs[i:j+1]];t0,t1=rs[i][0],rs[j][0]
            died=died_t is not None and died_t<=t1+60
            own=lambda r:[x for x in r['input']['friends'] if x['name']==r['input']['own']][0]
            o=own(ep[0])
            out.append(dict(card=card['card_id'],variant=card['variant'],team=team,t0=t0,dur=t1-t0,n=len(ep),died=died,
                died_dt=(died_t-t0) if died else None,
                turns=[r['applied_action']['turn'] for r in ep[:6]],nnturns=[r['nn_action']['turn'] for r in ep[:6]],
                pitches=[r['applied_action']['pitch'] for r in ep[:6]],alt=-o['p'][2],speed=math.sqrt(sum(x*x for x in o['v'])),
                ammo=o['ammo'],striker=ep[0]['input']['own'] in (ep[0]['decision'].get('strikers') or []),
                nmsl=len(ep[0].get('mws_directions') or []),dt_rows=[rs[k+1][0]-rs[k][0] for k in range(i,min(j,i+3))]))
            i=j+1
    return out
if __name__=='__main__':
    eps=[e for d,m in matches() for e in episodes(m)]
    json.dump(eps,lzma.open(Path(__file__).with_name('episodes.json.xz'),'wt'))
    print(len(eps),'episodes',sum(e['died'] for e in eps),'died')
