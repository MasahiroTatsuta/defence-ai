"""Pmix本学習の全回収・独立精算を再検査し、CPU公開用の2群原票を束縛。"""
import json,subprocess,sys
from common import HERE,ROOT,read,save,sha,stamp
LIVE=ROOT/'experiments/2026-11-02_pmix-live-backend';SRC=ROOT/'experiments/2026-11-02_pmix-gpu2-release'
def close():
 done=read(LIVE/'main_completion.json');settled=read(LIVE/'main_independent_verification.json')
 assert done['status']=='main_recovered_verified_and_settled' and done['main_gate_sha256']==sha(SRC/'main_gate.json')==settled['main_gate_sha256']
 code="import json,sys;sys.path.insert(0,sys.argv[1]);from run_main_gate import execute;from pathlib import Path;print(json.dumps(execute(Path(sys.argv[1])/'main_gate_plan.json')))"
 r=subprocess.run([sys.executable,'-B','-c',code,str(SRC)],cwd=ROOT,capture_output=True,text=True)
 if r.returncode:raise RuntimeError('Pmix main re-audit failed; see retained main raw originals')
 gate=json.loads(r.stdout);assert gate==read(SRC/'main_gate.json') and gate['status']=='main_independently_verified_not_performance_selected'
 arms={};roots={};native_sha={};inventory_sha={};refs={}
 for role in ('Ctrain','Pmix'):
  a=LIVE/'runs'/gate['selected_attempt_by_role'][role];arc=a/'job01/recovered';files=list((arc/'files').rglob('native_verification.json'));assert len(files)==1;native=files[0];report=read(native);pin=report['arms'][role]
  assert report['status']=='passed' and report['mode']=='main' and pin['strict_cpu_load'] is True and pin['checkpoint_sha256']==gate['checkpoint_sha256'][role] and sha(native.parent/pin['checkpoint'])==pin['checkpoint_sha256']
  arms[role]=pin;roots[role]=str(native.parent.resolve());native_sha[role]=sha(native);inventory_sha[role]=sha(arc/'inventory.json');refs[role]=gate['selected_kernel_ref_by_role'][role]
 proof=dict(status='all_main_originals_verified',kernel_refs_by_arm=refs,native_roots_by_arm=roots,native_verification_sha256_by_arm=native_sha,archive_inventory_sha256_by_arm=inventory_sha,arms=arms,main_gate_sha256=sha(SRC/'main_gate.json'),main_settlement_sha256=sha(LIVE/'main_independent_verification.json'),source_archive_sha256=gate['source_archive_sha256'])
 save(HERE/'main_proof.json',proof)
 save(HERE/'all_gpu_settlement.json',dict(status='all_fresh_gpu_originals_settled',historical_carry_seconds='39120.573',reported_new_epoch_gpu_seconds=settled['reported_gpu_usage_seconds'],old_spending_not_reset=True,study_cap_seconds=79200,main_settlement_sha256=sha(LIVE/'main_independent_verification.json'),old_cpu_not_claimed_recovered=settled.get('detached_cpu_originals_not_claimed_recovered',[]),at=stamp()))
 budget=read(LIVE/'budget.json');m=1024**2
 comps=dict(cpu_exploration_three_arms=1007952461,cpu_independent_confirmation_three_arms=2244054526,cpu_failure_and_nonresponse_retry_pool=128*m,native_measurement_and_resource_diagnostics=512*m,final_selected_zip_cpu_offline_seven=128*m,final_two_zip_copies=128*m,new_inventory_and_protocol_metadata=256*m,two_candidate_input_zips=128*m)
 comps['all_preexisting_and_gpu_reservations_retained']=budget['total_reserved_bytes']-sum(comps.values());assert comps['all_preexisting_and_gpu_reservations_retained']>0
 full=dict(status='all_gpu_recovered_full_future_reserved',components=comps,total_reserved_bytes=sum(comps.values()),cap_bytes=16*1024**3,gpu_study_cap_seconds=79200,all_prior_gpu_failed_originals_retained=True,all_gpu_settlement_sha256=sha(HERE/'all_gpu_settlement.json'),main_proof_sha256=sha(HERE/'main_proof.json'),parent_budget_sha256=sha(LIVE/'budget.json'),launch_ready=False)
 assert full['total_reserved_bytes']==budget['total_reserved_bytes']<=full['cap_bytes'];save(HERE/'full_future_budget.json',full)
 return proof
if __name__=='__main__':print(json.dumps(close(),ensure_ascii=False))
