"""実guarded Notebookを合成先行票へ束縛し、mainの停止条件を外部通信なしで検査。"""
import ast,json,shutil,sys,tempfile,types
from pathlib import Path
import prepare_main as p
original=p.ROOT;real=p.SRC
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp);p.ROOT=root;p.HERE=root/'live';p.HERE.mkdir();p.SRC=root/'source';p.SRC.mkdir()
 for n in ('main_template_candidate.json','notebook_Ctrain_main_guarded.ipynb','notebook_Pmix_main_guarded.ipynb','source_input_reference.json','all_routes_gate.json','all_gate_plan.json','main_input_binding.json'):
  shutil.copyfile(real/n,p.SRC/n)
 for n in ('release.json','route_release.json','route_independent_verification.json','quota_initial.json','seed_binding.json'):
  shutil.copyfile(original/'experiments/2026-11-02_pmix-live-backend'/n,p.HERE/n)
 first={'dataset_input':'owner/dist','gpu_image':'fixed-image'};p.save(p.HERE/'prepared_pair/original/spec.json',first)
 p.save(p.HERE/'initial_pair_plan.json',{'jobs':{'Ctrain':{'prepared':'prepared_pair/original','sha256':{'spec.json':p.sha(p.HERE/'prepared_pair/original/spec.json')}}}})
 sys.modules['settle_route']=types.SimpleNamespace(settle=lambda:None);sys.modules['build_main_input_binding']=types.SimpleNamespace(build=lambda:None)
 p.collect=lambda *a:{'bookings':[{'state':'settled'}]};p.accounted_bookings=lambda ledger,*a:ledger['bookings'];p.verified_tls=lambda:None;p.token=lambda:'synthetic-only'
 p.live_slots=lambda *a:([{'ref':'masahirotatsuta/defence-ai501'}],[])
 def get(url,*a):
  from urllib.parse import parse_qs,urlparse
  slug=parse_qs(urlparse(url).query)['kernelSlug'][0]
  return {'status':'complete'} if '/status?' in url else {'metadata':{'ref':'masahirotatsuta/'+slug,'currentVersionNumber':1,'isPrivate':True}}
 p.get=get;assert p.build()['slugs']==['defence-ai502','defence-ai503']
 release=p.read(p.HERE/'main_release.json');plan=p.read(p.HERE/'main_pair_plan.json');gateplan=p.read(p.SRC/'main_gate_plan.json')
 assert set(plan['jobs'])=={'Ctrain','Pmix'} and len(release['kernel_inputs'])==7 and release['future_gpu_seconds']==1800
 for role,row in plan['jobs'].items():
  a=p.HERE/row['prepared'];e=p.read(a/'job01/execution.json');req=p.read(a/'job01/request.json');nb=p.read(a/'notebook.ipynb')
  assert e['kind']=='main' and e['lease_seconds']==12880 and e['all_raw_cap_bytes']==512*1024**2 and req['enableGpu'] is True and req['sessionTimeoutSeconds']==12880 and len(req['kernelDataSources'])==7
  assert 'UNBOUND TEMPLATE' not in req['text'] and not (a/'job01/post_once.lock').exists()
  for c in nb['cells']:ast.parse(c['source'],feature_version=(3,10))
  assert gateplan['jobs'][role]['execution_sha256']==p.sha(a/'job01/execution.json')
 try:p.build();raise AssertionError('duplicate main release accepted')
 except p.ReservationError:pass
print('main preparation: two pinned 3h notebooks, seven fixed Inputs, independent gate and no POST; duplicate release rejected')
