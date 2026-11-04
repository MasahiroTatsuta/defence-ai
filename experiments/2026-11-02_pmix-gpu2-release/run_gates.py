"""全回収原票から先行/全体gateを一度だけ発行。実際のGETはapi_attest経由。"""
import itertools,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];sys.path.insert(0,str(H))
from staged_gate import validate,sha
from api_attest import fetch

def save_verified(path,result):
 path=Path(path)
 if path.exists():
  if json.loads(path.read_bytes())!=result:raise ValueError('existing independent gate differs')
  return
 with path.open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')

def source_artifacts(plan):
 generation=plan.get('source_generation','original')
 if generation=='source497_v4':
  lock=H/'source497_template_binding_v4.json';reference=H/'source_input_reference.json';bundle=H/'bundles/pmix_sources_input.zip'
  data=json.loads(lock.read_bytes());ref=json.loads(reference.read_bytes())
  if data.get('status')!='source_bound_templates_not_launch_authorized' or data.get('source_ref')!='masahirotatsuta/defence-ai497' or data.get('source_version')!=1 or data.get('source_archive_sha256')!=ref['archive']['sha256']:raise ValueError('Source 497 binding mismatch')
 elif generation=='original':
  lock=H/'source_lock.json';reference=H/'source_reference.json';bundle=H/'bundles/pmix_sources.zip'
 else:raise ValueError('unknown Source generation')
 if plan['source_lock_sha256']!=sha(lock) or plan['source_reference_sha256']!=sha(reference):raise ValueError('frozen source evidence changed')
 return lock,reference,bundle


def _job(base,entry,label):
 root=base.resolve();rel=Path(entry['attempt'])
 if rel.is_absolute() or '..' in rel.parts:raise ValueError('unsafe attempt path')
 attempt=(root/rel).resolve()
 if not attempt.is_relative_to(root) or not (attempt/'job01/post_once.lock').is_file():raise ValueError('missing posted original')
 e=json.loads((attempt/'job01/execution.json').read_bytes());specfile=attempt/'audit_spec.json'
 if sha(specfile)!=entry['audit_spec_sha256'] or sha(attempt/'job01/execution.json')!=entry['execution_sha256']:raise ValueError('frozen execution evidence changed')
 spec=json.loads(specfile.read_bytes())
 if spec['kernel_ref']!='masahirotatsuta/'+e['slug'] or spec['version']!=e['version'] or (label!='sources' and e.get('role')!=label):raise ValueError('attempt identity differs')
 return {'archive':str(attempt/'job01/recovered'),'spec':spec,'output_relative':entry.get('output_relative','')}

def _jobs_for_role(base,entry,label,api_get):
 """同条件retry系譜の全原本を検査し、完了版だけを候補にする。"""
 root=base.resolve();live=root.parent;original=(root/entry['attempt']).resolve()
 _job(root,entry,label)  # 事前固定した最初の原本・ロックを必ず確認。
 sys.path.insert(0,str(live));from dispatcher import release_check
 from backend import Backend
 from settle_pair import audit_attempt
 parents={}
 for path in root.glob('*/job01/execution.json'):
  execution=json.loads(path.read_bytes());parent=execution.get('retry_of')
  if parent is not None:parents.setdefault(parent,[]).append(path.parents[1].resolve())
 queue=[original];seen=set();candidates=[];watcher=Backend()
 while queue:
  attempt=queue.pop(0)
  if attempt in seen:raise ValueError('cyclic or duplicate retry lineage')
  seen.add(attempt)
  if len(seen)>4:raise ValueError('retry lineage exceeds audit bound')
  release_check(attempt)
  execution=json.loads((attempt/'job01/execution.json').read_bytes())
  if execution.get('role')!=label:raise ValueError('retry role differs')
  result=audit_attempt(attempt,api_get,require_gpu_time=False)
  if result['remote_status']=='complete':
   candidates.append({'archive':str(attempt/'job01/recovered'),'spec':json.loads((attempt/'audit_spec.json').read_bytes()),'output_relative':entry.get('output_relative',''),'attempt':str(attempt.relative_to(root)),'inventory_sha256':result['inventory_sha256']})
  children=parents.get(str(attempt.relative_to(live)),[])
  if children:watcher.preserve_snapshot_and_post_lock({'id':str(attempt)})
  queue.extend(sorted(children,key=lambda p:(p/'job01/post_once.lock').read_text()))
 if not candidates:raise ValueError('no completed version in retry lineage')
 return candidates

def select_combination(choices,labels,validator):
 for values in itertools.product(*(choices[x] for x in labels)):
  jobs=dict(zip(labels,values))
  try:return validator(jobs),jobs
  except (ValueError,KeyError,FileNotFoundError):continue
 raise ValueError('no completed same-condition combination passed independent gate')

def checked_release(stage,plan_path):
 release_path=H.parent/'2026-11-02_pmix-live-backend/release.json'
 if not release_path.is_file():raise ValueError('pre-POST release binding missing')
 release=json.loads(release_path.read_bytes())
 if release.get('schema')!='pmix-release-v1' or release.get('launch_ready') is not True:raise ValueError('initial release invalid')
 if stage=='paired':
  if release.get('gate_plan_sha256_by_stage',{}).get('paired')!=sha(plan_path):raise ValueError('paired gate plan not bound to release')
 else:
  route_path=release_path.parent/'route_release.json'
  if not route_path.is_file():raise ValueError('route release missing')
  route=json.loads(route_path.read_bytes())
  route_plan=release_path.parent/'route_pair_plan.json';settled=release_path.parent/'independent_verification.json'
  if not route_plan.is_file() or not settled.is_file() or route.get('schema')!='pmix-route-release-v1' or route.get('launch_ready') is not True or route.get('initial_release_sha256')!=sha(release_path) or route.get('route_pair_plan_sha256')!=sha(route_plan) or route.get('initial_settlement_sha256')!=sha(settled) or route.get('all_gate_plan_sha256')!=sha(plan_path) or route.get('source_archive_sha256')!=release.get('source_archive_sha256'):raise ValueError('route gate plan not bound to release')
 return release,route if stage=='all' else None

def execute(stage,plan_path,*,api_get=fetch):
 plan_path=Path(plan_path);plan=json.loads(plan_path.read_bytes())
 if plan.get('schema')!='pmix-staged-gate-plan-v1' or stage not in ('paired','all'):raise ValueError('stage/plan invalid')
 release,route=checked_release(stage,plan_path)
 source_lock,reference_path,bundle=source_artifacts(plan);reference=json.loads(reference_path.read_bytes())
 if release.get('source_archive_sha256')!=reference['archive']['sha256']:raise ValueError('release Source SHA differs')
 base=H.parent/'2026-11-02_pmix-live-backend'/'runs';source=_job(base,plan['source'],'sources')
 if plan.get('source_generation')=='source497_v4':
  binding=json.loads(source_lock.read_bytes());attempt=Path(source['archive']).parents[1]
  if source['spec'].get('kernel_ref')!=binding['source_ref'] or source['spec'].get('version')!=binding['source_version'] or sha(attempt/'source_gate.json')!=binding['source_gate_sha256']:raise ValueError('Source 497 original receipt mismatch')
 labels=('Ctrain','Pmix') if stage=='paired' else ('Ctrain','Pmix','Pmix-route0','Pmix-route4')
 if not set(labels)<=set(plan['jobs']):raise ValueError('missing job plans')
 prior=None;prior_path=H/'paired_gate.json'
 if stage=='all':
  if not prior_path.is_file() or sha(prior_path)!=plan['paired_gate_sha256']:raise ValueError('frozen paired gate missing')
  if route.get('paired_gate_sha256')!=sha(prior_path):raise ValueError('route release paired gate differs')
  prior=json.loads(prior_path.read_bytes())
 cache={}
 def fresh(ref):
  if ref not in cache:cache[ref]=api_get(ref)
  return cache[ref]
 choices={label:_jobs_for_role(base,plan['jobs'][label],label,fresh) for label in labels}
 if prior is not None:
  for label in ('Ctrain','Pmix'):
   choices[label]=[x for x in choices[label] if x['inventory_sha256']==prior['inventory_sha256'][label]]
   if not choices[label]:raise ValueError('paired gate selected original not retained')
 result,jobs=select_combination(choices,labels,lambda selected:validate(selected,bundle,reference,stage,api_get=fresh,source_job=source,prior=prior))
 result['selected_attempt_by_role']={label:jobs[label]['attempt'] for label in labels}
 out=H/('paired_gate.json' if stage=='paired' else 'all_routes_gate.json')
 save_verified(out,result)
 return result

if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('usage: run_gates.py paired|all frozen_gate_plan.json')
 print(json.dumps(execute(sys.argv[1],sys.argv[2]),ensure_ascii=False))
