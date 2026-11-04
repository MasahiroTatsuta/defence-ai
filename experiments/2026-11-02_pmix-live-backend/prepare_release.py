"""旧Source全回収後に初回2群・独立gateの起動票を固定する。

未解決の旧版がある間はAPIアクセスや起動票作成を行わない。
"""
import ast,hashlib,json,re,sys,time
from datetime import datetime,timezone
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,verified_tls
from initial_pair import check_older_originals,FUTURE_SECONDS,ROLES
from platform_api import live_slots,query,listing
from transport import API,get,token
sys.path.insert(0,str(ROOT))
from kaggle_nb.gpu_reservation import booking_lock,ReservationError
SRC=ROOT/'experiments/2026-11-02_pmix-gpu2-release'

def _hash(b):return hashlib.sha256(b).hexdigest()
def build():
 with booking_lock(HERE):
  for name in ('approval.json','budget.json','seed_binding.json','source_gate.json'):
   if not (HERE/name).is_file():raise ReservationError('approval/budget/seed/aggregate Source missing')
  check_older_originals()
  if any(p.exists() for p in (HERE/'release.json',HERE/'initial_pair_plan.json',SRC/'paired_gate_plan.json',HERE/'initial_pair_reservation.json')):raise ReservationError('release/plan/reservation already exists')
  a=read(HERE/'approval.json');b=read(HERE/'budget.json');seed=read(HERE/'seed_binding.json');gate=read(HERE/'source_gate.json');binding=read(SRC/'source497_template_binding_v4.json');ref=read(SRC/'source_input_reference.json')
  if a.get('approved') is not True or a.get('cap_seconds')!=79200 or b.get('approved') is not True or b.get('approval_sha256')!=sha(HERE/'approval.json') or b.get('retention_cap_bytes')!=16*1024**3 or b.get('total_reserved_bytes',0)<17022303870 or b['total_reserved_bytes']>b['retention_cap_bytes']:raise ReservationError('approval or full retention budget differs')
  if seed.get('status')!='audited_reserved' or seed.get('source_archive_sha256')!=ref['archive']['sha256'] or gate.get('status')!='all_source_api_outputs_verified' or gate.get('kernel_ref')!=OWNER+'/defence-ai497' or gate.get('source_archive_sha256')!=ref['archive']['sha256'] or sha(HERE/'source_gate.json')!=binding['source_gate_sha256']:raise ReservationError('seed/Source binding differs')
  # 版・空き枠はこの時点でも調べ、POST直前にもinitial_pair側で再確認する。
  verified_tls();credential=token();snap=HERE/('release_preflight_'+str(time.time_ns()));snap.mkdir(exist_ok=False)
  rows,active=live_slots(credential,snap)
  for item in active:
   active_meta=get(API+'/kernels/pull?'+query(item['ref'].split('/')[-1]),credential)['metadata']
   if type(active_meta.get('enableGpu')) is not bool or active_meta['enableGpu']:raise ReservationError('active or unidentified GPU in release preflight')
  candidate=read(SRC/'initial_pair_candidate_v2.json');inputs=candidate['kernel_inputs_candidate'];dataset=candidate['dataset_input_candidate'];image=candidate['gpu_image_candidate']
  versions={}
  for input_ref in inputs:
   slug=input_ref.split('/')[-1];m=get(API+'/kernels/pull?'+query(slug),credential)['metadata'];status=get(API+'/kernels/status?'+query(slug),credential)
   if m.get('ref')!=input_ref or m.get('currentVersionNumber')!=1 or m.get('isPrivate') is not True or status.get('status')!='complete':raise ReservationError('Input changed or incomplete')
   versions[input_ref]=1
  data=listing('datasets',credential,snap);matches=[x for x in data if x.get('ref')==dataset]
  if len(matches)!=1 or matches[0].get('currentVersionNumber')!=1 or matches[0].get('isPrivate') is not True:raise ReservationError('dataset version/private differs')
  ready=get(API+'/datasets/status/'+dataset,credential)
  if (ready if isinstance(ready,str) else ready.get('status'))!='ready':raise ReservationError('dataset not ready')
  quota=get(API+'/kernels/quota',credential)
  if not (HERE/'quota_initial.json').exists():save(HERE/'quota_initial.json',quota)
  elif read(HERE/'quota_initial.json').get('quotaRefreshTime')!=quota.get('quotaRefreshTime'):raise ReservationError('quota epoch changed')
  numbers=[int(m.group(1)) for row in rows if (m:=re.fullmatch(re.escape(OWNER)+r'/defence-ai(\d+)',row['ref']))]
  numbers += [int(m.group(1)) for q in (HERE/'runs').glob('*/job01/execution.json') if (m:=re.fullmatch(r'defence-ai(\d+)',read(q)['slug']))]
  if not numbers:raise ReservationError('cannot allocate initial slugs')
  base=max(numbers);stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');folder=HERE/'prepared_pair'/stamp
  plan={'schema':'pmix-initial-pair-v1','jobs':{}}
  source_attempt=HERE/'runs/source_input_defence-ai497';source_e=source_attempt/'job01/execution.json';source_audit=source_attempt/'audit_spec.json'
  gateplan={'schema':'pmix-staged-gate-plan-v1','source_generation':'source497_v4','source_lock_sha256':sha(SRC/'source497_template_binding_v4.json'),'source_reference_sha256':sha(SRC/'source_input_reference.json'),'source':{'attempt':'source_input_defence-ai497','audit_spec_sha256':sha(source_audit),'execution_sha256':sha(source_e)},'jobs':{}}
  notebook_sha={};request_sha={}
  for i,role in enumerate(ROLES,1):
   slug='defence-ai'+str(base+i);run_name='pmix_'+role+'_'+stamp;template=SRC/f'notebook_{role}_source497_v4.ipynb';doc=read(template)
   if sha(template)!=binding['notebook_sha256_by_role'][role]:raise ReservationError('template changed')
   first=doc['cells'][0]['source'];guard="raise RuntimeError('UNBOUND TEMPLATE: approval, Input version, budget and monitoring are not connected')\n"
   old="SPEC['run_name']='pmix_"+role+"_TEMPLATE'"
   if not first.startswith(guard) or first.count(old)!=1:raise ReservationError('template guard/run name changed')
   doc['cells'][0]['source']=first[len(guard):].replace(old,"SPEC['run_name']="+repr(run_name)+"\nSPEC['launch_authorized']=True")
   for cell in doc['cells']:
    cell['source']=cell['source'].replace('UNBOUND TEMPLATE: per-job host reservation and approval unavailable','launch approval missing').replace('UNBOUND TEMPLATE: recovery and independent gate unavailable','launch approval missing')
    ast.parse(cell['source'],feature_version=(3,10))
   text=json.dumps(doc,ensure_ascii=False)
   if 'UNBOUND TEMPLATE' in text or 'PREVIEW ONLY' in text:raise ReservationError('unbound notebook code remains')
   p=folder/role;(p/'job01').mkdir(parents=True,exist_ok=False);save(p/'notebook.ipynb',doc)
   spec={'kind':'smoke','role':role,'gpu_image':image,'dataset_input':dataset,'run_name':run_name,'lease_seconds':3300,'source_archive_sha256':ref['archive']['sha256'],'source_reference_sha256':sha(SRC/'source_input_reference.json'),'approval_sha256':sha(HERE/'approval.json'),'budget_sha256':sha(HERE/'budget.json'),'seed_binding_sha256':sha(HERE/'seed_binding.json')};save(p/'spec.json',spec)
   cell_sha=[_hash(''.join(c['source']).encode()) for c in doc['cells']]
   e={'kind':'smoke','role':role,'slug':slug,'version':1,'lease_seconds':3300,'all_raw_cap_bytes':128*1024**2,'notebook_sha256':sha(p/'notebook.ipynb'),'spec_sha256':sha(p/'spec.json'),'cell_sha256':cell_sha,'kernel_inputs':inputs};save(p/'job01/execution.json',e)
   request={'id':0,'slug':OWNER+'/'+slug,'newTitle':slug,'text':json.dumps(doc,ensure_ascii=False),'language':'python','kernelType':'notebook','isPrivate':True,'enableGpu':True,'enableTpu':False,'enableInternet':True,'machineShape':'NvidiaTeslaT4','datasetDataSources':[dataset],'kernelDataSources':inputs,'competitionDataSources':[],'modelDataSources':[],'sessionTimeoutSeconds':3300,'dockerImage':image,'dockerImagePinningType':'original'};save(p/'job01/request.json',request)
   audit={'kernel_ref':OWNER+'/'+slug,'version':1,'docker_image':image,'kernel_inputs':inputs,'dataset_inputs':[dataset],'internet':True,'cell_sha256':cell_sha,'source_receipt':'files/'+run_name+'/source_receipt.json','source_archive_sha256':ref['archive']['sha256'],'source_manifest_sha256':ref['manifest_sha256']};save(p/'audit_spec.json',audit)
   names=('notebook.ipynb','spec.json','audit_spec.json','job01/execution.json','job01/request.json')
   plan['jobs'][role]={'prepared':str(p.relative_to(HERE)),'sha256':{n:sha(p/n) for n in names}}
   gateplan['jobs'][role]={'attempt':'initial_'+slug,'audit_spec_sha256':sha(p/'audit_spec.json'),'execution_sha256':sha(p/'job01/execution.json'),'output_relative':'files/'+run_name}
   notebook_sha[role]=sha(p/'notebook.ipynb');canonical={k:v for k,v in request.items() if k not in ('slug','newTitle')};request_sha[role]=_hash(json.dumps(canonical,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
  save(HERE/'initial_pair_plan.json',plan);save(SRC/'paired_gate_plan.json',gateplan)
  history=ROOT/'experiments/2026-10-29_o1-raw-cpu-plan/completion.json';verification=ROOT/'experiments/2026-10-29_o1-raw-cpu-plan/final_independent_verification.json'
  if read(history).get('gpu_total_seconds')!=39120.573 or read(history).get('final_independent_verification_sha256')!=sha(verification):raise ReservationError('historical GPU evidence differs')
  release={'schema':'pmix-release-v1','launch_ready':True,'source_generation':'source497_v4','source_archive_sha256':ref['archive']['sha256'],'source_reference_sha256':sha(SRC/'source_input_reference.json'),'input_candidate_sha256':sha(SRC/'initial_pair_candidate_v2.json'),'source_gate_sha256':sha(HERE/'source_gate.json'),'approval_sha256':sha(HERE/'approval.json'),'budget_sha256':sha(HERE/'budget.json'),'seed_sha256':sha(HERE/'seed_binding.json'),'gpu_parallel_limit':2,'device_comparison_policy':'same_t4_model_record_both_uuids','future_gpu_seconds':FUTURE_SECONDS,'initial_pair_plan_sha256':sha(HERE/'initial_pair_plan.json'),'gate_plan_sha256_by_stage':{'paired':sha(SRC/'paired_gate_plan.json')},'notebook_sha256_by_role':notebook_sha,'request_template_sha256_by_role':request_sha,'kernel_inputs':inputs,'input_versions':versions,'dataset_versions':{dataset:1},'historical_completion_sha256':sha(history),'historical_verification_sha256':sha(verification)}
  save(HERE/'release.json',release)
  return {'status':'initial_release_frozen','slugs':[read(folder/r/'job01/execution.json')['slug'] for r in ROLES]}
if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False))
