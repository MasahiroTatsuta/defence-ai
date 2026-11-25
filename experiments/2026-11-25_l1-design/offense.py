"""L1設計の見込み1：守りに1機を割く代償の大きさ（新しい対戦0、判定に使わない）。
記録：W2探索540・W2追試720・Q1探索540・Q1追試720の合法記録 s1_legal（提出側の陣営だけ、3秒ごと）。
- 発射：味方一覧 friends[].ammo の減り。狙い：減る直前2フレームの、その機体の applied_action の target が指す航跡。
- 勝った試合の最後の120秒に相手護衛（s1_reference.is_escort_track）の航跡へ撃った弾を、突破役（その時刻のS1の strikers）と支援機に分ける。
- 支援機の撃った弾は、その時刻に「守りの候補」（自軍護衛の前方 D=40km の点に最も近い弾のある支援機）だったかも数える。
入力は合法観測だけ（相手の真値・内部オブジェクトは使わない）。"""
import json,lzma,math,sys
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/2026-11-24_q1-exploration/helpers'))
from s1_reference import is_escort_track
DIRS=['experiments/2026-11-23_w2-exploration','experiments/2026-11-23_w2-confirmation','experiments/2026-11-24_q1-exploration','experiments/2026-11-24_q1-confirmation']
D=40000.
H=lambda a,b:math.hypot(float(a[0])-float(b[0]),float(a[1])-float(b[1]))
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
def guard_candidate(inp,strikers):
    esc=inp['escort']['p'];st=(float(esc[0])+D,float(esc[1]))
    sup=[f for f in inp['friends'] if f['name'] not in strikers and f['ammo']>0]
    if not sup:return None
    return min(sup,key=lambda f:(H(f['p'],st),f['name']))['name']
def one(d,m):
    card=json.loads((m/'card.json').read_text());chk=json.loads((m/'check.json').read_text())
    fr=frames_of(m);ts=sorted(fr)
    if not ts:return None
    team=next(iter(fr[ts[0]].values()))['team'];s=chk['scores'][team]
    res='win' if s>0.5 else ('draw' if s==0.5 else 'loss');T=ts[-1]
    shots=[]  # (t, shooter, role, escort_target, launch_range, was_guard_candidate)
    prev_ammo={};hist=defaultdict(list)
    for i,t in enumerate(ts):
        rows=fr[t];any_row=next(iter(rows.values()));inp=any_row['input']
        strikers=any_row['decision'].get('strikers') or []
        gc=guard_candidate(inp,strikers)
        for f in inp['friends']:
            n=f['name'];a=f['ammo']
            if n in prev_ammo and a<prev_ammo[n]:
                # 減る直前2フレームのその機体の狙い
                tgt=None;rng=None;role=None;wasg=None
                for (tp,r,gcp,stp) in reversed(hist[n][-2:]):
                    k=int(r['applied_action'].get('target',0));en=r['input']['enemies']
                    role='striker' if n in stp else 'support';wasg=(gcp==n)
                    if 1<=k<=len(en):
                        p,v=en[k-1]
                        own=next(x for x in r['input']['friends'] if x['name']==n)
                        tgt=is_escort_track(p,v);rng=H(own['p'],p);break
                for _ in range(prev_ammo[n]-a):shots.append((t,n,role,tgt,rng,wasg))
            prev_ammo[n]=a
        for n,r in rows.items():hist[n].append((t,r,gc,strikers))
    return dict(dir=d.split('/')[-1],block=card['block'],variant=card['variant'],opponent=card['opponent'],res=res,T=T,shots=shots)
if __name__=='__main__':
    out=[x for d,m in matches() if (x:=one(d,m))]
    json.dump(out,lzma.open(Path(__file__).with_name('offense.json.xz'),'wt'))
    W=[x for x in out if x['res']=='win']
    c=Counter()
    for x in W:
        late=[s for s in x['shots'] if s[0]>=x['T']-120 and s[3]]
        k=('striker' if any(s[2]=='striker' for s in late) else '')+('+support' if any(s[2]=='support' for s in late) else '')
        c[k or 'none']+=1
        if k=='+support':c['support_only_by_guard_candidate']+=any(s[5] for s in late if s[2]=='support')
    print('games',len(out),'wins',len(W));print(dict(c))
    allshots=[s for x in out for s in x['shots']]
    cc=Counter((s[2],s[3]) for s in allshots);print('shots by role/escort-target',dict(cc))
    g=Counter((s[2],s[5]) for s in allshots if s[2]=='support');print('support shots by guard-candidate',dict(g))
    import statistics as st
    for role in ('striker','support'):
        r=[s[4] for s in allshots if s[2]==role and s[3] and s[4] is not None]
        if r:print(role,'escort-shot launch range km: n',len(r),'q25/50/75',[round(q/1000,1) for q in st.quantiles(r,n=4)])
