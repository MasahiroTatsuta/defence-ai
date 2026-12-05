import json,glob,sys,collections
import numpy as np
X=[];y=[];w=[]
for root in sys.argv[1:]:
    for f in glob.glob(root+'/**/matches/*/0/validation_results.json',recursive=True):
        vr=json.load(open(f));det=vr['details']['0'];own=vr['own'];opp='Blue' if own=='Red' else 'Red'
        h=det['diagnostics']['hit_counts'];l=det['diagnostics']['launched_missiles']
        X.append([1,h[own],h[opp],l[own],l[opp]]);y.append(det['scores'][own]);w.append(vr['win'])
X=np.array(X,float);y=np.array(y);w=np.array(w,float)
b,res,_,_=np.linalg.lstsq(X,y,rcond=None)
e=y-X@b;s2=e@e/(len(y)-X.shape[1]);cov=s2*np.linalg.inv(X.T@X);se=np.sqrt(np.diag(cov))
print('n',len(y),'score ~ 1 + own hits + opp hits + own launched + opp launched')
for n,bi,si in zip(['const','own_hits','opp_hits','own_launched','opp_launched'],b,se):print(f'  {n}: {bi:+.4f} (SE {si:.4f})')
bw,_,_,_=np.linalg.lstsq(X,w,rcond=None);print('win ~ same: own_hits',round(bw[1],4),'opp_hits',round(bw[2],4))
print('mean own hits',X[:,1].mean().round(2),'mean score',y.mean().round(3))
