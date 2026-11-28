"""次の案の診断：相手護衛への発射はどの条件なら決め手になるか（新しい対戦0、判定に使わない）。
記録：土台Q1の合法記録 s1_legal（提出側の陣営）。Q1探索540・Q1追試720のQ1腕（G・H）、L1探索540・L2探索540・L2追試720のGのQ1腕。
- 発射：味方一覧 friends[].ammo の減り。指令は直前2フレームの、その機体の applied_action の target が指す航跡（offense.py と同じ）。
- 相手護衛の航跡：s1_reference.is_escort_track。距離・接近速度は自機と航跡の合法観測の位置・速度から。
- 決め手の代わり：その発射の後、自軍のほかの相手護衛への発射が無いまま勝ちで終わり、終わりまでが150秒以内（ミサイルの飛ぶ時間を見込む）。
- 1発ごとの命中は合法観測に無いので「決め手」は近似。出力 escort_shots.json.xz（発射ごと）と summary.json。"""
import json,lzma,math,sys
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/2026-11-27_l2-exploration/helpers'))
from s1_reference import is_escort_track
DIRS=['experiments/2026-11-24_q1-exploration','experiments/2026-11-24_q1-confirmation','experiments/2026-11-26_l1-exploration','experiments/2026-11-27_l2-exploration','experiments/2026-11-27_l2-confirmation']
H=lambda a,b:math.hypot(float(a[0])-float(b[0]),float(a[1])-float(b[1]))
def frames_of(m):
    fr=defaultdict(dict)
    for line in lzma.open(m/'s1_legal.jsonl.xz'):
        r=json.loads(line)
        if r['kind']!='deploy' or not r.get('S1'):continue
        fr[round(float(r['input']['t']))][r['input']['own']]=r
    return fr
if __name__=='__main__':
    out=[];games=0
    for d in DIRS:
        for m in sorted((ROOT/d).glob('runs/*/job01/recovered/files/*/matches/*')):
            if not (m/'s1_legal.jsonl.xz').exists():continue
            card=json.loads((m/'card.json').read_text())
            if card['variant']!='Q1' or (d.endswith(('l1-exploration','l2-exploration','l2-confirmation')) and card['block']!='G'):continue
            chk=json.loads((m/'check.json').read_text());fr=frames_of(m);ts=sorted(fr)
            if not ts:continue
            team=next(iter(fr[ts[0]].values()))['team'];score=chk['scores'][team];T=ts[-1];games+=1
            prev={};hist=defaultdict(list);shots=[]
            for t in ts:
                rows=fr[t];inp=next(iter(rows.values()))['input']
                for f in inp['friends']:
                    n=f['name'];a=f['ammo']
                    if n in prev and a<prev[n]:
                        for (tp,r,strk) in reversed(hist[n][-2:]):
                            k=int(r['applied_action'].get('target',0));en=r['input']['enemies']
                            if 1<=k<=len(en):
                                p,v=en[k-1];own=next(x for x in r['input']['friends'] if x['name']==n)
                                rel=[p[i]-own['p'][i] for i in range(3)];dv=[v[i]-own['v'][i] for i in range(3)];rng=math.sqrt(sum(x*x for x in rel))
                                closing=-sum(rel[i]*dv[i] for i in range(3))/rng if rng>0 else 0.
                                shots.append(dict(t=t,shooter=n,role='striker' if n in strk else 'support',escort=is_escort_track(p,v),range=rng,closing=closing,
                                    own_alt=-own['p'][2],tgt_alt=-p[2],nn=r['nn_action'],applied=r['applied_action'],n_left=prev[n]-1,
                                    shot_interval=r['applied_action'].get('shotInterval'),shot_threshold=r['applied_action'].get('shotThreshold')))
                                break
                        else:shots.append(dict(t=t,shooter=n,role=None,escort=None,range=None))
                    prev[n]=a
                for n,r in rows.items():hist[n].append((t,r,r['decision'].get('strikers') or []))
            esc=[s for s in shots if s['escort']]
            for i,s in enumerate(esc):
                later=[x for x in esc[i+1:] if x['t']>s['t']]
                s['decisive']=score>0.5 and not later and T-s['t']<=150
                s['game']=dict(dir=d.split('/')[-1],card=card['card_id'],opponent=card['opponent'],block=card['block'],score=score,T=T,first_escort_shot=esc[0]['t'],n_escort_shots=len(esc))
                out.append(s)
    json.dump(dict(games=games,shots=out),lzma.open(Path(__file__).with_name('escort_shots.json.xz'),'wt'))
    print('games',games,'escort shots',len(out))
