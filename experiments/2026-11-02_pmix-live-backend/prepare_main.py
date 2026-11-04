"""全4群の独立検査・精算から、3h×2群の正式起動票を作る。"""
import ast,hashlib,json,re,sys,time
from datetime import datetime,timezone
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from restart_policy import accounted_bookings
from platform_api import live_slots,query
from transport import API,get,token
sys.path.insert(0,str(ROOT))
from kaggle_nb.gpu_reservation import booking_lock,collect,ReservationError
SRC=ROOT/'experiments/2026-11-02_pmix-gpu2-release'
ROLES=('Ctrain','Pmix')
def digest(b):return hashlib.sha256(b).hexdigest()
def build():
 import settle_route
 sys.path.insert(0,str(SRC));from build_main_input_binding import build as bind
 settle_route.settle();bind()
 with booking_lock(HERE):
  for p in (HERE/'main_release.json',HERE/'main_pair_plan.json',SRC/'main_gate_plan.json',HERE/'main_pair_reservation.json'):
   if p.exists():raise ReservationError('main release/plan already exists')
  base=read(HERE/'release.json');route=read(SRC/'all_routes_gate.json');binding=read(SRC/'main_input_binding.json');candidate=read(SRC/'main_template_candidate.json')
  ledger=collect([HERE],read(HERE/'quota_initial.json'),OWNER)
  if any(x['state']!='settled' for x in accounted_bookings(ledger,HERE)):raise ReservationError('prior versions not settled')
  if route.get('status')!='all_routes_independently_verified' or candidate.get('status')!='guarded_not_launch_authorized' or candidate.get('source_archive_sha256')!=base['source_archive_sha256'] or binding.get('all_routes_gate_sha256')!=sha(SRC/'all_routes_gate.json'):raise ReservationError('main candidate or prior gate differs')
  verified_tls();credential=token();snap=HERE/('main_release_preflight_'+str(time.time_ns()));snap.mkdir()
  rows,active=live_slots(credential,snap)
  for item in active:
   if item.get('unknown_hardware'):raise ReservationError('unidentified live hardware')
   m=get(API+'/kernels/pull?'+query(item['ref'].split('/')[-1]),credential)['metadata']
   if m.get('enableGpu') is not False:raise ReservationError('GPU slots not free')
  inputs=list(dict.fromkeys(base['kernel_inputs']+[binding['roles'][r]['kernel_ref'] for r in ('Ctrain','Pmix','Pmix-route0','Pmix-route4')]))
  versions=dict(base['input_versions']);versions.update({x['kernel_ref']:x['version'] for x in binding['roles'].values()})
  for ref,v in versions.items():
   m=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential)['metadata'];st=get(API+'/kernels/status?'+query(ref.split('/')[-1]),credential)
   if m.get('ref')!=ref or m.get('currentVersionNumber')!=v or m.get('isPrivate') is not True or st.get('status')!='complete':raise ReservationError('main Input version/private/status differs')
  initial=read(HERE/'initial_pair_plan.json')['jobs']['Ctrain'];specpath=HERE/initial['prepared']/'spec.json'
  if sha(specpath)!=initial['sha256']['spec.json']:raise ReservationError('initial input spec changed')
  first=read(specpath);dataset=first['dataset_input'];image=first['gpu_image']
  numbers=[int(m.group(1)) for x in rows if (m:=re.fullmatch(re.escape(OWNER)+r'/defence-ai(\d+)',x['ref']))]
  numbers += [int(m.group(1)) for q in (HERE/'runs').glob('*/job01/execution.json') if (m:=re.fullmatch(r'defence-ai(\d+)',read(q)['slug']))]
  if not numbers:raise ReservationError('cannot allocate main slug')
  timestamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');folder=HERE/'prepared_main'/timestamp
  plan={'schema':'pmix-main-pair-v1','jobs':{}};previous=read(SRC/'all_gate_plan.json')
  gateplan={k:previous[k] for k in ('source_generation','source_lock_sha256','source_reference_sha256','source')};gateplan.update(schema='pmix-main-gate-plan-v1',jobs={})
  nbsha={};reqsha={}
  for i,role in enumerate(ROLES,1):
   template=SRC/f'notebook_{role}_main_guarded.ipynb'
   if sha(template)!=candidate['notebook_sha256_by_role'][role]:raise ReservationError('main template changed')
   doc=read(template);cell=doc['cells'][0]['source'];guard="raise RuntimeError('UNBOUND TEMPLATE: approval, Input version, budget and monitoring are not connected')\n";old="SPEC['run_name']='pmix_"+role+"_MAIN_TEMPLATE'"
   if not cell.startswith(guard) or cell.count(old)!=1:raise ReservationError('main guard/name differs')
   slug='defence-ai'+str(max(numbers)+i);run_name='pmix_'+role+'_main_'+timestamp
   cell=cell[len(guard):].replace(old,"SPEC['run_name']="+repr(run_name)+"\nSPEC['launch_authorized']=True\nSPEC['main_input_binding']="+repr(binding))
   doc['cells'][0]['source']=cell
   for c in doc['cells']:
    c['source']=c['source'].replace('UNBOUND TEMPLATE: main reservation and all-route gate unavailable','main launch approval missing').replace('UNBOUND TEMPLATE: main recovery and independent gate unavailable','main launch approval missing');ast.parse(c['source'],feature_version=(3,10))
   if 'UNBOUND TEMPLATE' in json.dumps(doc) or 'PREVIEW ONLY' in json.dumps(doc):raise ReservationError('main still unbound')
   p=folder/role;(p/'job01').mkdir(parents=True,exist_ok=False);save(p/'notebook.ipynb',doc)
   spec={'kind':'main','role':role,'gpu_image':image,'dataset_input':dataset,'run_name':run_name,'lease_seconds':12880,'source_archive_sha256':base['source_archive_sha256'],'main_input_binding_sha256':sha(SRC/'main_input_binding.json'),'all_routes_gate_sha256':sha(SRC/'all_routes_gate.json'),'seed_binding_sha256':sha(HERE/'seed_binding.json')};save(p/'spec.json',spec)
   cells=[digest(''.join(c['source']).encode()) for c in doc['cells']]
   e={'kind':'main','role':role,'slug':slug,'version':1,'lease_seconds':12880,'all_raw_cap_bytes':512*1024**2,'notebook_sha256':sha(p/'notebook.ipynb'),'spec_sha256':sha(p/'spec.json'),'cell_sha256':cells,'kernel_inputs':inputs};save(p/'job01/execution.json',e)
   req={'id':0,'slug':OWNER+'/'+slug,'newTitle':slug,'text':json.dumps(doc,ensure_ascii=False),'language':'python','kernelType':'notebook','isPrivate':True,'enableGpu':True,'enableTpu':False,'enableInternet':True,'machineShape':'NvidiaTeslaT4','datasetDataSources':[dataset],'kernelDataSources':inputs,'competitionDataSources':[],'modelDataSources':[],'sessionTimeoutSeconds':12880,'dockerImage':image,'dockerImagePinningType':'original'};save(p/'job01/request.json',req)
   audit={'kernel_ref':OWNER+'/'+slug,'version':1,'docker_image':image,'kernel_inputs':inputs,'dataset_inputs':[dataset],'internet':True,'cell_sha256':cells,'source_receipt':'files/'+run_name+'/source_receipt.json','source_archive_sha256':base['source_archive_sha256'],'source_manifest_sha256':read(SRC/'source_input_reference.json')['manifest_sha256']};save(p/'audit_spec.json',audit)
   names=('notebook.ipynb','spec.json','audit_spec.json','job01/execution.json','job01/request.json');plan['jobs'][role]={'prepared':str(p.relative_to(HERE)),'sha256':{n:sha(p/n) for n in names}}
   gateplan['jobs'][role]={'attempt':'main_'+slug,'audit_spec_sha256':sha(p/'audit_spec.json'),'execution_sha256':sha(p/'job01/execution.json'),'output_relative':'files/'+run_name}
   nbsha[role]=sha(p/'notebook.ipynb');canonical={k:v for k,v in req.items() if k not in ('slug','newTitle')};reqsha[role]=digest(json.dumps(canonical,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
  save(HERE/'main_pair_plan.json',plan);save(SRC/'main_gate_plan.json',gateplan)
  paths={'initial_release_sha256':HERE/'release.json','route_release_sha256':HERE/'route_release.json','route_settlement_sha256':HERE/'route_independent_verification.json','all_routes_gate_sha256':SRC/'all_routes_gate.json','main_input_binding_sha256':SRC/'main_input_binding.json','main_pair_plan_sha256':HERE/'main_pair_plan.json','main_gate_plan_sha256':SRC/'main_gate_plan.json'}
  release={'schema':'pmix-main-release-v1','launch_ready':True,**{k:sha(v) for k,v in paths.items()},'source_archive_sha256':base['source_archive_sha256'],'main_template_candidate_sha256':sha(SRC/'main_template_candidate.json'),'notebook_sha256_by_role':nbsha,'request_template_sha256_by_role':reqsha,'kernel_inputs':inputs,'input_versions':versions,'dataset_versions':base['dataset_versions'],'future_gpu_seconds':1800,'user_instruction':'検証済み4群から本学習への接続・実行','prepared_utc':stamp()}
  save(HERE/'main_release.json',release)
  return {'status':'main_release_frozen','slugs':[read(folder/r/'job01/execution.json')['slug'] for r in ROLES]}
if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False))
