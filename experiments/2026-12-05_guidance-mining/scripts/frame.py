import json,sys,glob,math
import numpy as np
sys.path.insert(0,'/private/tmp/claude-501/s/948434886420/scratchpad/guid')
from missiles import load,observe,tracks
d=sorted(glob.glob(sys.argv[1]+'/**/matches/*',recursive=True))[0]
legal,calls=load(d);by_t=observe(legal,calls);ms=tracks(by_t)
row0=legal[0];B=np.array(json.loads(row0['team_basis']) if isinstance(row0['team_basis'],str) else row0['team_basis'])
print('team',row0['team'],'basis',B)
for m in ms[:6]:
    o=m['obs'][0];t=o['t'];rows=by_t[t]['rows']
    fr=rows[0]['input']['friends']
    p=np.array(o['pos'])
    cands=[]
    for zsign in (1,-1):
        R=np.zeros((3,3));R[0,:]=B[0];R[1,:]=B[1];R[2,2]=zsign
        pabs=np.linalg.solve(R,p)
        dists=[(round(np.linalg.norm(pabs-np.array(f['p']))/1000,2),f['name']) for f in fr]
        cands.append((zsign,min(dists)))
    print('t',t,'ft',round(o['ft'],1),'speed',round(o['speed']),'cands',cands)
