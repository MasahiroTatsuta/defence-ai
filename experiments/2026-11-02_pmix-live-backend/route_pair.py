from restart_policy import accounted_paths,accounted_bookings
"""初回2群の独立gate・精算後、経路2群を予約し全4群gateまで監視。"""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
from common import HERE,ROOT,OWNER,read,sha
import initial_pair
from dispatcher import release_check
sys.path.insert(0,str(ROOT));from kaggle_nb.gpu_reservation import booking_lock,collect,ReservationError
SRC=ROOT/'experiments/2026-11-02_pmix-gpu2-release';ROLES=('Pmix-route0','Pmix-route4');FUTURE_SECONDS=27560
def checked_plan():
 paths=[HERE/n for n in ('release.json','route_release.json','route_pair_plan.json','independent_verification.json','quota_initial.json','source_gate.json')]
 pair=SRC/'paired_gate.json';paired_plan=SRC/'paired_gate_plan.json';all_plan=SRC/'all_gate_plan.json'
 if not all(x.is_file() for x in paths+[pair,paired_plan,all_plan]):raise ReservationError('route release/gates/settlement missing')
 if (HERE/'route_pair_reservation.json').exists():raise ReservationError('route pair already reserved; resume monitoring')
 base,route,plan,settled,baseline,source=map(read,paths)
 if base.get('schema')!='pmix-release-v1' or base.get('launch_ready') is not True or route.get('schema')!='pmix-route-release-v1' or route.get('launch_ready') is not True or route.get('initial_release_sha256')!=sha(paths[0]) or route.get('paired_gate_sha256')!=sha(pair) or route.get('initial_settlement_sha256')!=sha(paths[3]) or route.get('route_pair_plan_sha256')!=sha(paths[2]) or route.get('all_gate_plan_sha256')!=sha(all_plan) or route.get('future_gpu_seconds')!=FUTURE_SECONDS:raise ReservationError('route release binding differs')
 if plan.get('schema')!='pmix-route-pair-v1' or set(plan.get('jobs',{}))!=set(ROLES) or read(pair).get('status')!='paired_independently_verified' or settled.get('paired_gate_sha256')!=sha(pair):raise ReservationError('initial paired gate or route plan invalid')
 initial_pair.check_older_originals();ledger=collect([HERE],baseline,OWNER)
 if not ledger['bookings'] or any(x['state']!='settled' for x in accounted_bookings(ledger,HERE)):raise ReservationError('prior submitted versions not settled')
 prepared={}
 for role in ROLES:
  row=plan['jobs'][role];rel=Path(row['prepared'])
  if rel.is_absolute() or '..' in rel.parts:raise ReservationError('unsafe prepared route path')
  a=(HERE/rel).resolve()
  if not a.is_relative_to((HERE/'prepared_route').resolve()):raise ReservationError('route outside prepared area')
  for name in ('notebook.ipynb','spec.json','audit_spec.json','job01/execution.json','job01/request.json'):
   if row['sha256'].get(name)!=sha(a/name):raise ReservationError('prepared route original changed')
  r,approval,budget,e,req=release_check(a,initial=True);spec=read(a/'spec.json');audit=read(a/'audit_spec.json');cells=read(a/'notebook.ipynb')['cells']
  hashes=[hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in cells]
  if budget.get('total_reserved_bytes',0)<17022303870 or e.get('role')!=role or e.get('lease_seconds')!=2300 or e.get('all_raw_cap_bytes')!=128*1024**2 or e.get('version')!=1 or len(cells)!=4 or e.get('cell_sha256')!=hashes or audit.get('cell_sha256')!=hashes:raise ReservationError('route role/lease/cells/cap differs')
  if req.get('id')!=0 or req.get('slug')!=OWNER+'/'+e['slug'] or req.get('newTitle')!=e['slug'] or req.get('isPrivate') is not True or req.get('enableTpu') is not False or req.get('enableInternet') is not True or req.get('language')!='python' or req.get('kernelType')!='notebook' or req.get('competitionDataSources')!=[] or req.get('modelDataSources')!=[] or req.get('sessionTimeoutSeconds')!=2300 or req.get('dockerImage')!=spec.get('gpu_image') or audit.get('kernel_ref')!=req['slug'] or audit.get('version')!=1 or audit.get('docker_image')!=req['dockerImage'] or audit.get('kernel_inputs')!=req.get('kernelDataSources') or audit.get('dataset_inputs')!=req.get('datasetDataSources') or audit.get('internet') is not True or audit.get('source_archive_sha256')!=base['source_archive_sha256']:raise ReservationError('route request/audit mismatch')
  prepared[role]=(a,e,req)
 if len({prepared[r][1]['slug'] for r in ROLES})!=2:raise ReservationError('duplicate route slug')
 # 初回の実行原票は独立gateのSHAに一致する場合だけ既知seedとして認める。
 paired=read(paired_plan);pair_result=read(pair);verified={};planned={}
 proofs={x['kernel_ref']:x for x in settled.get('attempts',[])}
 for q in (HERE/'runs').glob('*/job01/execution.json'):
  e=read(q)
  if e.get('kind') in ('sources','sources_input'):continue
  if e.get('kind')!='smoke' or e.get('role') not in ('Ctrain','Pmix'):raise ReservationError('unexpected pre-route GPU attempt')
  proof=proofs.get(OWNER+'/'+e['slug'])
  if not proof or proof.get('execution_sha256')!=sha(q):raise ReservationError('pre-route execution not independently settled')
  verified[str(q.resolve().relative_to(ROOT.resolve()))]=proof
 for q in (HERE/'initial_pair_plan.json',paired_plan,paths[2],all_plan):planned[str(q.resolve().relative_to(ROOT.resolve()))]=sha(q)
 for planfile in (HERE/'initial_pair_plan.json',paths[2]):
  for row in read(planfile)['jobs'].values():
   a=(HERE/row['prepared']).resolve()
   for name in ('spec.json','audit_spec.json'):
    q=a/name
    if row['sha256'][name]!=sha(q):raise ReservationError('prior/planned spec changed')
    planned[str(q.relative_to(ROOT.resolve()))]=sha(q)
 sys.path.insert(0,str(SRC));from reserve_seed import validate
 validate(planned_files=planned,verified_runs=verified)
 return base,route,prepared

def post_pair():
 with booking_lock(HERE):
  base,route,prepared=checked_plan()
  sys.path.insert(0,str(SRC));from source_gate import verify
  from api_attest import fetch
  source=HERE/'runs/source_input_defence-ai497';actual=verify(source/'job01/recovered',read(source/'audit_spec.json'),read(SRC/'source_input_reference.json'),fetch)
  if actual!=read(HERE/'source_gate.json'):raise ReservationError('Source gate changed')
  snap=HERE/('route_pair_preflight_'+str(time.time_ns()));snap.mkdir(exist_ok=False)
  credential=initial_pair.preflight(base,prepared,snap,roles=ROLES,lease_seconds=4600,future_seconds=FUTURE_SECONDS)
  return initial_pair.post_prepared('route',ROLES,prepared,credential)

def monitor_and_gate():
 import run
 run.main();sys.path.insert(0,str(SRC));from run_gates import execute
 result=execute('all',SRC/'all_gate_plan.json')
 print(json.dumps({'status':'all_routes_independently_verified','gate':result['status']}),flush=True)
 return result
if __name__=='__main__':raise RuntimeError('use pipeline_supervisor for continuous monitoring')
