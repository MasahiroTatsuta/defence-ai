import json,sys,glob,math
import numpy as np
sys.path.insert(0,'/private/tmp/claude-501/s/948434886420/scratchpad/guid')
from missiles import load,observe,tracks
for d in sorted(glob.glob(sys.argv[1]+'/**/matches/*',recursive=True))[:3]:
    legal,calls=load(d);by_t=observe(legal,calls);ms=tracks(by_t)
    print(d.split('/')[-1], legal[0]['team'])
    for m in ms[:4]:
        o=m['obs'][0];t=o['t'];fr=by_t[t]['rows'][0]['input']['friends']
        p=np.array(o['pos'])
        best=min(fr,key=lambda f:np.linalg.norm(np.array(f['p'][:2])-p[:2]))
        print('  t',t,'ft',round(o['ft'],1),'msl',np.round(p/1000,1),'nearest friend p',np.round(np.array(best['p'])/1000,1),'diff',np.round((p-np.array(best['p']))/1000,1))
