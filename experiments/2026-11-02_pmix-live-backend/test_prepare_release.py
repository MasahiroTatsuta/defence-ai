"""旧版回収後のrelease作成を模擬APIで検証。実GPU/POSTは行わない。"""
import json,shutil,sys,tempfile,types,urllib.parse
from pathlib import Path
import dispatcher,initial_pair,prepare_release as p

actual=p.ROOT
with tempfile.TemporaryDirectory() as d:
 root=Path(d).resolve();live=root/'experiments/2026-11-02_pmix-live-backend';src=root/'experiments/2026-11-02_pmix-gpu2-release';live.mkdir(parents=True);(src/'bundles').mkdir(parents=True)
 original=actual/'experiments/2026-11-02_pmix-gpu2-release'
 for n in ('source497_template_binding_v4.json','source_input_reference.json','initial_pair_candidate_v2.json','seed_preflight_candidate.json','notebook_Ctrain_source497_v4.ipynb','notebook_Pmix_source497_v4.ipynb'):shutil.copyfile(original/n,src/n)
 shutil.copyfile(original/'bundles/pmix_sources_input.zip',src/'bundles/pmix_sources_input.zip')
 source=live/'runs/source_input_defence-ai497';(source/'job01').mkdir(parents=True)
 original_source=actual/'experiments/2026-11-02_pmix-live-backend/runs/source_input_defence-ai497'
 for n in ('source_gate.json','audit_spec.json','job01/execution.json'):
  q=source/n;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(original_source/n,q)
 shutil.copyfile(source/'source_gate.json',live/'source_gate.json')
 approval={'schema':'gpu-study-cap-approval-v1','scope':'2026-10-27_o1-study','approved':True,'cap_seconds':79200,'user_instruction':'synthetic-only'};p.save(live/'approval.json',approval)
 p.save(live/'budget.json',{'approved':True,'approval_sha256':p.sha(live/'approval.json'),'retention_cap_bytes':16*1024**3,'total_reserved_bytes':17022303870})
 source_sha=p.read(src/'source_input_reference.json')['archive']['sha256'];candidate=p.read(src/'seed_preflight_candidate.json')
 p.save(live/'seed_binding.json',{'schema':'pmix-seed-binding-v1','status':'audited_reserved','scope':'2026-10-27_o1-study/pmix-gpu2','source_archive_sha256':source_sha,'candidate_sha256':p.sha(src/'seed_preflight_candidate.json'),'reserved_ranges':candidate['expected_ranges']})
 hist=root/'experiments/2026-10-29_o1-raw-cpu-plan';p.save(hist/'final_independent_verification.json',{'status':'synthetic'});p.save(hist/'completion.json',{'gpu_total_seconds':39120.573,'final_independent_verification_sha256':p.sha(hist/'final_independent_verification.json')})
 p.ROOT=root;p.HERE=live;p.SRC=src;p.check_older_originals=lambda:None;p.verified_tls=lambda:None;p.token=lambda:'synthetic-only'
 p.live_slots=lambda *a:([{'ref':'masahirotatsuta/defence-ai497'},{'ref':'masahirotatsuta/defence-ai42'}],[{'ref':'masahirotatsuta/defence-ai42'}])
 dataset=p.read(src/'initial_pair_candidate_v2.json')['dataset_input_candidate']
 p.listing=lambda *a:[{'ref':dataset,'currentVersionNumber':1,'isPrivate':True}]
 def get(url,credential):
  if '/kernels/status?' in url:return {'status':'complete'}
  if '/kernels/pull?' in url:
   slug=urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)['kernelSlug'][0]
   return {'metadata':{'ref':'masahirotatsuta/'+slug,'currentVersionNumber':1,'isPrivate':True,'enableGpu':False}}
  if '/datasets/status/' in url:return {'status':'ready'}
  if '/kernels/quota' in url:return {'quotaRefreshTime':'epoch','gpuQuota':{'timeUsed':{'seconds':0},'timeReserved':{'seconds':0},'totalTimeAllowed':{'seconds':108000}}}
  raise AssertionError('unexpected synthetic endpoint')
 p.get=get
 result=p.build();assert result['status']=='initial_release_frozen' and result['slugs']==['defence-ai498','defence-ai499']
 plan=p.read(live/'initial_pair_plan.json');gate=p.read(src/'paired_gate_plan.json');release=p.read(live/'release.json')
 assert release['launch_ready'] and gate['source_generation']=='source497_v4' and set(plan['jobs'])==set(p.ROLES)
 for role in p.ROLES:
  a=live/plan['jobs'][role]['prepared'];nb=p.read(a/'notebook.ipynb');text=json.dumps(nb)
  assert 'UNBOUND TEMPLATE' not in text and "rglob('pmix_sources.zip')" in text and "SPEC['launch_authorized']=True" in text
  assert not (a/'job01/post_once.lock').exists()
 dispatcher.HERE=live;dispatcher.ROOT=root;initial_pair.HERE=live;initial_pair.ROOT=root;initial_pair.check_older_originals=lambda:None
 previous=sys.modules.get('reserve_seed');sys.modules['reserve_seed']=types.SimpleNamespace(validate=lambda **kwargs:None)
 try:assert set(initial_pair.checked_plan()[2])==set(p.ROLES)
 finally:
  if previous is None:sys.modules.pop('reserve_seed',None)
  else:sys.modules['reserve_seed']=previous
print('synthetic release: guarded Source497 templates → pinned executable pair and independent gate, no POST')
