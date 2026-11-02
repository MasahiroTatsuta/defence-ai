"""実API・GPU無使用でmonitor backendの拒否/予約/回収境界を検査。"""
import ast,copy,json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];sys.path.insert(0,str(ROOT))
from gpu_two import assess_two
from kaggle_nb.gpu_reservation import ReservationError
for p in H.glob('*.py'):ast.parse(p.read_text(),feature_version=(3,10))
base={'quotaRefreshTime':'q','gpuQuota':{'timeUsed':{'seconds':0},'timeReserved':{'seconds':0},'totalTimeAllowed':{'seconds':100000}}}
approval={'schema':'gpu-study-cap-approval-v1','scope':'2026-10-27_o1-study','approved':True,'cap_seconds':75600,'user_instruction':'synthetic'}
ledger={'settled_floor_seconds':0,'bookings':[]}
def check(live,ap=approval,quota=base):return assess_two(ledger,base,quota,lease_seconds=100,future_seconds=100,approval=ap,live_gpu_refs=live)
assert check(['test/a'])['permitted'] and not check(['test/a','test/b'])['permitted']
try:check([],ap={'approved':False});raise AssertionError('unapproved GPU cap accepted')
except ReservationError:pass
stale=copy.deepcopy(base);stale['quotaRefreshTime']='different'
try:check([],quota=stale);raise AssertionError('quota epoch change accepted')
except ReservationError:pass
start=subprocess.run([sys.executable,str(H/'run.py')],capture_output=True,text=True)
assert start.returncode!=0 and 'release not approved or complete' in start.stderr
for script in [H/'test_backend.py',ROOT/'experiments/2026-11-02_pmix-notebook-runner/test_monitor.py',ROOT/'experiments/2026-11-02_pmix-notebook-runner/test_recovery.py',ROOT/'experiments/2026-11-02_pmix-notebook-runner/test_integration.py']:
 subprocess.run([sys.executable,str(script)],check=True)
print('PASS: GPU2 reservations/approval/quota rollover, fail-closed startup, backend, monitor and all-recovery mocks')
from gpu_two_epoch import assess as epoch_assess
q={'quotaRefreshTime':'new','gpuQuota':{'timeUsed':{'seconds':0},'timeReserved':{'seconds':0},'totalTimeAllowed':{'seconds':108000}}}
r=epoch_assess({'settled_floor_seconds':0,'bookings':[]},q,expected_epoch='new',carry_seconds='39120.573',lease_seconds=6900,future_seconds=26200,approval=dict(approval,cap_seconds=79200),live_gpu_refs=[],cap_seconds=79200)
assert abs(r['study_total_upper_seconds']-72220.573)<1e-6 and r['permitted']
q['gpuQuota']['timeUsed']={'seconds':8000}
assert not epoch_assess({'settled_floor_seconds':0,'bookings':[]},q,expected_epoch='new',carry_seconds='39120.573',lease_seconds=6900,future_seconds=26200,approval=dict(approval,cap_seconds=79200),live_gpu_refs=[],cap_seconds=79200)['budget_fits']
print('PASS: previous-period study carry and current provider quota remain separate')
from decimal import Decimal
from parallel_budget import calculate
b=calculate()
assert Decimal(b['gpu_total_upper_seconds'])==Decimal('77880.573') and Decimal(b['gpu_margin_seconds'])==Decimal('1319.427')
assert b['retention_total_reserved_bytes']==16787422846 and b['retention_margin_bytes']==392446338
r=epoch_assess({'settled_floor_seconds':0,'bookings':[]},{'quotaRefreshTime':'new','gpuQuota':{'timeUsed':{'seconds':0},'timeReserved':{'seconds':0},'totalTimeAllowed':{'seconds':108000}}},expected_epoch='new',carry_seconds='39120.573',lease_seconds=3300,future_seconds=35460,approval=dict(approval,cap_seconds=79200),live_gpu_refs=['test/a','test/b'],cap_seconds=79200)
assert not r['concurrency_fits'] and not r['permitted']
for name in ('test_monitor_backend.py','test_split.py','test_split_audit.py','test_notebooks.py'):
 subprocess.run([sys.executable,str(H/name)],check=True)
print('PASS: 22h parallel reservation arithmetic, 16GiB retention, two-live-GPU rejection, split audits and notebook guards')
