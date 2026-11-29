"""Q2の見込み：E1の実記録（E1探索540・追試720のE1の陣営）に、Q2の規則（突破役で、土台の後の target が相手護衛でない航跡を指し、
接近速度が300m/s未満なら target を0）を当てたときの差し替え行数（1試合あたり）。軌跡を変えた反実は作れないので目安。新しい対戦0。"""
import json,lzma,sys,statistics as st
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/2026-11-28_e1-exploration/helpers'))
from s1_reference import is_escort_track
from q1_reference import closing_speed
DIRS=['experiments/2026-11-28_e1-exploration','experiments/2026-11-29_e1-confirmation']
per=[];reasons=Counter();by_block=Counter();n_block=Counter();mws=0;ammo=Counter()
for d in DIRS:
    for m in sorted((ROOT/d).glob('runs/*/job01/recovered/files/*/matches/*')):
        if not (m/'s1_legal.jsonl.xz').exists():continue
        card=json.loads((m/'card.json').read_text())
        e1_team=card['color'] if card['variant']=='E1' else None
        if e1_team is None:continue
        n=0
        for line in lzma.open(m/'s1_legal.jsonl.xz'):
            r=json.loads(line)
            if r['kind']!='deploy' or not r.get('S1') or r['team']!=e1_team:continue
            s=r['input'];strikers=r['decision'].get('strikers')
            if strikers is None or s['own'] not in strikers:continue
            k=r['applied_action']['target']
            if not 1<=k<=min(len(s['enemies']),5):reasons['no target']+=1;continue
            p,v=s['enemies'][k-1];me=next(f for f in s['friends'] if f['name']==s['own'])
            if is_escort_track(p,v):reasons['escort']+=1;continue
            c=closing_speed(me['p'],me['v'],p,v)
            if c>=300:reasons['fast']+=1;continue
            reasons['applied']+=1;n+=1;mws+=bool(s.get('own_mws'));ammo[me['ammo']]+=1
        per.append(n);by_block[card['block']]+=n;n_block[card['block']]+=1
q=st.quantiles(per,n=4)
out=dict(matches=len(per),mean=st.mean(per),median=st.median(per),quartiles=q,min=min(per),max=max(per),zero_matches=sum(x==0 for x in per),
         per_block={b:by_block[b]/n_block[b] for b in n_block},striker_rows=dict(reasons),applied_under_own_mws=mws,applied_ammo=dict(sorted(ammo.items())))
(Path(__file__).parent/'projection.json').write_text(json.dumps(out,indent=1)+'\n');print(json.dumps(out,indent=1))
