from restart_policy import accounted_paths,accounted_bookings,delegated_names
"""初回2群と全旧版を再監査し、次段階用にGPU予約を精算する。"""
import hashlib,json,math,os,sys,time
from decimal import Decimal
from pathlib import Path
from common import HERE,ROOT,OWNER,read,sha,stamp,verified_tls
from transport import API,get,token
sys.path.insert(0,str(ROOT));from kaggle_nb.gpu_reservation import booking_lock,collect,duration,ReservationError
sys.path.insert(0,str(ROOT/'experiments/2026-11-02_pmix-gpu2-release'))
from api_attest import fetch
from run_gates import execute
TERMINAL={'complete','error','cancelAcknowledged'}

def audit_attempt(attempt,api_get,*,require_gpu_time=True):
 attempt=Path(attempt);job=attempt/'job01';e=read(job/'execution.json');req=read(job/'request.json');state=read(attempt/'watch_state.json')
 if not (job/'post_once.lock').is_file() or state.get('remote_status') not in TERMINAL or state.get('all_api_recovered') is not True:raise ReservationError('attempt not terminal and fully recovered')
 if e.get('version')!=1 or req.get('slug')!=OWNER+'/'+e['slug'] or req.get('sessionTimeoutSeconds')!=e.get('lease_seconds') or req.get('enableGpu') is not (e.get('kind') in ('smoke','main')):raise ReservationError('attempt request identity/hardware differs')
 if sha(attempt/'notebook.ipynb')!=e.get('notebook_sha256') or sha(attempt/'spec.json')!=e.get('spec_sha256') or req.get('text')!=json.dumps(read(attempt/'notebook.ipynb'),ensure_ascii=False):raise ReservationError('submitted original changed')
 arc=job/'recovered';inv=read(arc/'inventory.json')
 if not inv or set(inv)!={str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p!=arc/'inventory.json'}:raise ReservationError('archive incomplete')
 for name,pin in inv.items():
  rel=Path(name);p=(arc/rel).resolve()
  if rel.is_absolute() or '..' in rel.parts or not p.is_relative_to(arc.resolve()) or not p.is_file() or p.stat().st_size!=pin['bytes'] or sha(p)!=pin['sha256']:raise ReservationError('archive original changed')
 outputs=read(arc/'output-list.json');names=[x.get('fileName') or x.get('fileNameNullable') for x in outputs]
 saved={str(Path(n).relative_to('files')) for n in inv if Path(n).parts[0]=='files'}
 if len(names)!=len(set(names)) or set(names)!=saved:raise ReservationError('all-output mismatch')
 meta=read(arc/'metadata.json');status=read(arc/'status.json')['status'];cells=read(arc/'notebook.ipynb')['cells']
 def check(m,st):
  if st!=state['remote_status'] or m.get('ref')!=req['slug'] or m.get('currentVersionNumber')!=1 or m.get('isPrivate') is not True or m.get('enableGpu') is not req['enableGpu'] or m.get('enableTpu') is not False or m.get('enableInternet') is not req['enableInternet'] or m.get('dockerImage')!=req['dockerImage'] or set(m.get('kernelDataSources',[]))!=set(req['kernelDataSources']) or m.get('datasetDataSources')!=req['datasetDataSources']:raise ReservationError('saved/live metadata differs')
 check(meta,status);live=api_get(req['slug']);check(live['metadata'],live['status'])
 cellsha=[hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in cells]
 if len(cells)!=4 or cellsha!=e['cell_sha256']:raise ReservationError('saved notebook cells differ')
 result={'kernel_ref':req['slug'],'remote_status':status,'inventory_sha256':sha(arc/'inventory.json'),'execution_sha256':sha(job/'execution.json'),'request_sha256':sha(job/'request.json')}
 if req['enableGpu']:
  log=read(arc/'kernel-log.json');times=[x.get('time') for x in log if isinstance(x,dict)]
  if not times or any(type(x) not in (int,float) or not math.isfinite(x) or x<0 for x in times):
   if require_gpu_time:raise ReservationError('GPU runtime log unavailable')
  else:result['gpu_log_elapsed_lower_bound_seconds']=str(max(Decimal(str(x)) for x in times))
 return result

def settle():
 with booking_lock(HERE):
  existing=HERE/'independent_verification.json';final=HERE/'quota_final.json'
  if existing.exists():
   proof=read(existing);baseline=read(HERE/'quota_initial.json');ledger=collect([HERE],baseline,OWNER)
   gate=ROOT/'experiments/2026-11-02_pmix-gpu2-release/paired_gate.json'
   if proof.get('paired_gate_sha256')!=sha(gate) or {x['kernel_ref'] for x in proof.get('attempts',[])}!={x['ref'] for x in accounted_bookings(ledger,HERE)} or any(x['state']!='settled' for x in accounted_bookings(ledger,HERE)):raise ReservationError('existing settlement no longer covers every attempt')
   return proof
  if final.exists():raise ReservationError('quota snapshot exists without settlement; inspection required')
  from initial_pair import check_older_originals
  check_older_originals()
  plan=ROOT/'experiments/2026-11-02_pmix-gpu2-release/paired_gate_plan.json';pair=execute('paired',plan)
  if pair.get('status')!='paired_independently_verified':raise ReservationError('paired gate incomplete')
  attempts=[audit_attempt(p.parents[1],fetch) for p in accounted_paths(HERE)]
  if not attempts or len({x['kernel_ref'] for x in attempts})!=len(attempts):raise ReservationError('duplicate or missing submitted originals')
  baseline=read(HERE/'quota_initial.json');verified_tls();credential=token()
  lower=sum((Decimal(x.get('gpu_log_elapsed_lower_bound_seconds','0')) for x in attempts),Decimal(0))
  waiting=time.monotonic();warned=False
  while True:
   quota=get(API+'/kernels/quota',credential)
   if quota.get('quotaRefreshTime')!=baseline.get('quotaRefreshTime'):raise ReservationError('quota epoch changed')
   spent=duration(quota['gpuQuota']['timeUsed'])-duration(baseline['gpuQuota']['timeUsed'])
   if spent<0:raise ReservationError('quota counter regressed')
   if spent>=lower:break
   if not warned and time.monotonic()-waiting>=300:
    print(json.dumps({'status':'attention_required','stage':'quota_settlement','reason':'usage_counter_below_verified_runtime'}),flush=True);warned=True
   time.sleep(30)
  # 待機中の改変を防ぐため、原票SHAと最新状態をもう一度照合する。
  rechecked=[audit_attempt(p.parents[1],fetch) for p in accounted_paths(HERE)]
  if rechecked!=attempts:raise ReservationError('originals changed while quota was pending')
  with final.open('x') as f:json.dump(quota,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  proof={'status':'all_submitted_versions_all_originals_independently_verified','attempts':attempts,'quota_final_sha256':sha(final),'reported_gpu_usage_seconds':str(spent),'gpu_log_elapsed_lower_bound_seconds':str(lower),'paired_gate_sha256':sha(ROOT/'experiments/2026-11-02_pmix-gpu2-release/paired_gate.json'),'source_archive_sha256':pair['source_archive_sha256'],'recorded_utc':stamp(),'main_release':False}
  if delegated_names(HERE):proof.update(scope='fresh_id_gpu_and_recovered_source',detached_cpu_originals_not_claimed_recovered=sorted(delegated_names(HERE)),restart_policy_sha256=sha(HERE/'fresh_id_restart.json'))
  path=HERE/'independent_verification.json'
  with path.open('x') as f:json.dump(proof,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  return proof
if __name__=='__main__':print(json.dumps(settle(),ensure_ascii=False))
