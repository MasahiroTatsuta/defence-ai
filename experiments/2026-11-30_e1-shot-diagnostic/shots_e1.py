"""次の案のための診断：E1の探索540・追試720の記録で、まだ当たりにくい発射が残っていないか（新しい対戦0、判定に使わない）。
方法は 2026-11-24_shot-diagnostic/shots.py と同じ（発射＝自機の残弾の減り、狙い＝直前の launch_flag の行の applied_action.target、
試合ごとの公式の命中数を各発射の命中確率の和とみなす非負最小二乗、SEは試合のbootstrap）。加えて、狙った航跡が相手護衛と識別できるか
（s1_reference.is_escort_track、合法観測の位置・速度だけ）で分ける。E1とL2の両方の陣営を推定に使い、本数は腕ごとにも数える。"""
import json,lzma,math,sys
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/2026-11-28_e1-exploration/helpers'))
from s1_reference import is_escort_track
sys.path.insert(0,str(ROOT/'experiments/2026-11-24_shot-diagnostic'))
from shots import nnls,boot
DIRS=['experiments/2026-11-28_e1-exploration','experiments/2026-11-29_e1-confirmation']
RB=[0,20e3,30e3,40e3,60e3,1e12];RL=['<20','20-30','30-40','40-60','>=60']
def rbin(x):return next(i for i in range(len(RB)-1) if RB[i]<=x<RB[i+1])
def matches():
    for d in DIRS:
        for m in sorted((ROOT/d).glob('runs/*/job01/recovered/files/*/matches/*')):
            if (m/'s1_legal.jsonl.xz').exists():yield m
def shots(m):
    card=json.loads((m/'card.json').read_text());diag=json.loads((m/'0/validation_results.json').read_text())['details']['0']['diagnostics']
    rows=defaultdict(list)
    for line in lzma.open(m/'s1_legal.jsonl.xz'):
        r=json.loads(line)
        if r['kind']=='deploy':rows[(r['team'],r['fighter'])].append(r)
    ammo=lambda r:[f for f in r['input']['friends'] if f['name']==r['input']['own']][0]['ammo']
    by=defaultdict(list)
    for (team,fighter),rs in rows.items():
        rs.sort(key=lambda r:r['input']['t']);by.setdefault(team,[])
        for idx,(r0,nxt) in enumerate(zip(rs,rs[1:])):
            n=ammo(r0)-ammo(nxt)
            if n<=0:continue
            back=[q for q in rs[max(0,idx-5):idx+1] if q['launch_flag'] and r0['input']['t']-q['input']['t']<=15]
            r=back[-1] if back else r0
            i=r['input'];own=[f for f in i['friends'] if f['name']==i['own']][0];k=r['applied_action']['target']
            rec=dict(t=i['t'],alt=-own['p'][2],striker=i['own'] in (r['decision'].get('strikers') or []),mws=bool(i.get('own_mws')),
                     assigned=bool((r['decision'].get('p1') or {}).get('applied')),ammo_before=ammo(r))
            if 1<=k<=len(i['enemies']):
                p,v=i['enemies'][k-1];dx=[p[j]-own['p'][j] for j in range(3)];rng=math.sqrt(sum(x*x for x in dx))
                closing=-sum((v[j]-own['v'][j])*dx[j] for j in range(3))/rng if rng>0 else 0.
                rec.update(range=rng,closing=closing,escort=bool(is_escort_track(p,v)),target_alt=-p[2],aspect_cos=(-sum(v[j]*dx[j] for j in range(3))/(rng*max(1e-9,math.sqrt(sum(x*x for x in v))))) if rng>0 else 0.)
            by[team].extend([rec]*n)
    out=[]
    for team,ss in by.items():
        var=card['variant'] if (card['block']=='G' or team==card['color']) else card['opponent']
        out.append(dict(ok=len(ss)==diag['launched_missiles'][team],card=card['card_id'],block=card['block'],team=team,variant=var,shots=ss,hits=diag['hit_counts'][team],
                        score=json.loads((m/'check.json').read_text())['scores'][team]))
    return out
def fit(teams,key,labels):
    A=np.zeros((len(teams),len(labels)));b=np.array([t['hits'] for t in teams],float)
    for i,t in enumerate(teams):
        for s in t['shots']:A[i,key(s)]+=1
    x=nnls(A,b);se=boot(A,b)
    n=len(teams)
    return {lab:dict(shots=int(A[:,j].sum()),per_match=round(A[:,j].sum()/n,3),p_hit=round(float(x[j]),3),se=round(float(se[j]),3)) for j,lab in enumerate(labels)}
if __name__=='__main__':
    allt=[t for m in matches() for t in shots(m)]
    teams=[t for t in allt if t['ok']]
    role=lambda s:'striker' if s['striker'] else 'support'
    def cat(s):
        if 'range' not in s:return 'no target'
        return f"{role(s)}|{'escort' if s['escort'] else 'other'}|{RL[rbin(s['range'])]}"
    labels=[f'{r}|{e}|{b}' for r in ('striker','support') for e in ('escort','other') for b in RL]+['no target']
    def cat2(s):  # 護衛でない航跡：役割×接近（離れる／300未満／300以上）×距離（<40／>=40）
        if 'range' not in s or s['escort']:return 'escort or none'
        c='opening' if s['closing']<0 else 'lt300' if s['closing']<300 else 'ge300'
        return f"{role(s)}|{c}|{'<40' if s['range']<40e3 else '>=40'}"
    lab2=[f'{r}|{c}|{d}' for r in ('striker','support') for c in ('opening','lt300','ge300') for d in ('<40','>=40')]+['escort or none']
    def cat3(s):  # 護衛でない航跡・自機MWS中か
        if 'range' not in s or s['escort']:return 'escort or none'
        return f"{role(s)}|{'mws' if s['mws'] else 'no_mws'}"
    lab3=[f'{r}|{m}' for r in ('striker','support') for m in ('mws','no_mws')]+['escort or none']
    out=dict(team_matches_all=len(allt),team_matches=len(teams),by_variant=dict(Counter(t['variant'] for t in teams)),
             shots=sum(len(t['shots']) for t in teams),hits=sum(t['hits'] for t in teams),
             role_target_range=fit(teams,lambda s:labels.index(cat(s)),labels),
             other_role_closing_range=fit(teams,lambda s:lab2.index(cat2(s)),lab2),
             other_role_mws=fit(teams,lambda s:lab3.index(cat3(s)),lab3))
    for v in ('E1','L2'):
        tv=[t for t in teams if t['variant']==v];c=Counter(cat(s) for t in tv for s in t['shots'])
        out[f'per_match_{v}']={k:round(n/len(tv),3) for k,n in sorted(c.items())}
    (Path(__file__).parent/'result.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n')
    print(json.dumps(out,ensure_ascii=False,indent=1))
