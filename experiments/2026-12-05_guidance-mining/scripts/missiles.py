"""味方誘導弾の観測（NN入力の friend_missile）から、1発ごとの軌跡・誘導状態・推定の当否を作る（診断のみ）。"""
import json,lzma,sys,math
import numpy as np
sys.path.insert(0,'/private/tmp/claude-501/s/948434886420/scratchpad/guid')
from decode import unpack
HN,VN,MV=200000.0,20000.0,1200.0
MODES=('GUIDED','SELF','MEMORY')

def load(d):
    legal=[];calls=[]
    with lzma.open(d+'/s1_legal.jsonl.xz','rt') as f:
        for line in f:legal.append(json.loads(line))
    with lzma.open(d+'/calls.jsonl.xz','rt') as f:
        f.readline()
        for line in f:
            r=json.loads(line)
            if r['module'].startswith('SubmissionAgent'):calls.append(r)
    assert len(calls)==len(legal)
    return legal,calls

def observe(legal,calls):
    """t -> (missiles list, legal rows of that t)"""
    by_t={}
    for lr,cr in zip(legal,calls):
        assert lr['agent']==cr['agent']
        t=lr['input']['t']
        if t not in by_t:
            obs=unpack(cr['input'])[0]
            fm=obs['friend_missile'];mask=obs['observation_mask']['friend_missile']
            ms=[]
            for i in range(fm.shape[0]):
                if mask[i]<0.5:continue
                v=fm[i].astype(float)
                ms.append(dict(slot=i,pos=(v[0]*HN,v[1]*HN,v[2]*VN),speed=v[3]*MV,ft=v[7]*60.0,
                    dist=(1.0-v[8])*HN if v[8]>0 else None,mode=MODES[int(np.argmax(v[9:12]))],
                    tpos=(v[12]*HN,v[13]*HN,v[14]*VN),tspeed=v[15]*MV,thrust=v[19]))
            by_t[t]=dict(missiles=ms,rows=[])
        by_t[t]['rows'].append(lr)
    return by_t

def tracks(by_t):
    """発射時刻（t−ft）でまとめる。同じ秒の複数発射は初期位置で分ける。"""
    out={}
    for t in sorted(by_t):
        for m in by_t[t]['missiles']:
            lt=round(t-m['ft'],1)
            key=None
            for k,o in out.items():
                if abs(k[0]-lt)<0.6 and o['obs'][-1]['t']<t and o['obs'][-1]['t']>=t-3.5:
                    last=o['obs'][-1]
                    if math.dist(last['pos'],m['pos'])<(last['speed']+m['speed'])*3.5/2+2000:key=k;break
            if key is None:
                key=(lt,len(out));out[key]=dict(launch_t=lt,obs=[])
            out[key]['obs'].append(dict(t=t,**m))
    return list(out.values())

def outcome(msl,end_t):
    last=msl['obs'][-1]
    if last['t']+3>end_t+1e-6:return 'alive_at_end'
    reach=last['speed']*3.0+1500.0
    closing=None
    if len(msl['obs'])>=2 and msl['obs'][-2]['dist'] is not None and last['dist'] is not None:
        closing=msl['obs'][-2]['dist']-last['dist']
    if last['dist'] is not None and last['dist']<reach and (closing is None or closing>0):return 'hit_inferred'
    return 'miss_inferred'

def closing(o):
    if len(o)>1 and o[-2]['dist'] is not None and o[-1]['dist'] is not None:return o[-2]['dist']-o[-1]['dist']
    return None
def near_hit(m,k_close=1.3,base=1500.0):
    o=m['obs'];last=o[-1];cl=closing(o)
    if last['dist'] is None:return False
    if cl is None:cl=last['speed']*3.0*0.8
    return bool(cl>300.0 and last['dist']<base+k_close*cl)

if __name__=='__main__':
    import glob,collections
    root=sys.argv[1]
    tot=collections.Counter();agree=0;n=0;rows=[]
    for d in sorted(glob.glob(root+'/**/matches/*',recursive=True)):
        if not glob.glob(d+'/calls.jsonl.xz'):continue
        legal,calls=load(d)
        by_t=observe(legal,calls)
        end_t=max(by_t)
        ms=tracks(by_t)
        vr=json.load(open(glob.glob(d+'/0/validation_results.json')[0]))
        own=vr['own'];diag=vr['details']['0']['diagnostics']
        team=legal[0]['team']
        hits=sum(outcome(m,end_t)=='hit_inferred' for m in ms)
        off=diag['hit_counts'][team];launched=diag['launched_missiles'][team]
        n+=1;agree+=(hits==off)
        rows.append((d.split('/')[-1][:60],team,len(ms),launched,hits,off))
        for m in ms:tot[outcome(m,end_t)]+=1
    for r in rows:print(*r)
    print('matches',n,'hit count agree',agree,tot)
