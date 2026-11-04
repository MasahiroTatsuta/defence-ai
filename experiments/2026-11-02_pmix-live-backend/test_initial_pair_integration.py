"""実起動器・台帳を模擬APIに結合。GPU/外部POSTは行わない。"""
import hashlib,io,json,shutil,sys,tempfile,types
from pathlib import Path
import dispatcher,initial_pair as p
from kaggle_nb.gpu_reservation import collect

class Response(io.BytesIO):
 def __enter__(self):return self
 def __exit__(self,*args):self.close()
def digest(b):return hashlib.sha256(b).hexdigest()
actual_root=p.ROOT
with tempfile.TemporaryDirectory() as d:
 root=Path(d);live=root/'experiments/2026-11-02_pmix-live-backend';live.mkdir(parents=True)
 src=root/'experiments/2026-11-02_pmix-gpu2-release';(src/'bundles').mkdir(parents=True)
 original=actual_root/'experiments/2026-11-02_pmix-gpu2-release'
 shutil.copyfile(original/'source_input_reference.json',src/'source_input_reference.json');shutil.copyfile(original/'bundles/pmix_sources_input.zip',src/'bundles/pmix_sources_input.zip')
 p.save(src/'initial_pair_candidate_v2.json',{'schema':'synthetic'})
 ref=p.read(src/'source_input_reference.json');source_sha=ref['archive']['sha256'];manifest=ref['manifest_sha256']
 p.ROOT=root;p.HERE=live;dispatcher.ROOT=root;dispatcher.HERE=live
 ranges=[{'smoke':[27810000,27810003]}];candidate={'expected_ranges':ranges};p.save(src/'seed_preflight_candidate.json',candidate)
 seed={'schema':'pmix-seed-binding-v1','status':'audited_reserved','scope':'2026-10-27_o1-study/pmix-gpu2','candidate_sha256':p.sha(src/'seed_preflight_candidate.json'),'source_archive_sha256':source_sha,'reserved_ranges':ranges};p.save(live/'seed_binding.json',seed)
 approval={'schema':'gpu-study-cap-approval-v1','scope':'2026-10-27_o1-study','approved':True,'cap_seconds':79200,'user_instruction':'synthetic-only'};p.save(live/'approval.json',approval)
 budget={'approved':True,'retention_cap_bytes':16*1024**3,'total_reserved_bytes':17022303870,'approval_sha256':p.sha(live/'approval.json')};p.save(live/'budget.json',budget)
 gate={'status':'all_source_api_outputs_verified','kernel_ref':'masahirotatsuta/defence-ai497','version':1,'source_archive_sha256':source_sha};p.save(live/'source_gate.json',gate)
 source=live/'runs/source_input_defence-ai497';(source/'job01/recovered').mkdir(parents=True);p.save(source/'audit_spec.json',{})
 baseline={'quotaRefreshTime':'epoch','gpuQuota':{'timeUsed':{'seconds':0,'nanos':0},'timeReserved':{'seconds':0,'nanos':0},'totalTimeAllowed':{'seconds':108000,'nanos':0}}};p.save(live/'quota_initial.json',baseline)
 history=root/'experiments/2026-10-29_o1-raw-cpu-plan';p.save(history/'final_independent_verification.json',{'status':'synthetic'});p.save(history/'completion.json',{'gpu_total_seconds':39120.573,'final_independent_verification_sha256':p.sha(history/'final_independent_verification.json')})
 for slug in ('defence-ai494','defence-ai495'):p.save(live/f'runs/source_{slug}/job01/recovered/status.json',{'status':'error'})
 gateplan=src/'paired_gate_plan.json';p.save(gateplan,{'schema':'synthetic'})
 kernel_inputs=['masahirotatsuta/defence-ai497'];datasets=['synthetic/dataset'];image='synthetic-image'
 release={'schema':'pmix-release-v1','launch_ready':True,'source_generation':'source497_v4','gpu_parallel_limit':2,'device_comparison_policy':'same_t4_model_record_both_uuids','future_gpu_seconds':32160,'source_archive_sha256':source_sha,'source_reference_sha256':p.sha(src/'source_input_reference.json'),'input_candidate_sha256':p.sha(src/'initial_pair_candidate_v2.json'),'source_gate_sha256':p.sha(live/'source_gate.json'),'approval_sha256':p.sha(live/'approval.json'),'budget_sha256':p.sha(live/'budget.json'),'seed_sha256':p.sha(live/'seed_binding.json'),'gate_plan_sha256_by_stage':{'paired':p.sha(gateplan)},'kernel_inputs':kernel_inputs,'input_versions':{kernel_inputs[0]:1},'dataset_versions':{datasets[0]:1},'historical_completion_sha256':p.sha(history/'completion.json'),'historical_verification_sha256':p.sha(history/'final_independent_verification.json'),'notebook_sha256_by_role':{},'request_template_sha256_by_role':{}}
 plan={'schema':'pmix-initial-pair-v1','jobs':{}}
 for i,role in enumerate(p.ROLES):
  a=live/'prepared_pair'/role;(a/'job01').mkdir(parents=True);slug=f'defence-ai{500+i}'
  cells=[{'cell_type':'code','source':'pass\n'} for _ in range(4)];nb={'cells':cells};p.save(a/'notebook.ipynb',nb);p.save(a/'spec.json',{'gpu_image':image})
  hashes=[digest('pass\n'.encode())]*4
  e={'kind':'smoke','role':role,'slug':slug,'version':1,'lease_seconds':3300,'all_raw_cap_bytes':128*1024**2,'notebook_sha256':p.sha(a/'notebook.ipynb'),'spec_sha256':p.sha(a/'spec.json'),'cell_sha256':hashes};p.save(a/'job01/execution.json',e)
  req={'id':0,'slug':'masahirotatsuta/'+slug,'newTitle':slug,'text':json.dumps(nb,ensure_ascii=False),'language':'python','kernelType':'notebook','isPrivate':True,'enableGpu':True,'enableTpu':False,'enableInternet':True,'machineShape':'NvidiaTeslaT4','datasetDataSources':datasets,'kernelDataSources':kernel_inputs,'competitionDataSources':[],'modelDataSources':[],'sessionTimeoutSeconds':3300,'dockerImage':image};p.save(a/'job01/request.json',req)
  audit={'kernel_ref':req['slug'],'version':1,'docker_image':image,'kernel_inputs':kernel_inputs,'dataset_inputs':datasets,'internet':True,'source_archive_sha256':source_sha,'source_manifest_sha256':manifest,'cell_sha256':hashes};p.save(a/'audit_spec.json',audit)
  names=('notebook.ipynb','spec.json','audit_spec.json','job01/execution.json','job01/request.json');plan['jobs'][role]={'prepared':str(a.relative_to(live)),'sha256':{n:p.sha(a/n) for n in names}}
  release['notebook_sha256_by_role'][role]=p.sha(a/'notebook.ipynb');canonical={k:v for k,v in req.items() if k not in ('slug','newTitle')};release['request_template_sha256_by_role'][role]=digest(json.dumps(canonical,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
 p.save(live/'initial_pair_plan.json',plan);release['initial_pair_plan_sha256']=p.sha(live/'initial_pair_plan.json');p.save(live/'release.json',release)
 p.check_older_originals=lambda:None;p.verified_tls=lambda:None;p.token=lambda:'synthetic-only';p.live_slots=lambda *a:([{'ref':'masahirotatsuta/defence-ai1'}],[])
 def fake_get(url,credential):
  if '/kernels/quota' in url:return baseline
  if '/kernels/status?' in url:return {'status':'error' if 'defence-ai494' in url or 'defence-ai495' in url else 'complete'}
  if '/kernels/pull?' in url:return {'metadata':{'ref':kernel_inputs[0],'currentVersionNumber':1,'enableGpu':False}}
  if '/datasets/status/' in url:return {'status':'ready'}
  raise AssertionError('unexpected synthetic API endpoint')
 p.get=fake_get;p.listing=lambda *a:[{'ref':datasets[0],'currentVersionNumber':1,'isPrivate':True}]
 calls=[]
 def post(request,timeout):calls.append(request);return Response(b'{"versionNumber":1,"error":""}')
 p.open_api=post
 sys.modules['source_gate']=types.SimpleNamespace(verify=lambda *a:gate);sys.modules['api_attest']=types.SimpleNamespace(fetch=lambda *a:None);sys.modules['reserve_seed']=types.SimpleNamespace(validate=lambda **kwargs:None);sys.modules['verify_live_inputs']=types.SimpleNamespace(main=lambda:{'status':'read_only_inputs_verified_not_launch_authorization','source_archive_sha256':source_sha,'fixed_files':[{}, {}, {}]})
 posted=p.post_pair();assert len(posted)==len(calls)==2
 ledger=collect([live],baseline,'masahirotatsuta');gpu=[x for x in ledger['bookings'] if x['gpu']]
 assert len(gpu)==2 and sum(x['lease_seconds'] for x in gpu)==6600 and all(x['state']=='acceptance_unknown' for x in gpu)
 assert (live/'initial_pair_reservation.json').is_file() and all((Path(x)/'job01/post_once.lock').is_file() for x in posted)
print('synthetic integration: frozen approval/source/seed/inputs/quota → two POST locks and 6600s durable GPU reservation')
