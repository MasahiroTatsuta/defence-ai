"""旧票に追加疎通を保守予約する。GPU quota照会や承認を行わない。"""
import json
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[1]
def calculate():
    prior=json.loads((ROOT/'experiments/2026-11-02_pmix-audit/budget.json').read_text())
    prior_source_reserve=8*1024**2
    extra_gpu=2400
    extra_retention=256*1024**2
    consumption=prior['gpu_total_upper_seconds']+extra_gpu
    native_prep_reserve=16*1024**2
    space=prior['total_reserved_bytes']+prior_source_reserve+native_prep_reserve+extra_retention
    return {'status':'draft_not_approved','previous_budget':'experiments/2026-11-02_pmix-audit/budget.json',
      'old_and_pmix_preparation_bytes':prior['prior_reserved_bytes']+prior_source_reserve,
      'prior_total_reserved_bytes':prior['total_reserved_bytes'],'source_preparation_additional_bytes':prior_source_reserve,
      'additional_eight_route_training_smoke_seconds':extra_gpu,
      'additional_route_receipts_and_failure_bytes':extra_retention,
      'native_preparation_candidate_and_previous_revision_bytes':native_prep_reserve,
      'gpu_total_upper_seconds':consumption,'gpu_cap_proposed_seconds':75600,
      'gpu_margin_seconds':75600-consumption,
      'retention_total_reserved_bytes':space,'retention_cap_proposed_bytes':prior['proposed_cap_bytes'],
      'retention_margin_bytes':prior['proposed_cap_bytes']-space,
      'additional_smoke_real_matches':8,'additional_smoke_min_real_updates':64,
      'performance_samples_added':0,'full_main_retry_reserved':False,
      'qualification':'2400s is proposed lease, not measured; setup, deadline, native gate and quota must be verified before launch',
      'approval':False,'launch_ready':False}
if __name__=='__main__':
    data=calculate();assert data['gpu_margin_seconds']>0 and data['retention_margin_bytes']>0
    (P/'budget.json').write_text(json.dumps(data,indent=2)+'\n');print(json.dumps(data,indent=2))
