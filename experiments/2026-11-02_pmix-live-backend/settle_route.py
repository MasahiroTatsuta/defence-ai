from restart_policy import accounted_paths,accounted_bookings,delegated_names
"""全4群gate後に全原票とquotaを再監査し、初回精算票を保持したまま精算。"""
import json,os,sys,time
from decimal import Decimal
from common import HERE,ROOT,OWNER,read,sha,stamp,verified_tls
from transport import API,get,token
sys.path.insert(0,str(ROOT));from kaggle_nb.gpu_reservation import booking_lock,collect,duration,ReservationError
sys.path.insert(0,str(ROOT/'experiments/2026-11-02_pmix-gpu2-release'))
from api_attest import fetch
from run_gates import execute
from settle_pair import audit_attempt

def settle():
 with booking_lock(HERE):
  existing=HERE/'route_independent_verification.json';final=HERE/'route_quota_final.json';gate=ROOT/'experiments/2026-11-02_pmix-gpu2-release/all_routes_gate.json'
  baseline=read(HERE/'quota_initial.json')
  if existing.exists():
   proof=read(existing);ledger=collect([HERE],baseline,OWNER)
   if proof.get('all_routes_gate_sha256')!=sha(gate) or {x['kernel_ref'] for x in proof.get('attempts',[])}!={x['ref'] for x in accounted_bookings(ledger,HERE)} or any(x['state']!='settled' for x in accounted_bookings(ledger,HERE)):raise ReservationError('route settlement no longer covers every attempt')
   return proof
  if final.exists():raise ReservationError('route quota snapshot exists without settlement; inspection required')
  prior=HERE/'independent_verification.json'
  if not prior.is_file() or read(prior).get('status')!='all_submitted_versions_all_originals_independently_verified':raise ReservationError('initial settlement missing')
  result=execute('all',ROOT/'experiments/2026-11-02_pmix-gpu2-release/all_gate_plan.json')
  if result.get('status')!='all_routes_independently_verified':raise ReservationError('all-route gate incomplete')
  attempts=[audit_attempt(p.parents[1],fetch) for p in accounted_paths(HERE)]
  if not attempts or len({x['kernel_ref'] for x in attempts})!=len(attempts):raise ReservationError('duplicate or missing submitted originals')
  lower=sum((Decimal(x.get('gpu_log_elapsed_lower_bound_seconds','0')) for x in attempts),Decimal(0));verified_tls();credential=token();waiting=time.monotonic();warned=False
  while True:
   quota=get(API+'/kernels/quota',credential)
   if quota.get('quotaRefreshTime')!=baseline.get('quotaRefreshTime'):raise ReservationError('quota epoch changed')
   spent=duration(quota['gpuQuota']['timeUsed'])-duration(baseline['gpuQuota']['timeUsed'])
   if spent<0:raise ReservationError('quota counter regressed')
   if spent>=lower:break
   if not warned and time.monotonic()-waiting>=300:
    print(json.dumps({'status':'attention_required','stage':'route_quota_settlement','reason':'usage_counter_below_verified_runtime'}),flush=True);warned=True
   time.sleep(30)
  rechecked=[audit_attempt(p.parents[1],fetch) for p in accounted_paths(HERE)]
  if rechecked!=attempts:raise ReservationError('originals changed while route quota was pending')
  with final.open('x') as f:json.dump(quota,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  proof={'status':'all_submitted_versions_all_originals_independently_verified','attempts':attempts,'quota_final_sha256':sha(final),'reported_gpu_usage_seconds':str(spent),'gpu_log_elapsed_lower_bound_seconds':str(lower),'initial_settlement_sha256':sha(prior),'all_routes_gate_sha256':sha(gate),'source_archive_sha256':result['source_archive_sha256'],'recorded_utc':stamp(),'main_release':False}
  if delegated_names(HERE):proof.update(scope='fresh_id_gpu_and_recovered_source',detached_cpu_originals_not_claimed_recovered=sorted(delegated_names(HERE)),restart_policy_sha256=sha(HERE/'fresh_id_restart.json'))
  with existing.open('x') as f:json.dump(proof,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  return proof
if __name__=='__main__':print(json.dumps(settle(),ensure_ascii=False))
