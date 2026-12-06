"""記録済みの設定seedをJSON/CSV/Python/Notebook/ZIPまで検査。乱数配列はseedと扱わない。"""
import ast,csv,gzip,hashlib,io,json,re,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp

DESIGN=HERE
SCOPES=('experiments','kaggle_nb','tests','checkpoints','submissions','zip_data')
DECLARATIONS={'pd_seed_candidates.json'}

def configured(value,emit,context=''):
 if isinstance(value,dict):
  for key,x in value.items():
   k=str(key).lower()
   if 'seed' in k and not any(w in k for w in ('sha','rng','hash')):
    if type(x) is int:emit(x,x,context+'/'+key)
    if isinstance(x,list):
     for y in x:
      if type(y) is int:emit(y,y,context+'/'+key)
   configured(x,emit,context+'/'+str(key))
  if type(value.get('seed')) is int and type(value.get('max_issued')) is int:
   emit(value['seed'],value['seed']+value['max_issued']-1,context+'/issued')
  for first,last in [('scenario_seed_first','scenario_seed_last'),('seed_first','seed_last'),('base_seed','last_seed')]:
   if type(value.get(first)) is int and type(value.get(last)) is int:emit(value[first],value[last],context+'/range')
  for key in ('training_ranges','known_training_ranges','reserved_ranges','expected_ranges','ranges','proposed'):
   ranges=value.get(key)
   if isinstance(ranges,dict) and (key!='ranges' or 'seed' in context.lower()):
    for k,v in ranges.items():
     if isinstance(v,list) and v and all(type(n) is int for n in v):
      if len(v)==2:emit(min(v),max(v),context+'/'+key+'/'+k)
      else:
       for n in v:emit(n,n,context+'/'+key+'/'+k)
   if key in ('training_ranges','known_training_ranges') and isinstance(ranges,list):
    for v in ranges:
     if isinstance(v,list) and len(v)==2 and all(type(n) is int for n in v):emit(v[0],v[1],context+'/'+key)
 elif isinstance(value,list):
  for i,x in enumerate(value):configured(x,emit,context+'/'+str(i))

def literal(node):
 try:return ast.literal_eval(node)
 except (ValueError,TypeError):
  if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in ('list','tuple') and len(node.args)==1:return literal(node.args[0])
  if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='range':
   a=[literal(n) for n in node.args]
   if all(type(n) is int for n in a):
    r=range(*a)
    return r
  if isinstance(node,ast.Dict):return {literal(k):literal(v) for k,v in zip(node.keys,node.values) if k is not None}
  if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='dict' and not node.args:
   return {k.arg:literal(k.value) for k in node.keywords if k.arg}
  raise ValueError('dynamic seed expression')

def python_seeds(source,emit):
 # 旧版の未完ソースも原本として保持。parse不能でも設定seedのリテラルを拾う。
 try:tree=ast.parse(source)
 except (SyntaxError,ValueError):
  for m in re.finditer(r'''["']?\b\w*seed\w*["']?\s*[:=]\s*(\d+)''',source,re.I):emit(int(m[1]),int(m[1]),'syntax-fallback')
  return
 for n in ast.walk(tree):
  pairs=[]
  if isinstance(n,ast.Assign):pairs=[(t.id,n.value) for t in n.targets if isinstance(t,ast.Name)]
  elif isinstance(n,ast.AnnAssign) and isinstance(n.target,ast.Name):pairs=[(n.target.id,n.value)]
  elif isinstance(n,ast.Call):
   pairs=[(k.arg,k.value) for k in n.keywords if k.arg]
   f=n.func.id if isinstance(n.func,ast.Name) else n.func.attr if isinstance(n.func,ast.Attribute) else ''
   if f in ('seed','manual_seed') and n.args:pairs.append(('seed',n.args[0]))
  elif isinstance(n,ast.Dict):
   pairs=[(k.value,v) for k,v in zip(n.keys,n.values) if isinstance(k,ast.Constant) and isinstance(k.value,str)]
  for k,v in pairs:
   if 'seed' not in k.lower() or any(s in k.lower() for s in ('hash','sha','rng')):continue
   try:x=literal(v)
   except (ValueError,TypeError,KeyError,IndexError):continue
   if type(x) is int:emit(x,x,'line:'+str(n.lineno))
   elif isinstance(x,(dict,list,tuple,range)):
    def numbers(v):
     if type(v) is int:emit(v,v,'line:'+str(n.lineno))
     elif isinstance(v,dict):
      for y in v.values():numbers(y)
     elif isinstance(v,range):
      if v:emit(min(v[0],v[-1]),max(v[0],v[-1]),'line-range:'+str(n.lineno))
     elif isinstance(v,(list,tuple)):
      for y in v:numbers(y)
    numbers(x)
    if isinstance(x,(list,tuple)) and len(x)==2 and all(type(a) is int for a in x):emit(x[0],x[1],'line-range:'+str(n.lineno))

def audit():
 seeds=read(DESIGN/'pd_seed_candidates.json')['ranges'];proposed={s for xs in seeds.values() for s in xs}
 pins={};members={};collisions=[];intervals=set();errors=[];counts=dict(json=0,csv=0,python=0,notebook=0,zip=0,gzip_json=0)
 def parse(data,name,authorized=False):
  def emit(a,b,where):
   if a>b:raise ValueError('reversed recorded seed range')
   intervals.add((a,b))
   hits=sorted(s for s in proposed if a<=s<=b)
   if hits and not authorized:collisions.append(dict(file=name,location=where,seeds=hits))
  try:
   if name.endswith(('.json','.json.gz')):
    counts['json']+=1
    if b'seed' in data.lower():
     if name in {f'zip_data/simulator_dist_{version}.zip!simulator/doc/src/format/SimulationManager_config.json' for version in ('v1.1.0','v1.2.0')}:
      lines=[line.strip() for line in data.decode().splitlines() if 'seed' in line.lower()]
      assert len(lines)==1 and re.fullmatch(r'"seed": int,\s*//.*',lines[0])
     else:configured(json.loads(data),emit,'seed-record' if 'seed' in name.lower() else '')
   elif name.endswith('.csv'):
    counts['csv']+=1
    text=data.decode('utf-8-sig');reader=csv.DictReader(io.StringIO(text))
    if reader.fieldnames and any('seed' in k.lower() for k in reader.fieldnames):
     for row in reader:
      for k,v in row.items():
       if k and 'seed' in k.lower() and v and re.fullmatch(r'-?\d+',v):emit(int(v),int(v),'csv/'+k)
   elif name.endswith('.py'):
    counts['python']+=1
    if b'seed' in data.lower():python_seeds(data.decode('utf-8-sig'),emit)
   elif name.endswith('.ipynb'):
    counts['notebook']+=1
    nb=json.loads(data)
    for c in nb.get('cells',[]):
     if c.get('cell_type')=='code':
      s=c.get('source','');s=''.join(s) if isinstance(s,list) else s
      if 'seed' in s.lower():python_seeds(s,emit)
  except (ValueError,TypeError,UnicodeError,csv.Error,RecursionError) as exc:errors.append(dict(file=name,error=type(exc).__name__))
 for scope in SCOPES:
  for path in sorted((ROOT/scope).rglob('*')):
   if not path.is_file() or '__pycache__' in path.parts or HERE in path.parents:continue
   name=str(path.relative_to(ROOT));authorized=path.parent==DESIGN and path.name in DECLARATIONS
   if path.suffix not in ('.json','.csv','.py','.ipynb','.zip') and not path.name.endswith('.json.gz'):continue
   if path.suffix=='.zip':
    pins[name]=sha(path);counts['zip']+=1
    with zipfile.ZipFile(path) as z:
     assert len(z.namelist())==len(set(z.namelist())),name
     for n in z.namelist():
      if n.endswith(('.json','.csv','.py','.ipynb')) and not n.endswith('/'):
       data=z.read(n);members[name+'!'+n]=hashlib.sha256(data).hexdigest();parse(data,name+'!'+n)
   else:
    data=path.read_bytes();pins[name]=hashlib.sha256(data).hexdigest()
    if path.name.endswith('.json.gz'):data=gzip.decompress(data);counts['gzip_json']+=1
    parse(data,name,authorized)
  print('seed audit scope complete:',scope,flush=True)
 report=dict(status='passed' if not collisions and not errors else 'failed',at=stamp(),proposed=seeds,counts=counts,source_files_sha256=pins,archive_members_sha256=members,known_seed_ranges=sorted(intervals),collision=collisions,errors=errors,
  intentional_design_declarations={str((DESIGN/n).relative_to(ROOT)):sha(DESIGN/n) for n in sorted(DECLARATIONS)},
  scope='all retained configured seeds in JSON/CSV/Python/Notebook and ZIP members; gzip JSON included; stream RNG arrays are not seed declarations',
  excluded=['binary model weights','runtime dependency tar archives','JSONL observation/action/event streams without configured seed fields'],
  unrecorded_CPP_RNG_nonoverlap_not_guaranteed=True,notebook_dynamic_seed_expressions_resolved_by_saved_cards_and_specs=True)
 dest=HERE/'pd_seed_audit.json.gz'
 assert not dest.exists(),'audit original is immutable'
 dest.write_bytes(gzip.compress(json.dumps(report,separators=(',',':')).encode(),mtime=0))
 save(HERE/'pd_seed_audit_summary.json',{k:v for k,v in report.items() if k not in ('source_files_sha256','archive_members_sha256','known_seed_ranges') }|dict(files=len(pins),archive_members=len(members),audit_sha256=sha(dest)))
 assert report['status']=='passed',dict(collisions=collisions[:10],errors=errors[:10])
 reservation=HERE/'pd_seed_binding.json'
 assert not reservation.exists()
 save(reservation,dict(status='audited_reserved',at=stamp(),design_seed_sha256=sha(DESIGN/'pd_seed_candidates.json'),audit_sha256=sha(dest),reserved_ranges=seeds,reuse='PD2 PDL only (experiments/2026-12-06_pd2-design/design.md; same layout as experiments/2026-12-06_pd-design/design.md section 3): exploration and confirmation s_u (one seed per unit, shared by both arms, five opponents, the direct match and both colors), actual ZIP7',prior_seed_ledgers_unchanged=True))
 print(dict(status='reserved',seeds=len(proposed),files=len(pins),members=len(members)),flush=True)

if __name__=='__main__':audit()
