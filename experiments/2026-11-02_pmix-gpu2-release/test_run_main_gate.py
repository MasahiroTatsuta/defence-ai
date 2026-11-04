"""本学習gateの通信前拒否・原本束縛・再開・改変拒否を外部通信なしで検査。"""
import json,tempfile
from pathlib import Path
import run_main_gate as m
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v))
with tempfile.TemporaryDirectory() as tmp:
 m.H=Path(tmp)/'release';m.LIVE=Path(tmp)/'live';m.H.mkdir();m.LIVE.mkdir();planpath=m.H/'main_gate_plan.json'
 def no_network(*a):raise AssertionError('unexpected API access')
 try:m.execute(planpath,api_get=no_network);raise AssertionError('missing release accepted')
 except ValueError:pass
 source='source-sha';route={'status':'all_routes_independently_verified','source_archive_sha256':source}
 save(m.LIVE/'release.json',{});save(m.LIVE/'route_release.json',{});save(m.H/'all_routes_gate.json',route)
 save(m.LIVE/'route_independent_verification.json',{'status':'all_submitted_versions_all_originals_independently_verified','source_archive_sha256':source,'all_routes_gate_sha256':m.sha(m.H/'all_routes_gate.json')})
 save(m.H/'main_input_binding.json',{'source_archive_sha256':source,'all_routes_gate_sha256':m.sha(m.H/'all_routes_gate.json')})
 plan={'schema':'pmix-main-gate-plan-v1','source_generation':'source497_v4','source':{},'jobs':{}};pair={'schema':'pmix-main-pair-v1','jobs':{}}
 base=m.LIVE/'runs';source_attempt=base/'source';save(source_attempt/'source_gate.json',{'source':'synthetic'})
 sourcejob={'archive':str(source_attempt/'job01/recovered'),'spec':{'kernel_ref':'owner/source','version':1},'output_relative':''}
 save(m.H/'lock.json',{'source_ref':'owner/source','source_version':1,'source_gate_sha256':m.sha(source_attempt/'source_gate.json')});save(m.H/'ref.json',{'archive':{'sha256':source}})
 for role in ('Ctrain','Pmix'):
  name='main_'+role;prepared=m.LIVE/'prepared_main'/role;attempt=base/name
  execution={'kind':'main','lease_seconds':12880,'all_raw_cap_bytes':512*1024**2,'role':role}
  originals={'notebook.ipynb':{},'spec.json':{},'audit_spec.json':{'kernel_ref':'owner/'+name},'job01/request.json':{},'job01/execution.json':execution}
  for n,v in originals.items():save(prepared/n,v);save(attempt/n,v)
  pair['jobs'][role]={'prepared':str(prepared.relative_to(m.LIVE)),'sha256':{n:m.sha(prepared/n) for n in originals}}
  plan['jobs'][role]={'attempt':name,'output_relative':'files/run'}
 save(m.LIVE/'main_pair_plan.json',pair);save(planpath,plan)
 release={'schema':'pmix-main-release-v1','launch_ready':True,'source_archive_sha256':source}
 paths={'initial_release_sha256':m.LIVE/'release.json','route_release_sha256':m.LIVE/'route_release.json','route_settlement_sha256':m.LIVE/'route_independent_verification.json','all_routes_gate_sha256':m.H/'all_routes_gate.json','main_input_binding_sha256':m.H/'main_input_binding.json','main_pair_plan_sha256':m.LIVE/'main_pair_plan.json','main_gate_plan_sha256':planpath}
 release.update({k:m.sha(v) for k,v in paths.items()});save(m.LIVE/'main_release.json',release)
 m.prior_gate=lambda *a,**k:route;m.source_artifacts=lambda p:(m.H/'lock.json',m.H/'ref.json',m.H/'bundle.zip')
 def job(root,entry,label):
  if label=='sources':return sourcejob
  attempt=root/entry['attempt'];return {'archive':str(attempt/'job01/recovered'),'spec':m.read(attempt/'audit_spec.json'),'output_relative':entry['output_relative']}
 m._job=job;m.audit_attempt=lambda *a:{'remote_status':'complete'}
 m.validate=lambda *a,**k:{'status':'main_independently_verified_not_performance_selected','performance_samples_added':0}
 result=m.execute(planpath,api_get=no_network);assert result['performance_samples_added']==0 and set(result['selected_kernel_ref_by_role'])=={'Ctrain','Pmix'}
 assert m.execute(planpath,api_get=no_network)==result
 # releaseの各根拠の後書換えは、API/先行gate再検査より前に拒否。
 for field,path in paths.items():
  raw=path.read_bytes();path.write_bytes(raw+b' ')
  try:m.checked_plan(planpath);raise AssertionError('tampered evidence accepted: '+field)
  except ValueError:pass
  path.write_bytes(raw)
 extra=base/'unaccounted/job01/execution.json';save(extra,{'kind':'main'})
 try:m.execute(planpath,api_get=no_network);raise AssertionError('additional main accepted')
 except ValueError:pass
 extra.unlink()
 save(base/'main_Ctrain/spec.json',{'tampered':True})
 try:m.execute(planpath,api_get=no_network);raise AssertionError('altered original accepted')
 except ValueError:pass
print('main gate orchestration: missing release, seven altered bindings, extra attempt and changed original rejected; identical resume accepted (synthetic only)')
