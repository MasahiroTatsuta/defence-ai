"""本学習gate後の精算は前段原本を維持し、quota反映を待つ。"""
import tempfile
from pathlib import Path
from common import save
import settle_main as s
with tempfile.TemporaryDirectory() as d:
 root=Path(d).resolve();s.ROOT=root;s.HERE=root/'live';s.HERE.mkdir();gate=root/'experiments/2026-11-02_pmix-gpu2-release/main_gate.json';save(gate,{'status':'main_independently_verified_not_performance_selected'})
 save(s.HERE/'quota_initial.json',{'quotaRefreshTime':'epoch','gpuQuota':{'timeUsed':{'seconds':0}}});save(s.HERE/'route_independent_verification.json',{'status':'all_submitted_versions_all_originals_independently_verified','original':'preserved'});initial=(s.HERE/'route_independent_verification.json').read_bytes()
 for i in range(6):save(s.HERE/f'runs/job{i}/job01/execution.json',{'kind':'smoke'})
 s.execute=lambda *a:{'status':'main_independently_verified_not_performance_selected','source_archive_sha256':'source'}
 s.audit_attempt=lambda attempt,api:{'kernel_ref':'owner/'+Path(attempt).name,'remote_status':'complete','inventory_sha256':'synthetic','gpu_log_elapsed_lower_bound_seconds':'10'}
 s.verified_tls=lambda:None;s.token=lambda:'synthetic-only';calls=[]
 def quota(*args):
  calls.append(1);return {'quotaRefreshTime':'epoch','gpuQuota':{'timeUsed':{'seconds':10 if len(calls)==1 else 70}}}
 s.get=quota;s.time.sleep=lambda _:None
 proof=s.settle();assert len(calls)==2 and proof['reported_gpu_usage_seconds']=='70' and proof['gpu_log_elapsed_lower_bound_seconds']=='60' and (s.HERE/'route_independent_verification.json').read_bytes()==initial
 s.collect=lambda *a:{'bookings':[{'ref':'owner/job'+str(i),'state':'settled'} for i in range(6)]}
 assert s.settle()==proof
print('main settlement: quota delay handled; prior route proof retained; identical resume accepted')
