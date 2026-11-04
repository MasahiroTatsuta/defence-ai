"""経路2群は初回gate・精算後だけ模擬POSTし、両予約を保持する。"""
import hashlib,io,json,sys,tempfile,types
from pathlib import Path
import initial_pair,route_pair as p
class Response(io.BytesIO):
 def __enter__(self):return self
 def __exit__(self,*a):self.close()
with tempfile.TemporaryDirectory() as d:
 root=Path(d).resolve();live=root/'experiments/2026-11-02_pmix-live-backend';src=root/'experiments/2026-11-02_pmix-gpu2-release';live.mkdir(parents=True);src.mkdir(parents=True)
 p.ROOT=root;p.HERE=live;p.SRC=src;initial_pair.ROOT=root;initial_pair.HERE=live
 initial_pair.check_older_originals=lambda:None;p.collect=lambda *a:{'bookings':[{'state':'settled'}]}
 for name in ('quota_initial.json','source_gate.json'):initial_pair.save(live/name,{'status':'synthetic'})
 source=live/'runs/source_input_defence-ai497';(source/'job01/recovered').mkdir(parents=True);initial_pair.save(source/'audit_spec.json',{});initial_pair.save(src/'source_input_reference.json',{})
 paired_plan={'jobs':{}};initial_plan={'jobs':{}};inventory={};settled_attempts=[]
 for i,role in enumerate(('Ctrain','Pmix')):
  original=live/f'runs/initial_defence-ai{500+i}/job01/execution.json';initial_pair.save(original,{'kind':'smoke','role':role,'slug':f'defence-ai{500+i}'})
  paired_plan['jobs'][role]={'attempt':original.parents[1].name,'execution_sha256':p.sha(original)};inventory[role]='inv'+str(i)
  settled_attempts.append({'kernel_ref':f'masahirotatsuta/defence-ai{500+i}','execution_sha256':p.sha(original)})
  a=live/'prepared_pair'/role;initial_pair.save(a/'spec.json',{});initial_pair.save(a/'audit_spec.json',{})
  initial_plan['jobs'][role]={'prepared':str(a.relative_to(live)),'sha256':{'spec.json':p.sha(a/'spec.json'),'audit_spec.json':p.sha(a/'audit_spec.json')}}
 initial_pair.save(live/'initial_pair_plan.json',initial_plan);initial_pair.save(src/'paired_gate_plan.json',paired_plan)
 initial_pair.save(src/'paired_gate.json',{'status':'paired_independently_verified','inventory_sha256':inventory})
 initial_pair.save(live/'independent_verification.json',{'paired_gate_sha256':p.sha(src/'paired_gate.json'),'attempts':settled_attempts})
 initial_pair.save(src/'all_gate_plan.json',{'schema':'synthetic'})
 initial_pair.save(live/'release.json',{'schema':'pmix-release-v1','launch_ready':True,'source_archive_sha256':'source'})
 release=initial_pair.read(live/'release.json');plan={'schema':'pmix-route-pair-v1','jobs':{}}
 for i,role in enumerate(p.ROLES):
  a=live/'prepared_route'/role;(a/'job01').mkdir(parents=True);slug=f'defence-ai{510+i}';cells=[{'source':'pass\n'}]*4;hashes=[hashlib.sha256(b'pass\n').hexdigest()]*4
  req={'id':0,'slug':'masahirotatsuta/'+slug,'newTitle':slug,'isPrivate':True,'enableTpu':False,'enableInternet':True,'language':'python','kernelType':'notebook','competitionDataSources':[],'modelDataSources':[],'sessionTimeoutSeconds':2300,'dockerImage':'image','kernelDataSources':['source'],'datasetDataSources':['dataset']}
  e={'slug':slug,'role':role,'version':1,'lease_seconds':2300,'all_raw_cap_bytes':128*1024**2,'cell_sha256':hashes};audit={'kernel_ref':req['slug'],'version':1,'docker_image':'image','kernel_inputs':['source'],'dataset_inputs':['dataset'],'internet':True,'source_archive_sha256':'source','cell_sha256':hashes}
  for name,value in (('notebook.ipynb',{'cells':cells}),('spec.json',{'gpu_image':'image'}),('audit_spec.json',audit),('job01/execution.json',e),('job01/request.json',req)):initial_pair.save(a/name,value)
  names=('notebook.ipynb','spec.json','audit_spec.json','job01/execution.json','job01/request.json');plan['jobs'][role]={'prepared':str(a.relative_to(live)),'sha256':{n:p.sha(a/n) for n in names}}
 initial_pair.save(live/'route_pair_plan.json',plan)
 route={'schema':'pmix-route-release-v1','launch_ready':True,'initial_release_sha256':p.sha(live/'release.json'),'paired_gate_sha256':p.sha(src/'paired_gate.json'),'initial_settlement_sha256':p.sha(live/'independent_verification.json'),'route_pair_plan_sha256':p.sha(live/'route_pair_plan.json'),'all_gate_plan_sha256':p.sha(src/'all_gate_plan.json'),'future_gpu_seconds':27560};initial_pair.save(live/'route_release.json',route)
 p.release_check=lambda a,initial:(release,{}, {'total_reserved_bytes':17022303870},p.read(a/'job01/execution.json'),p.read(a/'job01/request.json'))
 sys.modules['reserve_seed']=types.SimpleNamespace(validate=lambda **kwargs:None)
 assert set(p.checked_plan()[2])==set(p.ROLES)
 old=(src/'paired_gate.json').read_bytes();(src/'paired_gate.json').write_text('{}')
 try:p.checked_plan();raise AssertionError('altered paired gate accepted')
 except p.ReservationError:pass
 (src/'paired_gate.json').write_bytes(old)
 proof={'status':'synthetic'};sys.modules['source_gate']=types.SimpleNamespace(verify=lambda *a:proof);sys.modules['api_attest']=types.SimpleNamespace(fetch=lambda *a:None)
 initial_pair.preflight=lambda *a,**kw:'synthetic-only';calls=[]
 initial_pair.open_api=lambda request,timeout:(calls.append(request) or Response(b'{"versionNumber":1,"error":""}'))
 posted=p.post_pair();assert len(posted)==len(calls)==2 and (live/'route_pair_reservation.json').is_file()
 assert all((Path(x)/'job01/post_once.lock').is_file() for x in posted)
print('route pair: prior gate tamper rejected; two mock POSTs retain durable reservations')
