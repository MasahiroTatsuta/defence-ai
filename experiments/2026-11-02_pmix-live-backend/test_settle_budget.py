"""quotaが実ログ下限に追いつく前は予約を精算しない。"""
import json,tempfile,types,sys
from pathlib import Path
from common import save
import settle_pair as s
with tempfile.TemporaryDirectory() as d:
 root=Path(d).resolve();s.ROOT=root;s.HERE=root/'live';s.HERE.mkdir();gate=root/'experiments/2026-11-02_pmix-gpu2-release/paired_gate.json';save(gate,{'status':'paired_independently_verified'})
 save(s.HERE/'quota_initial.json',{'quotaRefreshTime':'epoch','gpuQuota':{'timeUsed':{'seconds':0}}})
 for i in range(2):save(s.HERE/f'runs/initial_{i}/job01/execution.json',{'kind':'smoke'})
 sys.modules['initial_pair']=types.SimpleNamespace(check_older_originals=lambda:None)
 s.execute=lambda *a:{'status':'paired_independently_verified','source_archive_sha256':'source'}
 s.audit_attempt=lambda attempt,api:{'kernel_ref':'owner/'+Path(attempt).name,'remote_status':'complete','inventory_sha256':'synthetic','gpu_log_elapsed_lower_bound_seconds':'10'}
 s.verified_tls=lambda:None;s.token=lambda:'synthetic-only'
 calls=[]
 def quota(*args):
  calls.append(1)
  if len(calls)==1:
   assert not (s.HERE/'quota_final.json').exists() and not (s.HERE/'independent_verification.json').exists()
  return {'quotaRefreshTime':'epoch','gpuQuota':{'timeUsed':{'seconds':10 if len(calls)==1 else 25}}}
 s.get=quota;s.time.sleep=lambda _:None
 proof=s.settle();assert proof['reported_gpu_usage_seconds']=='25' and proof['gpu_log_elapsed_lower_bound_seconds']=='20'
 assert len(calls)==2
 s.collect=lambda *a:{'bookings':[{'ref':'owner/initial_0','state':'settled'},{'ref':'owner/initial_1','state':'settled'}]}
 assert s.settle()==proof
print('settlement: stale quota rejected, sufficient counter recorded, identical resume accepted')
