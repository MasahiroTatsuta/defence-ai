"""初回2群は未承認・旧版未回収時に外部通信より前で停止する。"""
import io,json,sys,tempfile,types,urllib.error
from pathlib import Path
import initial_pair as p
from kaggle_nb.gpu_reservation import ReservationError

with tempfile.TemporaryDirectory() as d:
 p.HERE=Path(d)
 p.get=lambda *a,**k:(_ for _ in ()).throw(AssertionError('unexpected API call'))
 try:p.checked_plan();raise AssertionError('missing release accepted')
 except ReservationError:pass
 plan={'schema':'pmix-initial-pair-v1','jobs':{'Ctrain':{},'Pmix':{}}}
 p.save(p.HERE/'initial_pair_plan.json',plan)
 release={'schema':'pmix-release-v1','launch_ready':True,'source_generation':'source497_v4','initial_pair_plan_sha256':p.sha(p.HERE/'initial_pair_plan.json'),'future_gpu_seconds':p.FUTURE_SECONDS}
 for name in ('approval.json','budget.json','seed_binding.json','source_gate.json','quota_initial.json'):p.save(p.HERE/name,{})
 p.save(p.HERE/'release.json',release)
 try:p.checked_plan();raise AssertionError('missing independent gate plan accepted')
 except ReservationError:pass
 assert not list(p.HERE.glob('runs/**/post_once.lock'))
with tempfile.TemporaryDirectory() as d:
 root=Path(d);p.ROOT=root;p.HERE=root/'live';p.HERE.mkdir()
 gate=root/'experiments/2026-11-02_pmix-gpu2-release/paired_gate_plan.json';p.save(gate,{'schema':'synthetic'})
 for name in ('approval.json','budget.json','seed_binding.json','source_gate.json','quota_initial.json'):p.save(p.HERE/name,{})
 release={'schema':'pmix-release-v1','launch_ready':True,'source_generation':'source497_v4','future_gpu_seconds':p.FUTURE_SECONDS,'gate_plan_sha256_by_stage':{'paired':p.sha(gate)},'source_archive_sha256':'synthetic'}
 plan={'schema':'pmix-initial-pair-v1','jobs':{}}
 for i,role in enumerate(p.ROLES):
  attempt=p.HERE/'prepared_pair'/role;(attempt/'job01').mkdir(parents=True)
  cells=[{'source':'pass\n'} for _ in range(4)];cellhash=[p.hashlib.sha256('pass\n'.encode()).hexdigest()]*4
  slug=f'defence-ai{500+i}';req={'id':0,'slug':'masahirotatsuta/'+slug,'newTitle':slug,'isPrivate':True,'enableTpu':False,'enableInternet':True,'language':'python','kernelType':'notebook','competitionDataSources':[],'modelDataSources':[],'dockerImage':'image','sessionTimeoutSeconds':3300,'kernelDataSources':['input'],'datasetDataSources':['dataset']}
  e={'slug':slug,'role':role,'lease_seconds':3300,'version':1,'all_raw_cap_bytes':128*1024**2,'cell_sha256':cellhash}
  audit={'kernel_ref':req['slug'],'version':1,'docker_image':'image','kernel_inputs':['input'],'dataset_inputs':['dataset'],'internet':True,'source_archive_sha256':'synthetic','cell_sha256':cellhash}
  for name,value in (('notebook.ipynb',{'cells':cells}),('spec.json',{'gpu_image':'image'}),('audit_spec.json',audit),('job01/execution.json',e),('job01/request.json',req)):p.save(attempt/name,value)
  paths=('notebook.ipynb','spec.json','audit_spec.json','job01/execution.json','job01/request.json')
  plan['jobs'][role]={'prepared':str(attempt.relative_to(p.HERE)),'sha256':{name:p.sha(attempt/name) for name in paths}}
 p.save(p.HERE/'initial_pair_plan.json',plan);release['initial_pair_plan_sha256']=p.sha(p.HERE/'initial_pair_plan.json');p.save(p.HERE/'release.json',release)
 p.release_check=lambda a,initial:(release,{}, {'total_reserved_bytes':17022303870},p.read(a/'job01/execution.json'),p.read(a/'job01/request.json'))
 try:p.checked_plan();raise AssertionError('unrecovered old attempt accepted')
 except ReservationError:pass
 for slug in ('defence-ai494','defence-ai495'):
  attempt=p.HERE/f'runs/source_{slug}';p.save(attempt/'watch_state.json',{'remote_status':'error','all_api_recovered':True});arc=attempt/'job01/recovered'
  p.save(attempt/'notebook.ipynb',{'cells':[]});p.save(attempt/'spec.json',{});job=attempt/'job01'
  p.save(job/'execution.json',{'slug':slug,'kind':'sources','notebook_sha256':p.sha(attempt/'notebook.ipynb'),'spec_sha256':p.sha(attempt/'spec.json')});p.save(job/'request.json',{'slug':'masahirotatsuta/'+slug,'enableGpu':False,'text':json.dumps({'cells':[]},ensure_ascii=False)});(job/'post_once.lock').write_text('synthetic\n')
  p.save(arc/'metadata.json',{'ref':'masahirotatsuta/'+slug,'currentVersionNumber':1});p.save(arc/'status.json',{'status':'error'});p.save(arc/'output-list.json',[])
  p.save(arc/'inventory.json',{name:{'bytes':(arc/name).stat().st_size,'sha256':p.sha(arc/name)} for name in ('metadata.json','status.json','output-list.json')})
 previous_seed=sys.modules.get('reserve_seed');sys.modules['reserve_seed']=types.SimpleNamespace(validate=lambda **kwargs:None)
 try:assert set(p.checked_plan()[2])==set(p.ROLES)
 finally:
  if previous_seed is None:sys.modules.pop('reserve_seed',None)
  else:sys.modules['reserve_seed']=previous_seed
 (p.HERE/'prepared_pair/Ctrain/spec.json').write_text('{}')
 try:p.checked_plan();raise AssertionError('changed prepared original accepted')
 except ReservationError:pass
class Response(io.BytesIO):
 def __enter__(self):return self
 def __exit__(self,*a):self.close()
for failure in ('none','network','http'):
 with tempfile.TemporaryDirectory() as d:
  root=Path(d);p.ROOT=root;p.HERE=root/'live';p.HERE.mkdir()
  source=p.HERE/'runs/source_input_defence-ai497';(source/'job01/recovered').mkdir(parents=True)
  p.save(source/'audit_spec.json',{});proof={'status':'all_source_api_outputs_verified'};p.save(p.HERE/'source_gate.json',proof)
  p.save(p.HERE/'initial_pair_plan.json',{'schema':'synthetic'})
  source_root=root/'experiments/2026-11-02_pmix-gpu2-release';source_root.mkdir(parents=True);p.save(source_root/'source_input_reference.json',{})
  prepared={}
  for index,role in enumerate(p.ROLES):
   path=root/'prepared'/role;(path/'job01').mkdir(parents=True)
   (path/'notebook.ipynb').write_text('{}');e={'slug':f'defence-ai{500+index}'};req={'slug':'masahirotatsuta/'+e['slug']}
   p.save(path/'job01/execution.json',e);p.save(path/'job01/request.json',req);prepared[role]=(path,e,req)
  p.checked_plan=lambda:({}, {}, prepared);p.preflight=lambda *a:'synthetic-only'
  calls=[]
  def send(request,timeout):
   calls.append(request)
   if failure=='network':raise OSError('synthetic network failure')
   if failure=='http':raise urllib.error.HTTPError('https://example.invalid',400,'synthetic',{},io.BytesIO(b'{"message":"invalid notebook"}'))
   return Response(b'{"versionNumber":1,"error":""}')
  p.open_api=send
  old_source=sys.modules.get('source_gate');old_attest=sys.modules.get('api_attest')
  sys.modules['source_gate']=types.SimpleNamespace(verify=lambda *a:proof);sys.modules['api_attest']=types.SimpleNamespace(fetch=lambda *a:None)
  try:posted=p.post_pair()
  finally:
   if old_source is None:sys.modules.pop('source_gate',None)
   else:sys.modules['source_gate']=old_source
   if old_attest is None:sys.modules.pop('api_attest',None)
   else:sys.modules['api_attest']=old_attest
  assert len(posted)==len(calls)==(2 if failure=='none' else 1)
  assert (p.HERE/'initial_pair_reservation.json').is_file()
  assert all((Path(a)/'job01/post_once.lock').is_file() for a in posted)
  if failure!='none':assert (Path(posted[0])/'job01/acceptance_unknown.json').is_file()
  if failure=='http':assert (Path(posted[0])/'job01/post_http_error.body').read_bytes()==b'{"message":"invalid notebook"}'
print('initial pair: missing approval/release and missing independent gate fail before network or POST')
print('initial pair: two mock POSTs; unknown first acceptance prevents second and preserves lock')
