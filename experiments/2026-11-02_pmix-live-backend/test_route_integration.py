"""経路release生成→実validator→模擬2 POSTを通す。外部通信なし。"""
import io,json,shutil,sys,tempfile,types,urllib.parse
from pathlib import Path
import dispatcher,initial_pair,prepare_route,route_pair
class Response(io.BytesIO):
 def __enter__(self):return self
 def __exit__(self,*a):self.close()
actual=prepare_route.ROOT
with tempfile.TemporaryDirectory() as d:
 root=Path(d).resolve();live=root/'experiments/2026-11-02_pmix-live-backend';src=root/'experiments/2026-11-02_pmix-gpu2-release';live.mkdir(parents=True);(src/'bundles').mkdir(parents=True)
 original=actual/'experiments/2026-11-02_pmix-gpu2-release'
 for n in ('source497_template_binding_v4.json','source_input_reference.json','seed_preflight_candidate.json','notebook_Pmix-route0_source497_v4.ipynb','notebook_Pmix-route4_source497_v4.ipynb'):shutil.copyfile(original/n,src/n)
 shutil.copyfile(original/'bundles/pmix_sources_input.zip',src/'bundles/pmix_sources_input.zip')
 source_sha=initial_pair.read(src/'source_input_reference.json')['archive']['sha256'];candidate=initial_pair.read(src/'seed_preflight_candidate.json')
 for module in (prepare_route,route_pair,initial_pair,dispatcher):module.ROOT=root;module.HERE=live
 prepare_route.SRC=src;route_pair.SRC=src
 approval={'schema':'gpu-study-cap-approval-v1','scope':'2026-10-27_o1-study','approved':True,'cap_seconds':79200,'user_instruction':'synthetic-only'};initial_pair.save(live/'approval.json',approval)
 initial_pair.save(live/'budget.json',{'approved':True,'approval_sha256':initial_pair.sha(live/'approval.json'),'retention_cap_bytes':16*1024**3,'total_reserved_bytes':17022303870})
 initial_pair.save(live/'seed_binding.json',{'schema':'pmix-seed-binding-v1','status':'audited_reserved','scope':'2026-10-27_o1-study/pmix-gpu2','source_archive_sha256':source_sha,'candidate_sha256':initial_pair.sha(src/'seed_preflight_candidate.json'),'reserved_ranges':candidate['expected_ranges']})
 source_gate={'status':'all_source_api_outputs_verified','kernel_ref':'masahirotatsuta/defence-ai497','version':1,'source_archive_sha256':source_sha};initial_pair.save(live/'source_gate.json',source_gate)
 source=live/'runs/source_input_defence-ai497';(source/'job01/recovered').mkdir(parents=True);initial_pair.save(source/'audit_spec.json',{})
 initial_pair.save(live/'quota_initial.json',{});initial_pair.save(live/'quota_final.json',{})
 pair=src/'paired_gate.json';initial_pair.save(pair,{'status':'paired_independently_verified','route_may_be_considered':True,'source_archive_sha256':source_sha,'inventory_sha256':{'Ctrain':'a','Pmix':'b'}})
 paired_plan=src/'paired_gate_plan.json';paired={'schema':'pmix-staged-gate-plan-v1','source_generation':'source497_v4','source':{'attempt':'source_input_defence-ai497'},'jobs':{}}
 initial_plan={'schema':'pmix-initial-pair-v1','jobs':{}}
 for i,role in enumerate(('Ctrain','Pmix')):
  old=live/f'runs/initial_defence-ai{500+i}/job01/execution.json';initial_pair.save(old,{'kind':'smoke','role':role,'slug':f'defence-ai{500+i}'})
  paired['jobs'][role]={'attempt':old.parents[1].name,'execution_sha256':initial_pair.sha(old)}
  prep=live/'prepared_pair'/role;initial_pair.save(prep/'spec.json',{'dataset_input':'owner/dataset','gpu_image':'image'});initial_pair.save(prep/'audit_spec.json',{})
  initial_plan['jobs'][role]={'prepared':str(prep.relative_to(live)),'sha256':{'spec.json':initial_pair.sha(prep/'spec.json'),'audit_spec.json':initial_pair.sha(prep/'audit_spec.json')}}
 initial_pair.save(paired_plan,paired);initial_pair.save(live/'initial_pair_plan.json',initial_plan)
 proofs=[{'kernel_ref':'masahirotatsuta/'+initial_pair.read(live/'runs'/paired['jobs'][role]['attempt']/'job01/execution.json')['slug'],'execution_sha256':paired['jobs'][role]['execution_sha256']} for role in ('Ctrain','Pmix')]
 initial_pair.save(live/'independent_verification.json',{'status':'all_submitted_versions_all_originals_independently_verified','paired_gate_sha256':initial_pair.sha(pair),'attempts':proofs})
 inputs=['masahirotatsuta/defence-ai497'];base={'schema':'pmix-release-v1','launch_ready':True,'source_generation':'source497_v4','source_archive_sha256':source_sha,'source_reference_sha256':initial_pair.sha(src/'source_input_reference.json'),'source_gate_sha256':initial_pair.sha(live/'source_gate.json'),'approval_sha256':initial_pair.sha(live/'approval.json'),'budget_sha256':initial_pair.sha(live/'budget.json'),'seed_sha256':initial_pair.sha(live/'seed_binding.json'),'gpu_parallel_limit':2,'device_comparison_policy':'same_t4_model_record_both_uuids','gate_plan_sha256_by_stage':{'paired':initial_pair.sha(paired_plan)},'initial_pair_plan_sha256':initial_pair.sha(live/'initial_pair_plan.json'),'dataset_versions':{'owner/dataset':1},'kernel_inputs':inputs,'input_versions':{inputs[0]:1}}
 initial_pair.save(live/'release.json',base)
 prepare_route.collect=lambda *a:{'bookings':[{'state':'settled','gpu':True}]};prepare_route.verified_tls=lambda:None;prepare_route.token=lambda:'synthetic-only';prepare_route.live_slots=lambda *a:([{'ref':'masahirotatsuta/defence-ai501'}],[])
 def fake_get(url,credential):
  if '/status?' in url:return {'status':'complete'}
  if '/pull?' in url:return {'metadata':{'ref':inputs[0],'currentVersionNumber':1}}
  raise AssertionError('unexpected mock endpoint')
 prepare_route.get=fake_get;assert prepare_route.build()['slugs']==['defence-ai502','defence-ai503']
 route_pair.collect=lambda *a:{'bookings':[{'state':'settled'}]};initial_pair.check_older_originals=lambda:None
 sys.modules['reserve_seed']=types.SimpleNamespace(validate=lambda **kw:None)
 assert set(route_pair.checked_plan()[2])==set(route_pair.ROLES)
 sys.modules['source_gate']=types.SimpleNamespace(verify=lambda *a:source_gate);sys.modules['api_attest']=types.SimpleNamespace(fetch=lambda *a:None)
 initial_pair.preflight=lambda *a,**kw:'synthetic-only';calls=[];initial_pair.open_api=lambda req,timeout:(calls.append(req) or Response(b'{"versionNumber":1,"error":""}'))
 posted=route_pair.post_pair();assert len(posted)==len(calls)==2 and (live/'route_pair_reservation.json').is_file()
 assert all((Path(x)/'job01/post_once.lock').is_file() for x in posted)
 retried=live/'runs/retry_defence-ai504';shutil.copytree(posted[0],retried)
 e=initial_pair.read(retried/'job01/execution.json');e['slug']='defence-ai504';initial_pair.save(retried/'job01/execution.json',e)
 request=initial_pair.read(retried/'job01/request.json');request['slug']='masahirotatsuta/defence-ai504';request['newTitle']='defence-ai504';initial_pair.save(retried/'job01/request.json',request)
 audit=initial_pair.read(retried/'audit_spec.json');audit['kernel_ref']=request['slug'];initial_pair.save(retried/'audit_spec.json',audit)
 assert dispatcher.release_check(retried)[0]['future_gpu_seconds']==27560
 audit['source_archive_sha256']='altered';initial_pair.save(retried/'audit_spec.json',audit)
 try:dispatcher.release_check(retried);raise AssertionError('altered retry audit accepted')
 except dispatcher.ReservationError:pass
print('synthetic route integration: frozen paired gate → route release validator → two reserved POST originals')
