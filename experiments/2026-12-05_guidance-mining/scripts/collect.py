"""EVL探索の回収済み試合から、味方誘導弾1発ごとの記録を作る（診断のみ、新しい対戦0）。"""
import json,sys,glob,math,re,collections
import numpy as np
sys.path.insert(0,'/private/tmp/claude-501/s/948434886420/scratchpad/guid')
from missiles import load,observe,tracks
from missiles import near_hit
FOR=math.radians(90.0)
def ang(a,b):
    na=np.linalg.norm(a);nb=np.linalg.norm(b)
    if na<1e-9 or nb<1e-9:return None
    return math.acos(max(-1.0,min(1.0,float(np.dot(a,b)/(na*nb)))))
def coverage(fr,tpos,R):
    out=[]
    for f in fr:
        p=np.array(f['p']);v=np.array(f['v']);los=np.array(tpos)-p
        a=ang(v,los);rng=float(np.linalg.norm(los))
        out.append(dict(name=f['name'],off=None if a is None else math.degrees(a),rng=rng,cov=bool(a is not None and a<FOR and rng<R)))
    return out
def main(roots,out_path,R=80000.0):
    recs=[]
    for root in roots:
        for d in sorted(glob.glob(root+'/**/matches/*',recursive=True)):
            if not glob.glob(d+'/calls.jsonl.xz'):continue
            name=d.split('/')[-1]
            mt=re.match(r'.*_(G|H)_S_([A-Z0-9]+)_(Red|Blue)_([A-Z0-9]+)_normal',name)
            legal,calls=load(d);by_t=observe(legal,calls);end_t=max(by_t);ms=tracks(by_t)
            vr=json.load(open(glob.glob(d+'/0/validation_results.json')[0]));det=vr['details']['0']
            team=legal[0]['team']
            for m in ms:
                o=m['obs'];gone=o[-1]['t']+3<=end_t+1e-6
                # 発射機：最初の観測で最も近い味方
                fr0=by_t[o[0]['t']]['rows'][0]['input']['friends']
                p0=np.array(o[0]['pos']);shooter=min(fr0,key=lambda f:np.linalg.norm(np.array(f['p'])-p0))['name']
                seq=[]
                for ob in o:
                    fr=by_t[ob['t']]['rows'][0]['input']['friends']
                    cov=coverage(fr,ob['tpos'],R)
                    sh=[c for c in cov if c['name']==shooter]
                    seq.append(dict(t=ob['t'],ft=round(ob['ft'],1),mode=ob['mode'],dist=None if ob['dist'] is None else round(ob['dist']),speed=round(ob['speed']),
                        ncov=int(sum(c['cov'] for c in cov)),shooter_alive=bool(sh),shooter_off=None if not sh or sh[0]['off'] is None else round(sh[0]['off'],1),
                        shooter_rng=None if not sh else round(sh[0]['rng']),min_off=min([c['off'] for c in cov if c['off'] is not None and c['rng']<R],default=None)))
                recs.append(dict(match=name,block=mt.group(1) if mt else None,opp=mt.group(2) if mt else None,color=mt.group(3) if mt else None,arm=mt.group(4) if mt else None,
                    team=team,launch_t=m['launch_t'],shooter=shooter,gone=gone,hit=(near_hit(m) if gone else None),hit_end=(near_hit(m) if not gone else None),
                    end_reason=det['endReason'],seq=seq))
    json.dump(recs,open(out_path,'w'))
    print('missiles',len(recs))
if __name__=='__main__':
    main(sys.argv[2:],sys.argv[1])
