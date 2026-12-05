import json,sys,glob,collections
sys.path.insert(0,'/private/tmp/claude-501/s/948434886420/scratchpad/guid')
from missiles import load,observe,tracks
def closing(o):
    if len(o)>1 and o[-2]['dist'] is not None and o[-1]['dist'] is not None:return o[-2]['dist']-o[-1]['dist']
    return None
def near_hit(m,k_close=1.3,base=1500.0):
    o=m['obs'];last=o[-1];cl=closing(o)
    if last['dist'] is None:return False
    if cl is None:cl=last['speed']*3.0*0.8   # 1回しか見ていない弾は速さから
    return cl>300.0 and last['dist']<base+k_close*cl
root=sys.argv[1]
agree=0;n=0;diff=collections.Counter();tot=collections.Counter()
for d in sorted(glob.glob(root+'/**/matches/*',recursive=True)):
    if not glob.glob(d+'/calls.jsonl.xz'):continue
    legal,calls=load(d);by_t=observe(legal,calls);end_t=max(by_t);ms=tracks(by_t)
    vr=json.load(open(glob.glob(d+'/0/validation_results.json')[0]));det=vr['details']['0']
    team=legal[0]['team'];off=det['diagnostics']['hit_counts'][team]
    gone=[m for m in ms if m['obs'][-1]['t']+3<=end_t+1e-6];alive=[m for m in ms if m['obs'][-1]['t']+3>end_t+1e-6]
    h_gone=sum(near_hit(m) for m in gone)
    h_end=sum(near_hit(m) for m in alive)
    est=h_gone+h_end
    n+=1;agree+=(est==off);diff[est-off]+=1;tot['off']+=off;tot['est']+=est;tot['gone_hits']+=h_gone;tot['end_hits']+=h_end
print('matches',n,'exact',agree,'diff',sorted(diff.items()),dict(tot))
