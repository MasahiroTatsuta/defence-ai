"""初回gateと精算済み台帳から、経路2群を別releaseとして固定。"""
import json,shutil,tempfile,urllib.parse
from pathlib import Path
import prepare_route as p
actual=p.ROOT
with tempfile.TemporaryDirectory() as d:
 root=Path(d).resolve();live=root/'experiments/2026-11-02_pmix-live-backend';src=root/'experiments/2026-11-02_pmix-gpu2-release';live.mkdir(parents=True);src.mkdir(parents=True)
 orig=actual/'experiments/2026-11-02_pmix-gpu2-release'
 for n in ('source497_template_binding_v4.json','source_input_reference.json','notebook_Pmix-route0_source497_v4.ipynb','notebook_Pmix-route4_source497_v4.ipynb'):shutil.copyfile(orig/n,src/n)
 source_sha=p.read(src/'source_input_reference.json')['archive']['sha256'];p.ROOT=root;p.HERE=live;p.SRC=src
 p.save(live/'quota_initial.json',{});p.save(live/'quota_final.json',{})
 pair=src/'paired_gate.json';p.save(pair,{'status':'paired_independently_verified','route_may_be_considered':True,'source_archive_sha256':source_sha,'inventory_sha256':{'Ctrain':'a','Pmix':'b'}})
 initial_gate=src/'paired_gate_plan.json';p.save(initial_gate,{'schema':'pmix-staged-gate-plan-v1','source_generation':'source497_v4','source':{'attempt':'source'},'jobs':{'Ctrain':{'attempt':'a'},'Pmix':{'attempt':'b'}}})
 p.save(live/'independent_verification.json',{'status':'all_submitted_versions_all_originals_independently_verified','paired_gate_sha256':p.sha(pair)})
 first=live/'prepared_pair/first/Ctrain';p.save(first/'spec.json',{'dataset_input':'owner/dataset','gpu_image':'image'})
 plan=live/'initial_pair_plan.json';p.save(plan,{'jobs':{'Ctrain':{'prepared':str(first.relative_to(live)),'sha256':{'spec.json':p.sha(first/'spec.json')}}}})
 base=live/'release.json';p.save(base,{'schema':'pmix-release-v1','launch_ready':True,'gate_plan_sha256_by_stage':{'paired':p.sha(initial_gate)},'source_archive_sha256':source_sha,'initial_pair_plan_sha256':p.sha(plan),'dataset_versions':{'owner/dataset':1},'kernel_inputs':['owner/source'],'input_versions':{'owner/source':1},'approval_sha256':'a','budget_sha256':'b','seed_sha256':'s'})
 before=base.read_bytes();p.collect=lambda *a:{'bookings':[{'gpu':True,'state':'settled'}]};p.verified_tls=lambda:None;p.token=lambda:'synthetic-only';p.live_slots=lambda *a:([{'ref':'masahirotatsuta/defence-ai500'}],[])
 def get(url,credential):
  if '/kernels/status?' in url:return {'status':'complete'}
  if '/kernels/pull?' in url:return {'metadata':{'ref':'owner/source','currentVersionNumber':1}}
  raise AssertionError('unexpected synthetic endpoint')
 p.get=get
 result=p.build();assert result['slugs']==['defence-ai501','defence-ai502'] and base.read_bytes()==before
 r=p.read(live/'route_release.json');gate=p.read(src/'all_gate_plan.json');plan=p.read(live/'route_pair_plan.json')
 assert r['initial_release_sha256']==p.sha(base) and gate['paired_gate_sha256']==p.sha(pair) and set(plan['jobs'])==set(p.ROLES)
 for role in p.ROLES:
  a=live/plan['jobs'][role]['prepared'];e=p.read(a/'job01/execution.json');nb=json.dumps(p.read(a/'notebook.ipynb'))
  assert e['lease_seconds']==2300 and e['all_raw_cap_bytes']==128*1024**2 and 'UNBOUND TEMPLATE' not in nb and not (a/'job01/post_once.lock').exists()
print('synthetic route release: prior gate/settlement bound, 2 guarded route roles frozen, initial release unchanged')
