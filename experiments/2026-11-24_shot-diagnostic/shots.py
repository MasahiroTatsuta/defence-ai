"""次の案のための診断：発射ごとの状況（距離・自機高度・相手の接近）と命中の関係（新しい対戦0、判定に使わない）。
発射は合法記録 s1_legal で自機の残弾（friends[].ammo）が次の行で減った行（launch_flag は公式の発射数より多い陣営が約半数あったので使わない）。公式の launched_missiles と数が一致する陣営だけを推定に使う（不一致の数は result.json に残す）。狙った航跡は、減る前の行から遡って最も近い launch_flag の行（発射の指令、15秒以内）の applied_action.target（k≥1 → enemies[k-1]）。
1発ごとの命中は合法観測に無いので、試合ごとの公式の命中数 hit_counts を「その試合の各発射の命中確率の和」とみなし、区分ごとの命中確率を非負最小二乗で推定する。
対象：N1探索540、W2探索540、W2追試720（D2・N1・W2腕、G・H両ブロック、記録のある陣営だけ）。"""
import json,lzma,math,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
DIRS=['experiments/2026-11-23_n1-exploration','experiments/2026-11-23_w2-exploration','experiments/2026-11-23_w2-confirmation']
RANGE=[0,20e3,40e3,60e3,80e3,1e9];ALT=[-1e9,3e3,6e3,1e9]
def rbin(x,edges):return next(i for i in range(len(edges)-1) if edges[i]<=x<edges[i+1])
def matches():
    for d in DIRS:
        for m in sorted((ROOT/d).glob('runs/*/job01/recovered/files/*/matches/*')):
            if (m/'s1_legal.jsonl.xz').exists():yield d,m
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
            # 発射の指令を出した行：減る前の行から遡って最も近い launch_flag の行（15秒以内）。無ければ減る前の行
            back=[q for q in rs[max(0,idx-5):idx+1] if q['launch_flag'] and r0['input']['t']-q['input']['t']<=15]
            r=back[-1] if back else r0;lag=r0['input']['t']-r['input']['t'] if back else None
            i=r['input'];own=[f for f in i['friends'] if f['name']==i['own']][0];k=r['applied_action']['target']
            rec=dict(t=i['t'],alt=-own['p'][2],speed=math.hypot(*own['v'][:2]),target=k,striker=i['own'] in (r['decision'].get('strikers') or []),mws=bool(i.get('own_mws')),flag=bool(back),lag=lag,assigned=bool((r['decision'].get('p1') or {}).get('applied')),ammo_before=ammo(r))
            if 1<=k<=len(i['enemies']):
                p,v=i['enemies'][k-1];dx=[p[j]-own['p'][j] for j in range(3)];rng=math.sqrt(sum(x*x for x in dx))
                closing=-sum((v[j]-own['v'][j])*dx[j] for j in range(3))/rng if rng>0 else 0.
                rec.update(range=rng,target_alt=-p[2],closing=closing,target_x=p[0],target_speed=math.hypot(*v[:2]))
            by[team].extend([rec]*n)
    out=[]
    for team,ss in by.items():
        out.append(dict(flag_minus_official=len(ss)-diag['launched_missiles'][team],card=card,team=team,variant=card['variant'] if (card['block']=='G' or team==card['color']) else card['opponent'],shots=ss,hits=diag['hit_counts'][team],launched=diag['launched_missiles'][team]))
    return out
def nnls(A,b,iters=20000):
    x=np.full(A.shape[1],.2);L=np.linalg.norm(A,2)**2
    for _ in range(iters):x=np.clip(x-(A.T@(A@x-b))/L,0,1)
    return x
def boot(A,b,n=200,seed=0):
    rng=np.random.default_rng(seed);xs=[]
    for _ in range(n):
        idx=rng.integers(0,len(b),len(b));xs.append(nnls(A[idx],b[idx],4000))
    return np.std(xs,axis=0)
def fit(teams,key,labels):
    A=np.zeros((len(teams),len(labels)));b=np.array([t['hits'] for t in teams],float)
    for i,t in enumerate(teams):
        for s in t['shots']:A[i,key(s)]+=1
    x=nnls(A,b);se=boot(A,b)
    return {lab:dict(shots=int(A[:,j].sum()),p_hit=round(float(x[j]),3),se=round(float(se[j]),3)) for j,lab in enumerate(labels)}
if __name__=='__main__':
    teams_all=[t for d,m in matches() for t in shots(m)]
    teams=[t for t in teams_all if t['flag_minus_official']==0]  # 発射の数え方が公式と一致する陣営だけを推定に使う
    allshots=[s for t in teams for s in t['shots']]
    rl=[f'{int(RANGE[i]/1e3)}-{int(RANGE[i+1]/1e3) if RANGE[i+1]<1e8 else "inf"}km' for i in range(len(RANGE)-1)]+['no target']
    al=['<3km','3-6km','>=6km']
    CL=['opening','closing<300','closing>=300','no target']
    ckey=lambda s:(0 if s.get('closing',0)<0 else 1 if s['closing']<300 else 2) if 'range' in s else 3
    rkey=lambda s:rbin(s['range'],RANGE) if 'range' in s else len(RANGE)-1
    from collections import Counter
    out=dict(team_matches_all=len(teams_all),flag_minus_official=dict(Counter(t['flag_minus_official'] for t in teams_all)),team_matches=len(teams),shots=len(allshots),hits=sum(t['hits'] for t in teams),
             by_range=fit(teams,rkey,rl),
             by_own_altitude=fit(teams,lambda s:rbin(s['alt'],ALT),al),
             by_range_x_altitude=fit(teams,lambda s:rkey(s)*3+rbin(s['alt'],ALT),[f'{r}|{a}' for r in rl for a in al]),
             by_closing=fit(teams,ckey,CL),
             by_role=fit(teams,lambda s:int(s['striker']),['support','striker']),
             by_role_x_closing=fit(teams,lambda s:int(s['striker'])*4+ckey(s),[f'{r}|{c}' for r in ('support','striker') for c in CL]),
             by_support_assigned_x_closing=fit(teams,lambda s:(0 if s['striker'] else 1+int(s['assigned']))*4+ckey(s),[f'{r}|{c}' for r in ('striker','support_unassigned','support_D2_assigned') for c in CL]),
             by_closing_x_range=fit(teams,lambda s:ckey(s)*3+(0 if s.get('range',0)<40e3 else 1 if s['range']<60e3 else 2),[f'{c}|{r}' for c in CL for r in ('<40km','40-60km','>=60km')]))
    sv=defaultdict(lambda:defaultdict(int))
    for t in teams:
        for s in t['shots']:sv[t['variant']][rkey(s)]+=1
    n=len(teams);out['per_team_match']=dict(shots=len(allshots)/n,opening=sum(ckey(s)==0 for s in allshots)/n,
        opening_support=sum(ckey(s)==0 and not s['striker'] for s in allshots)/n,opening_under_own_MWS=sum(ckey(s)==0 and s['mws'] for s in allshots)/n,
        support_below300=sum(ckey(s) in (0,1) and not s['striker'] for s in allshots)/n,support_below300_assigned=sum(ckey(s) in (0,1) and not s['striker'] and s['assigned'] for s in allshots)/n,support=sum(not s['striker'] for s in allshots)/n)
    out['command_row']=dict(Counter((s['lag'] if s['flag'] else 'none') for s in allshots))
    out['shot_range_share_by_variant']={v:{rl[k]:round(n/sum(c.values()),3) for k,n in sorted(c.items())} for v,c in sv.items()}
    (Path(__file__).parent/'result.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n')
    print(json.dumps(out,ensure_ascii=False,indent=1))
