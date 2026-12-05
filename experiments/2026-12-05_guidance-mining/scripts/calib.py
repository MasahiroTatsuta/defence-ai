import json,sys,glob,collections
sys.path.insert(0,'/private/tmp/claude-501/s/948434886420/scratchpad/guid')
from missiles import load,observe,tracks
root=sys.argv[1]
lastd=[];diffs=collections.Counter();endinfo=[]
for d in sorted(glob.glob(root+'/**/matches/*',recursive=True)):
    if not glob.glob(d+'/calls.jsonl.xz'):continue
    legal,calls=load(d);by_t=observe(legal,calls);end_t=max(by_t);ms=tracks(by_t)
    vr=json.load(open(glob.glob(d+'/0/validation_results.json')[0]));det=vr['details']['0']
    team=legal[0]['team'];off=det['diagnostics']['hit_counts'][team]
    gone=[m for m in ms if m['obs'][-1]['t']+3<=end_t+1e-6];alive=[m for m in ms if m['obs'][-1]['t']+3>end_t+1e-6]
    for m in gone:
        o=m['obs'];last=o[-1]
        cl=(o[-2]['dist']-last['dist']) if len(o)>1 and o[-2]['dist'] is not None and last['dist'] is not None else None
        lastd.append((round(last['dist']/1000,1) if last['dist'] is not None else None, round(last['speed']), last['mode'], round(last['ft']), None if cl is None else round(cl/1000,1)))
    endinfo.append((team,off,len(gone),len(alive),det['endReason'],det['finishedTime'],end_t,[ (round(m['obs'][-1]['dist']/1000,1) if m['obs'][-1]['dist'] else None, m['obs'][-1]['mode']) for m in alive]))
lastd.sort(key=lambda x:(x[0] is None, x[0] or 0))
print('disappeared before end: (last dist km, speed, mode, flight s, closing km/3s)')
for x in lastd[:120]:print(x)
print('...')
import statistics
print('end info sample');[print(e) for e in endinfo[:20]]
