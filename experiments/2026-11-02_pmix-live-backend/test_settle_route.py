"""4群gate後の精算は前段原本を維持し、quota反映を待つ。"""
import tempfile
from pathlib import Path
from common import save
import settle_route as s
with tempfile.TemporaryDirectory() as d:
 root=Path(d).resolve();s.ROOT=root;s.HERE=root/'live';s.HERE.mkdir();gate=root/'experiments/2026-11-02_pmix-gpu2-release/all_routes_gate.json';save(gate,{'status':'all_routes_independently_verified'})
 save(s.HERE/'quota_initial.json',{'quotaRefreshTime':'epoch','gpuQuota':{'timeUsed':{'seconds':0}}});save(s.HERE/'independent_verification.json',{'status':'all_submitted_versions_all_originals_independently_verified','original':'preserved'});initial=(s.HERE/'independent_verification.json').read_bytes()
 for i in range(4):save(s.HERE/f'runs/job{i}/job01/execution.json',{'kind':'smoke'})
 s.execute=lambda *a:{'status':'all_routes_independently_verified','source_archive_sha256':'source'}
 s.audit_attempt=lambda attempt,api:{'kernel_ref':'owner/'+Path(attempt).name,'remote_status':'complete','inventory_sha256':'synthetic','gpu_log_elapsed_lower_bound_seconds':'10'}
 s.verified_tls=lambda:None;s.token=lambda:'synthetic-only';calls=[]
 def quota(*args):
  calls.append(1);return {'quotaRefreshTime':'epoch','gpuQuota':{'timeUsed':{'seconds':10 if len(calls)==1 else 50}}}
 s.get=quota;s.time.sleep=lambda _:None
 proof=s.settle();assert len(calls)==2 and proof['reported_gpu_usage_seconds']=='50' and proof['gpu_log_elapsed_lower_bound_seconds']=='40' and (s.HERE/'independent_verification.json').read_bytes()==initial
 s.collect=lambda *a:{'bookings':[{'ref':'owner/job'+str(i),'state':'settled'} for i in range(4)]}
 assert s.settle()==proof
print('route settlement: quota delay handled; initial proof retained; identical resume accepted')
