"""本学習2群の回収原票を固定票・先行gateから独立検査する。

起動器ではない。正式main releaseがなければ通信前に拒否する。
"""
import json,sys
from pathlib import Path
H=Path(__file__).resolve().parent
LIVE=H.parent/'2026-11-02_pmix-live-backend'
sys.path.insert(0,str(LIVE))
from main_gate import validate,sha,read
from api_attest import fetch
from run_gates import _job,source_artifacts,save_verified,execute as prior_gate
from settle_pair import audit_attempt

def checked_plan(plan_path):
 plan_path=Path(plan_path).resolve()
 if plan_path!= (H/'main_gate_plan.json').resolve():raise ValueError('unexpected main gate plan path')
 paths={'initial_release_sha256':LIVE/'release.json','route_release_sha256':LIVE/'route_release.json',
        'route_settlement_sha256':LIVE/'route_independent_verification.json',
        'all_routes_gate_sha256':H/'all_routes_gate.json',
        'main_input_binding_sha256':H/'main_input_binding.json',
        'main_pair_plan_sha256':LIVE/'main_pair_plan.json','main_gate_plan_sha256':plan_path}
 release_path=LIVE/'main_release.json'
 if not release_path.is_file() or not all(p.is_file() for p in paths.values()):raise ValueError('main release/prior evidence missing')
 release=read(release_path);plan=read(plan_path)
 if release.get('schema')!='pmix-main-release-v1' or release.get('launch_ready') is not True:raise ValueError('main release not ready')
 for field,path in paths.items():
  if release.get(field)!=sha(path):raise ValueError('main evidence changed: '+field)
 if plan.get('schema')!='pmix-main-gate-plan-v1' or plan.get('source_generation')!='source497_v4' or set(plan.get('jobs',{}))!={'Ctrain','Pmix'}:raise ValueError('main gate plan invalid')
 route=read(paths['all_routes_gate_sha256']);settled=read(paths['route_settlement_sha256'])
 if route.get('status')!='all_routes_independently_verified' or settled.get('status')!='all_submitted_versions_all_originals_independently_verified' or settled.get('all_routes_gate_sha256')!=sha(paths['all_routes_gate_sha256']):raise ValueError('route gate/settlement incomplete')
 binding=read(paths['main_input_binding_sha256'])
 if binding.get('all_routes_gate_sha256')!=sha(paths['all_routes_gate_sha256']) or any(x.get('source_archive_sha256')!=release.get('source_archive_sha256') for x in (route,settled,binding)):raise ValueError('main prior Source binding differs')
 return release,plan,route

def execute(plan_path,*,api_get=fetch):
 release,plan,route=checked_plan(plan_path)
 # 先行4群も現在のAPI/全原票で再監査する。
 if prior_gate('all',H/'all_gate_plan.json',api_get=api_get)!=route:raise ValueError('prior route re-audit differs')
 lock,reference_path,bundle=source_artifacts(plan);reference=read(reference_path)
 if release.get('source_archive_sha256')!=reference['archive']['sha256']:raise ValueError('main Source differs')
 base=LIVE/'runs';source=_job(base,plan['source'],'sources');source_lock=read(lock)
 source_attempt=Path(source['archive']).parents[1]
 if source['spec'].get('kernel_ref')!=source_lock['source_ref'] or source['spec'].get('version')!=source_lock['source_version'] or sha(source_attempt/'source_gate.json')!=source_lock['source_gate_sha256']:raise ValueError('main Source original receipt differs')
 prepared=read(LIVE/'main_pair_plan.json')
 if prepared.get('schema')!='pmix-main-pair-v1' or set(prepared.get('jobs',{}))!={'Ctrain','Pmix'}:raise ValueError('main pair plan differs')
 jobs={};selected=set()
 for role in ('Ctrain','Pmix'):
  entry=plan['jobs'][role];job=_job(base,entry,role);attempt=Path(job['archive']).parents[1];execution=read(attempt/'job01/execution.json')
  row=prepared['jobs'][role];relative=Path(row['prepared'])
  if relative.is_absolute() or '..' in relative.parts:raise ValueError('unsafe prepared main path')
  original=(LIVE/relative).resolve()
  if not original.is_relative_to((LIVE/'prepared_main').resolve()):raise ValueError('main outside prepared area')
  for name in ('notebook.ipynb','spec.json','audit_spec.json','job01/request.json','job01/execution.json'):
   if row['sha256'].get(name)!=sha(original/name) or sha(attempt/name)!=sha(original/name):raise ValueError('main submitted original differs')
  if execution.get('kind')!='main' or execution.get('lease_seconds')!=12880 or execution.get('all_raw_cap_bytes')!=512*1024**2 or execution.get('retry_of') is not None:raise ValueError('main hardware/lease/lineage differs')
  proof=audit_attempt(attempt,api_get)
  if proof['remote_status']!='complete':raise ValueError('main not complete')
  selected.add(attempt.resolve());jobs[role]=job
 all_main={p.parents[1].resolve() for p in base.glob('*/job01/execution.json') if read(p).get('kind')=='main'}
 if all_main!=selected:raise ValueError('additional main attempt requires lineage audit')
 result=validate(jobs,bundle,reference,api_get=api_get,source_job=source,route_gate=route)
 result['main_release_sha256']=sha(LIVE/'main_release.json')
 result['main_gate_plan_sha256']=sha(plan_path)
 result['selected_attempt_by_role']={r:plan['jobs'][r]['attempt'] for r in jobs}
 result['selected_kernel_ref_by_role']={r:jobs[r]['spec']['kernel_ref'] for r in jobs}
 save_verified(H/'main_gate.json',result)
 return result

if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('usage: run_main_gate.py frozen_main_gate_plan.json')
 print(json.dumps(execute(sys.argv[1]),ensure_ascii=False))
