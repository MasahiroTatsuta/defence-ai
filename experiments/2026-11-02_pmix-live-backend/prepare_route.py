from restart_policy import accounted_paths,accounted_bookings
"""初回独立gate・全原票精算後に経路2群の起動票を固定する。"""
import ast,hashlib,json,re,sys,time
from datetime import datetime,timezone
from common import HERE,ROOT,OWNER,read,save,sha,verified_tls
from platform_api import live_slots,query
from transport import API,get,token
sys.path.insert(0,str(ROOT));from kaggle_nb.gpu_reservation import booking_lock,collect,ReservationError
SRC=ROOT/'experiments/2026-11-02_pmix-gpu2-release'
ROLES=('Pmix-route0','Pmix-route4');FUTURE_SECONDS=27560
def digest(b):return hashlib.sha256(b).hexdigest()
def build():
 with booking_lock(HERE):
  base_path=HERE/'release.json';pair_path=SRC/'paired_gate.json';settle_path=HERE/'independent_verification.json';initial_plan=SRC/'paired_gate_plan.json'
  if not all(x.is_file() for x in (base_path,pair_path,settle_path,initial_plan,HERE/'quota_initial.json',HERE/'quota_final.json')):raise ReservationError('initial release/gate/settlement missing')
  if any(x.exists() for x in (HERE/'route_release.json',HERE/'route_pair_plan.json',HERE/'route_pair_reservation.json',SRC/'all_gate_plan.json')):raise ReservationError('route release/plan already exists')
  base=read(base_path);pair=read(pair_path);settled=read(settle_path);previous=read(initial_plan)
  if base.get('schema')!='pmix-release-v1' or base.get('launch_ready') is not True or pair.get('status')!='paired_independently_verified' or pair.get('route_may_be_considered') is not True or settled.get('status')!='all_submitted_versions_all_originals_independently_verified' or settled.get('paired_gate_sha256')!=sha(pair_path) or base.get('gate_plan_sha256_by_stage',{}).get('paired')!=sha(initial_plan):raise ReservationError('initial gate/settlement binding differs')
  ledger=collect([HERE],read(HERE/'quota_initial.json'),OWNER)
  if not ledger['bookings'] or any(x['state']!='settled' for x in accounted_bookings(ledger,HERE)):raise ReservationError('prior versions not all settled')
  verified_tls();credential=token();snap=HERE/('route_release_preflight_'+str(time.time_ns()));snap.mkdir(exist_ok=False)
  rows,active=live_slots(credential,snap)
  for item in active:
   m=get(API+'/kernels/pull?'+query(item['ref'].split('/')[-1]),credential)['metadata']
   if type(m.get('enableGpu')) is not bool or m['enableGpu']:raise ReservationError('active or unidentified GPU in route preflight')
  for input_ref,version in base['input_versions'].items():
   slug=input_ref.split('/')[-1];m=get(API+'/kernels/pull?'+query(slug),credential)['metadata'];s=get(API+'/kernels/status?'+query(slug),credential)
   if m.get('ref')!=input_ref or m.get('currentVersionNumber')!=version or s.get('status')!='complete':raise ReservationError('route Input changed')
  numbers=[int(m.group(1)) for row in rows if (m:=re.fullmatch(re.escape(OWNER)+r'/defence-ai(\d+)',row['ref']))]
  numbers += [int(m.group(1)) for q in (HERE/'runs').glob('*/job01/execution.json') if (m:=re.fullmatch(r'defence-ai(\d+)',read(q)['slug']))]
  if not numbers:raise ReservationError('cannot allocate route slugs')
  binding=read(SRC/'source497_template_binding_v4.json');ref=read(SRC/'source_input_reference.json');stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');folder=HERE/'prepared_route'/stamp
  if ref['archive']['sha256']!=base.get('source_archive_sha256') or binding.get('source_archive_sha256')!=ref['archive']['sha256'] or pair.get('source_archive_sha256')!=ref['archive']['sha256']:raise ReservationError('route Source binding differs')
  initial_pair_plan=HERE/'initial_pair_plan.json'
  if sha(initial_pair_plan)!=base.get('initial_pair_plan_sha256'):raise ReservationError('initial plan changed')
  first_job=read(initial_pair_plan)['jobs']['Ctrain'];first=HERE/first_job['prepared']
  if sha(first/'spec.json')!=first_job['sha256']['spec.json']:raise ReservationError('initial input spec changed')
  first_spec=read(first/'spec.json');dataset=first_spec['dataset_input'];image=first_spec['gpu_image'];inputs=base['kernel_inputs']
  if dataset not in base['dataset_versions']:raise ReservationError('route dataset not in initial release')
  plan={'schema':'pmix-route-pair-v1','jobs':{}}
  allplan=dict(previous);allplan['jobs']=dict(previous['jobs']);allplan['paired_gate_sha256']=sha(pair_path)
  nbsha={};reqsha={}
  for i,role in enumerate(ROLES,1):
   slug='defence-ai'+str(max(numbers)+i);label=role.replace('-','_');run_name='pmix_'+label+'_'+stamp;template=SRC/f'notebook_{role}_source497_v4.ipynb';doc=read(template)
   if sha(template)!=binding['notebook_sha256_by_role'][role]:raise ReservationError('route template changed')
   first_cell=doc['cells'][0]['source'];guard="raise RuntimeError('UNBOUND TEMPLATE: approval, Input version, budget and monitoring are not connected')\n";old="SPEC['run_name']='pmix_"+label+"_TEMPLATE'"
   if not first_cell.startswith(guard) or first_cell.count(old)!=1:raise ReservationError('route guard/name differs')
   doc['cells'][0]['source']=first_cell[len(guard):].replace(old,"SPEC['run_name']="+repr(run_name)+"\nSPEC['launch_authorized']=True")
   for c in doc['cells']:
    c['source']=c['source'].replace('UNBOUND TEMPLATE: per-job host reservation and approval unavailable','launch approval missing').replace('UNBOUND TEMPLATE: recovery and independent gate unavailable','launch approval missing');ast.parse(c['source'],feature_version=(3,10))
   if 'UNBOUND TEMPLATE' in json.dumps(doc) or 'PREVIEW ONLY' in json.dumps(doc):raise ReservationError('unbound route code remains')
   p=folder/role;(p/'job01').mkdir(parents=True,exist_ok=False);save(p/'notebook.ipynb',doc)
   spec={'kind':'smoke','role':role,'gpu_image':image,'dataset_input':dataset,'run_name':run_name,'lease_seconds':2300,'source_archive_sha256':ref['archive']['sha256'],'approval_sha256':base['approval_sha256'],'budget_sha256':base['budget_sha256'],'seed_binding_sha256':base['seed_sha256'],'paired_gate_sha256':sha(pair_path),'initial_settlement_sha256':sha(settle_path)};save(p/'spec.json',spec)
   cells=[digest(''.join(c['source']).encode()) for c in doc['cells']]
   e={'kind':'smoke','role':role,'slug':slug,'version':1,'lease_seconds':2300,'all_raw_cap_bytes':128*1024**2,'notebook_sha256':sha(p/'notebook.ipynb'),'spec_sha256':sha(p/'spec.json'),'cell_sha256':cells,'kernel_inputs':inputs};save(p/'job01/execution.json',e)
   request={'id':0,'slug':OWNER+'/'+slug,'newTitle':slug,'text':json.dumps(doc,ensure_ascii=False),'language':'python','kernelType':'notebook','isPrivate':True,'enableGpu':True,'enableTpu':False,'enableInternet':True,'machineShape':'NvidiaTeslaT4','datasetDataSources':[dataset],'kernelDataSources':inputs,'competitionDataSources':[],'modelDataSources':[],'sessionTimeoutSeconds':2300,'dockerImage':image,'dockerImagePinningType':'original'};save(p/'job01/request.json',request)
   audit={'kernel_ref':OWNER+'/'+slug,'version':1,'docker_image':image,'kernel_inputs':inputs,'dataset_inputs':[dataset],'internet':True,'cell_sha256':cells,'source_receipt':'files/'+run_name+'/source_receipt.json','source_archive_sha256':ref['archive']['sha256'],'source_manifest_sha256':ref['manifest_sha256']};save(p/'audit_spec.json',audit)
   names=('notebook.ipynb','spec.json','audit_spec.json','job01/execution.json','job01/request.json');plan['jobs'][role]={'prepared':str(p.relative_to(HERE)),'sha256':{n:sha(p/n) for n in names}}
   allplan['jobs'][role]={'attempt':'route_'+slug,'audit_spec_sha256':sha(p/'audit_spec.json'),'execution_sha256':sha(p/'job01/execution.json'),'output_relative':'files/'+run_name}
   nbsha[role]=sha(p/'notebook.ipynb');canonical={k:v for k,v in request.items() if k not in ('slug','newTitle')};reqsha[role]=digest(json.dumps(canonical,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
  save(HERE/'route_pair_plan.json',plan);save(SRC/'all_gate_plan.json',allplan)
  release={'schema':'pmix-route-release-v1','launch_ready':True,'initial_release_sha256':sha(base_path),'paired_gate_sha256':sha(pair_path),'initial_settlement_sha256':sha(settle_path),'route_pair_plan_sha256':sha(HERE/'route_pair_plan.json'),'all_gate_plan_sha256':sha(SRC/'all_gate_plan.json'),'source_archive_sha256':ref['archive']['sha256'],'notebook_sha256_by_role':nbsha,'request_template_sha256_by_role':reqsha,'future_gpu_seconds':FUTURE_SECONDS}
  save(HERE/'route_release.json',release)
  return {'status':'route_release_frozen','slugs':[read(folder/r/'job01/execution.json')['slug'] for r in ROLES]}
if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False))
