"""collect.py に、撃った機体の機首方位・規則の介入・自機MWS・発射時の目標の向きを足す（診断のみ）。"""
import json,sys,glob,math,re
import numpy as np
sys.path.insert(0,'/private/tmp/claude-501/s/948434886420/scratchpad/guid')
from missiles import load,observe,tracks,near_hit,HN,VN,MV
from decode import unpack
def wrap(a):return (a+180.0)%360.0-180.0
def main(out_path,roots,R=80000.0):
    recs=[]
    for root in roots:
        for d in sorted(glob.glob(root+'/**/matches/*',recursive=True)):
            if not glob.glob(d+'/calls.jsonl.xz'):continue
            name=d.split('/')[-1]
            mt=re.match(r'.*_(G|H)_S_([A-Z0-9]+)_(Red|Blue)_([A-Z0-9]+)_normal',name)
            legal,calls=load(d);by_t=observe(legal,calls);end_t=max(by_t);ms=tracks(by_t)
            # 発射時の目標速度の向き（friend_missile の 16:19）を取り出すため、各 t の最初の call を再度読む
            first_call={}
            for lr,cr in zip(legal,calls):
                t=lr['input']['t']
                if t not in first_call:first_call[t]=cr
            for m in ms:
                o=m['obs'];gone=o[-1]['t']+3<=end_t+1e-6
                t0=o[0]['t'];rows0=by_t[t0]['rows'];fr0=rows0[0]['input']['friends']
                p0=np.array(o[0]['pos']);sh=min(fr0,key=lambda f:np.linalg.norm(np.array(f['p'])-p0));shooter=sh['name']
                strikers=None
                for lr in rows0:
                    dec=lr.get('decision')
                    if isinstance(dec,str):
                        try:dec=json.loads(dec.replace("'",'"').replace('None','null').replace('True','true').replace('False','false'))
                        except Exception:dec=None
                    if isinstance(dec,dict) and 'strikers' in dec:strikers=dec['strikers'];break
                # 発射時の目標の向き：friend_missile の該当行の目標速度方向
                obs=unpack(first_call[t0]['input'])[0];fm=obs['friend_missile'][o[0]['slot']].astype(float)
                tvel=np.array(fm[16:19]);los0=np.array(o[0]['tpos'])-np.array(sh['p'])
                beta0=math.degrees(math.atan2(los0[1],los0[0]))
                aspect=None
                if np.linalg.norm(tvel)>0 and np.linalg.norm(los0)>0:
                    aspect=math.degrees(math.acos(max(-1,min(1,float(np.dot(tvel,-los0)/np.linalg.norm(los0)/np.linalg.norm(tvel))))))  # 0=目標がこちらへ向かう、180=離れる
                seq=[]
                for ob in o:
                    rows=by_t[ob['t']]['rows'];fr=rows[0]['input']['friends']
                    f=[x for x in fr if x['name']==shooter]
                    srow=[lr for lr in rows if lr['input']['own']==shooter]
                    rec=dict(t=ob['t'],mode=ob['mode'],dist=None if ob['dist'] is None else round(ob['dist']),alive=bool(f))
                    if f:
                        p=np.array(f[0]['p']);v=np.array(f[0]['v']);los=np.array(ob['tpos'])-p
                        psi=math.degrees(math.atan2(v[1],v[0]));brg=math.degrees(math.atan2(los[1],los[0]))
                        rec.update(psi=round(psi,1),off_h=round(abs(wrap(brg-psi)),1),dev0=round(abs(wrap(psi-beta0)),1),rng=round(float(np.linalg.norm(los))))
                    if srow:
                        lr=srow[0]
                        na=lr['nn_action'];aa=lr['applied_action']
                        na=json.loads(na.replace("'",'"')) if isinstance(na,str) else na
                        aa=json.loads(aa.replace("'",'"')) if isinstance(aa,str) else aa
                        rec.update(nn_turn=na.get('turn'),applied_turn=aa.get('turn'),mws=lr['input'].get('own_mws'))
                    seq.append(rec)
                alive_ts=sorted(t for t in by_t if any(f['name']==shooter for f in by_t[t]['rows'][0]['input']['friends']))
                after=[t for t in sorted(by_t) if t>t0 and not any(f['name']==shooter for f in by_t[t]['rows'][0]['input']['friends'])]
                death_t=after[0] if after else None
                recs.append(dict(shooter_death_t=death_t,end_t=end_t,match=name,block=mt.group(1) if mt else None,opp=mt.group(2) if mt else None,color=mt.group(3) if mt else None,arm=mt.group(4) if mt else None,
                    launch_t=m['launch_t'],shooter=shooter,striker=(shooter in strikers) if strikers is not None else None,aspect=None if aspect is None else round(aspect,1),
                    d0=o[0]['dist'],gone=gone,hit=(near_hit(m) if gone else None),seq=seq))
    json.dump(recs,open(out_path,'w'));print('missiles',len(recs))
if __name__=='__main__':main(sys.argv[1],sys.argv[2:])
