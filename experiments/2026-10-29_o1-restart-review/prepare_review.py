"""再学習の予算比較とユーザー公開点の記録。実行枠/承認/既存票を変更しない。"""
import hashlib,json,zipfile
from decimal import Decimal
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,v):(HERE/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sec(d):return Decimal(d.get('seconds',0))+Decimal(d.get('nanos',0))/10**9
q=read(HERE/'quota_snapshot.json');used=sec(q['gpuQuota']['timeUsed']);reserved=sec(q['gpuQuota']['timeReserved']);provider=sec(q['gpuQuota']['totalTimeAllowed'])-used-reserved
assert used==Decimal('13338.334') and reserved==0
old=read(ROOT/'experiments/2026-10-29_o1-main/full_pipeline_budget.json');closed=read(ROOT/'experiments/2026-10-29_o1-cpu-plan/failed_main_settlement.json')
roots=sorted({Path(x['execution']).parents[3] for x in closed['all_gpu_ledger']['bookings']});retained=0;raw=[]
for root in roots:
 for p in (root/'runs').glob('*/job01/recovered/inventory.json'):
  inv=read(p);value=sum(v['bytes'] for v in inv.values())+p.stat().st_size;retained+=value;raw.append(dict(path=str(p.relative_to(ROOT)),sha256=sha(p),bytes_with_inventory=value))
# 転送bundleは既存台帳と同じくlocal+private Datasetの両方を計上する。
transfer=2*49159333;retained+=transfer
bounds=read(ROOT/'experiments/2026-10-24_rcap-performance-exploration/case_resource_bounds.json');jobs=read(ROOT/'experiments/2026-10-29_o1-cpu-plan/jobs.json')
components=dict(old['components'])
for phase,key in [('exploration','cpu_exploration_three_arms'),('confirmation','cpu_independent_confirmation_three_arms')]:
 components[key]=max(components[key],sum(8*1024**2+sum(bounds[c['opponent']+':'+c['color']]['case_bound_bytes'] for c in j['cards']) for j in jobs if j['phase']==phase))
base=sum(components.values())-components['gpu_smoke_and_two_three_hour_training_arms']-components['gpu_failure_and_nonresponse_retry_pool']
options=[]
for cap,smoke,recheck,main,retry,smoke_retry in [(8,3600,1800,24400,0,0),(12,3600,1800,24400,0,0),(13,3600,1800,24400,0,0),(20,3600,0,24400,24400,3600)]:
 future=smoke+recheck+main+retry+smoke_retry;total=used+future
 new_gpu_data=retained+32*1024**2+256*1024**2+1024**3
 if retry:new_gpu_data+=1024**3
 if smoke_retry or recheck:new_gpu_data+=256*1024**2
 retained_projection=base+new_gpu_data
 options.append(dict(proposed_all_attempts_cap_hours=cap,historical_used_seconds=str(used),new_smoke_seconds=smoke,diagnostic_only_retry_seconds=recheck,main_seconds=main,full_main_retry_seconds=retry,full_smoke_retry_seconds=smoke_retry,total_upper_seconds=str(total),margin_seconds=str(Decimal(cap*3600)-total),fits_proposed_time=total<=cap*3600,fits_provider_quota_at_snapshot=future<=provider,provisional_retention_bytes=retained_projection,retention_margin_bytes=10*1024**3-retained_projection,provisional_retention_fits=retained_projection<=10*1024**3,full_retry_supported=bool(retry),approved=False,launch_ready=False))
save('budget_proposal.json',dict(status='proposal_not_approval',quota_snapshot_sha256=sha(HERE/'quota_snapshot.json'),quota_epoch=q['quotaRefreshTime'],existing_study_cap_seconds=28800,existing_cap_remaining_seconds=str(Decimal(28800)-used),provider_remaining_seconds=str(provider),existing_full_budget_sha256=sha(ROOT/'experiments/2026-10-29_o1-main/full_pipeline_budget.json'),settlement_sha256=sha(ROOT/'experiments/2026-10-29_o1-cpu-plan/failed_main_settlement.json'),retained_gpu_source_api_bytes_and_transfer=retained,raw_inventories=raw,transfer_local_and_dataset_bytes=transfer,options=options,all_existing_non_gpu_components_retained=components,native_resource_gate_and_metadata_reinventory_required=True,new_seeds_and_input_binding_required=True,old_failure_counter_not_reset=True,old_stop_unchanged=True))
name='learnerr0_e30_20261029_ready.zip';previous='learnerr0_e30_20261028_ready.zip';a=ROOT/'submissions'/name;b=ROOT/'submissions'/previous
assert a.read_bytes()==b.read_bytes()
with zipfile.ZipFile(a) as z:assert z.testzip() is None and len(z.namelist())==13
save('user_public_score.json',dict(source='current_user_message',submission_name=name,reported_public_score='1517.3464242183882',server_raw_result_verified=False,server_zip_identity_verified=False,local_zip_sha256=sha(a),same_bytes_as=previous,previous_other_submission_public_score='1637.6401831728276',cross_submission_score_difference=str(Decimal('1517.3464242183882')-Decimal('1637.6401831728276')),difference_is_not_a_controlled_policy_effect=True,O1_started=False,new_actions_or_learning=0))
print(json.dumps(options,ensure_ascii=False,indent=2))
