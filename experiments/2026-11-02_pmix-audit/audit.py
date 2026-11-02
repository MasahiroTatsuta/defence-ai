import csv,gzip,hashlib,json,subprocess,zipfile
from pathlib import Path
R=Path(__file__).resolve().parents[2]; H=Path(__file__).resolve().parent
ranges={'smoke':[27810000,27810003],'training':[27812000,27814047],'resource':[27820000,27820009],'exploration':[27821000,27821019],'confirmation':[27822000,27822044],'zip':[27823000,27823006],'replay':[27824000,27824001]}
proposed={x for a,b in ranges.values() for x in range(a,b+1)}
assert len(proposed)==sum(b-a+1 for a,b in ranges.values())
known=set(); intervals=[];pins={};errors=[]
def visit(v):
 if isinstance(v,dict):
  if type(v.get('seed')) is int and type(v.get('max_issued')) is int and v['max_issued']>0:intervals.append((v['seed'],v['seed']+v['max_issued']-1))
  if type(v.get('scenario_seed_first')) is int and type(v.get('scenario_seed_last')) is int:intervals.append((v['scenario_seed_first'],v['scenario_seed_last']))
  for k in ('training_ranges','known_training_ranges'):
   for q in v.get(k,[]):
    if isinstance(q,list) and len(q)==2 and all(type(x) is int for x in q):intervals.append(tuple(q))
  for x in v.values():visit(x)
 elif isinstance(v,list):
  for x in v:visit(x)
 elif type(v) is int and 1000000<=v<=100000000:known.add(v)
def sha(b):return hashlib.sha256(b).hexdigest()
cmd=['rg','--files','--hidden','experiments']
for n in ('config.json','cards.json','cards.csv','metrics.json','*spec*.json','*plan*.json','*seed*.json','campaign.json','preparation.json','job.json'):cmd+=['-g',n]
paths=subprocess.check_output(cmd,cwd=R,text=True).splitlines()
for name in sorted(paths):
 p=R/name
 if H in p.parents:continue
 try:
  b=p.read_bytes();pins[name]=sha(b)
  if p.suffix=='.csv':
   for row in csv.DictReader(b.decode().splitlines()):
    if row.get('seed'):known.add(int(row['seed']))
  else:visit(json.loads(b))
 except Exception as e:errors.append([name,str(e)])
for p in sorted((R/'experiments').glob('*/bundles/*.zip')):
 try:
  pins[str(p.relative_to(R))]=sha(p.read_bytes())
  with zipfile.ZipFile(p) as z:
   for n in z.namelist():
    if n.endswith('.json'):visit(json.loads(z.read(n)))
 except Exception as e:errors.append([str(p.relative_to(R)),str(e)])
collision=sorted(x for x in proposed if x in known or any(a<=x<=b for a,b in intervals))
report={'status':'passed' if not collision and not errors else 'incomplete_or_collision','candidate_ranges':ranges,'candidate_count':len(proposed),'collision':collision,'errors':errors,'known_integer_count':len(known),'known_ranges':sorted(set(intervals)),'input_sha256':pins,'scope':'listed config/card/seed/plan/campaign JSON and bundle ZIP JSON; not unlisted logs or unknown C++ RNG','unknown_history_disjoint_not_proven':True}
with gzip.GzipFile(str(H/'seed_audit.json.gz'),'wb',mtime=0) as f:f.write(json.dumps(report,separators=(',',':')).encode())
print(json.dumps({k:v for k,v in report.items() if k not in ('input_sha256','known_ranges')},ensure_ascii=False))
