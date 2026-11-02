"""GPU2独立Notebookの保守予約。予約値は実測後に再確認する。"""
import json
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1]
def calculate():
 prior=json.loads((ROOT/'experiments/2026-11-02_pmix-pipeline/budget_addendum.json').read_text())
 # smoke通常2群3300秒ずつ、独立route2群2300秒ずつ。
 smoke=2*3300+2*2300
 # 本学習各3h、drain420、Input100、setup900、環境300、CPU検査300、終了60。
 main_per_arm=10800+420+100+900+300+300+60
 main=2*main_per_arm
 old='39120.573';inspect=1800
 from decimal import Decimal
 total=Decimal(old)+smoke+main+inspect;cap=22*3600
 notebook_prep=1*1024**2;backend_prep=1*1024**2
 retention=prior['retention_reserved_bytes']+notebook_prep+backend_prep+128*1024**2
 return {'status':'draft_not_approved','gpu_parallel_jobs':2,'historical_gpu_seconds':old,'paired_smoke_lease_per_job_seconds':3300,'paired_smoke_jobs':2,'route_lease_per_job_seconds':2300,'route_jobs':2,'all_smoke_reserved_seconds':smoke,'main_lease_per_job_seconds':main_per_arm,'main_jobs':2,'main_reserved_seconds':main,'inspection_retry_seconds':inspect,'gpu_total_upper_seconds':str(total),'gpu_cap_proposed_seconds':cap,'gpu_margin_seconds':str(Decimal(cap)-total),'prior_retention_reserved_bytes':prior['retention_reserved_bytes'],'notebook_prep_reservation_bytes':notebook_prep,'backend_prep_reservation_bytes':backend_prep,'independent_jobs_additional_retention_bytes':128*1024**2,'retention_total_reserved_bytes':retention,'retention_cap_proposed_bytes':16*1024**3,'retention_margin_bytes':16*1024**3-retention,'main_full_retry_reserved':False,'quota_periods_counted_separately':True,'provider_quota_observed_seconds':108000,'approval':False,'launch_ready':False,'note':'Each lease includes per-Notebook environment and CPU verification; assumptions must be checked against real timings, outputs and all future reservations.'}
if __name__=='__main__':
 v=calculate();assert float(v['gpu_margin_seconds'])>0 and v['retention_margin_bytes']>0;(H/'parallel_budget.json').write_text(json.dumps(v,indent=2)+'\n');print(json.dumps(v,indent=2))
