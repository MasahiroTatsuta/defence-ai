"""全4群合格から3h×2群の予約POST・全回収・main独立gateまで接続。"""
import hashlib,json,sys,time
from pathlib import Path
from common import HERE,ROOT,OWNER,read,sha
from restart_policy import accounted_bookings
import initial_pair
from dispatcher import release_check
from kaggle_nb.gpu_reservation import booking_lock,collect,ReservationError
SRC=ROOT/'experiments/2026-11-02_pmix-gpu2-release';ROLES=('Ctrain','Pmix')
def checked_plan():
 sys.path.insert(0,str(SRC));from run_main_gate import checked_plan as check
 main,gateplan,_=check(SRC/'main_gate_plan.json')
 if (HERE/'main_pair_reservation.json').exists():raise ReservationError('main already reserved; resume monitoring')
 base=read(HERE/'release.json');plan=read(HERE/'main_pair_plan.json')
 initial_pair.check_older_originals();ledger=collect([HERE],read(HERE/'quota_initial.json'),OWNER)
 if any(x['state']!='settled' for x in accounted_bookings(ledger,HERE)):raise ReservationError('prior GPU/source attempts not all settled')
 prepared={}
 for role in ROLES:
  row=plan['jobs'][role];rel=Path(row['prepared'])
  if rel.is_absolute() or '..' in rel.parts:raise ReservationError('unsafe prepared main path')
  p=(HERE/rel).resolve()
  if not p.is_relative_to((HERE/'prepared_main').resolve()):raise ReservationError('main outside prepared area')
  for n in ('notebook.ipynb','spec.json','audit_spec.json','job01/execution.json','job01/request.json'):
   if row['sha256'].get(n)!=sha(p/n):raise ReservationError('prepared main original changed')
  effective,approval,budget,e,req=release_check(p,initial=True);spec=read(p/'spec.json');audit=read(p/'audit_spec.json');doc=read(p/'notebook.ipynb')
  cells=[hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in doc['cells']]
  if e['kind']!='main' or e['role']!=role or e['version']!=1 or e['lease_seconds']!=12880 or e['all_raw_cap_bytes']!=512*1024**2 or len(cells)!=4 or cells!=e['cell_sha256'] or cells!=audit['cell_sha256']:raise ReservationError('main role/lease/cells differ')
  if req.get('id')!=0 or req['slug']!=OWNER+'/'+e['slug'] or req.get('newTitle')!=e['slug'] or req.get('isPrivate') is not True or req.get('enableInternet') is not True or req.get('enableTpu') is not False or req.get('dockerImage')!=spec['gpu_image'] or req.get('datasetDataSources')!=audit['dataset_inputs'] or req.get('kernelDataSources')!=audit['kernel_inputs'] or audit['kernel_ref']!=req['slug'] or req.get('competitionDataSources')!=[] or req.get('modelDataSources')!=[] or req.get('language')!='python' or req.get('kernelType')!='notebook':raise ReservationError('main request/audit mismatch')
  if gateplan['jobs'][role]['execution_sha256']!=sha(p/'job01/execution.json') or gateplan['jobs'][role]['audit_spec_sha256']!=sha(p/'audit_spec.json'):raise ReservationError('main gate plan differs')
  prepared[role]=(p,e,req)
 if len({prepared[r][1]['slug'] for r in ROLES})!=2:raise ReservationError('duplicate main slug')
 # 先行4群だけを独立精算済みの既知seedとし、予定原本はSHA固定する。
 settled=read(HERE/'route_independent_verification.json');proofs={x['kernel_ref']:x for x in settled['attempts']};verified={};planned={}
 for q in (HERE/'runs').glob('*/job01/execution.json'):
  e=read(q)
  if e['kind'] in ('sources','sources_input'):continue
  proof=proofs.get(OWNER+'/'+e['slug'])
  if e['kind']!='smoke' or not proof or proof.get('execution_sha256')!=sha(q):raise ReservationError('unverified prior GPU seed original')
  verified[str(q.resolve().relative_to(ROOT.resolve()))]=proof
 for q in (HERE/'initial_pair_plan.json',HERE/'route_pair_plan.json',HERE/'main_pair_plan.json',SRC/'paired_gate_plan.json',SRC/'all_gate_plan.json',SRC/'main_gate_plan.json'):
  planned[str(q.resolve().relative_to(ROOT.resolve()))]=sha(q)
 for name in ('initial_pair_plan.json','route_pair_plan.json','main_pair_plan.json'):
  for row in read(HERE/name)['jobs'].values():
   p=HERE/row['prepared']
   for n in ('spec.json','audit_spec.json'):
    q=p/n
    if sha(q)!=row['sha256'][n]:raise ReservationError('prior/planned main spec changed')
    planned[str(q.resolve().relative_to(ROOT.resolve()))]=sha(q)
 from reserve_seed import validate
 validate(planned_files=planned,verified_runs=verified)
 return base,main,prepared
def post_pair():
 with booking_lock(HERE):
  base,main,prepared=checked_plan()
  # 先行4群・Sourceの最新APIと原票をPOST前に再監査。
  sys.path.insert(0,str(SRC));from run_gates import execute
  result=execute('all',SRC/'all_gate_plan.json')
  if sha(SRC/'all_routes_gate.json')!=main['all_routes_gate_sha256'] or result['source_archive_sha256']!=main['source_archive_sha256']:raise ReservationError('all-route re-audit differs')
  effective=dict(base,kernel_inputs=main['kernel_inputs'],input_versions=main['input_versions'])
  snap=HERE/('main_pair_preflight_'+str(time.time_ns()));snap.mkdir()
  credential=initial_pair.preflight(effective,prepared,snap,roles=ROLES,lease_seconds=25760,future_seconds=1800)
  from verify_main_inputs import verify
  proof=verify(read(SRC/'main_input_binding.json'),credential)
  if proof['status']!='all_route_inputs_bound':raise ReservationError('main Input reports not verified')
  from common import save
  save(snap/'main_input_report_verification.json',proof)
  return initial_pair.post_prepared('main',ROLES,prepared,credential)
def monitor_and_gate():
 import run
 run.main();sys.path.insert(0,str(SRC));from run_main_gate import execute
 return execute(SRC/'main_gate_plan.json')
if __name__=='__main__':raise RuntimeError('use main_supervisor for POST and continuous recovery')
