"""週跨ぎ時: 旧研究消費と新provider quotaを別々に検査する。"""
from decimal import Decimal
from kaggle_nb.gpu_reservation import duration,number,ReservationError

def assess(ledger,quota,*,expected_epoch,carry_seconds,lease_seconds,future_seconds,approval,live_gpu_refs,cap_seconds=75600):
    if not isinstance(approval,dict) or not (approval.get('schema')=='gpu-study-cap-approval-v1' and approval.get('scope')=='2026-10-27_o1-study' and approval.get('approved') is True and approval.get('cap_seconds')==cap_seconds and isinstance(approval.get('user_instruction'),str) and approval['user_instruction'].strip()):raise ReservationError('matching user approval required')
    if quota.get('quotaRefreshTime')!=expected_epoch:raise ReservationError('new quota epoch not reconciled')
    if not isinstance(live_gpu_refs,list) or len(set(live_gpu_refs))!=len(live_gpu_refs) or any(not isinstance(v,str) or '/' not in v for v in live_gpu_refs):raise ReservationError('complete live GPU listing required')
    carry=number(carry_seconds);used=duration(quota['gpuQuota']['timeUsed']);reserved=duration(quota['gpuQuota']['timeReserved']);total=duration(quota['gpuQuota']['totalTimeAllowed']);lease=number(lease_seconds);future=number(future_seconds)
    if lease!=int(lease) or lease<=0:raise ReservationError('positive integer lease required')
    pending=Decimal(0);active=set();seen=set()
    for row in ledger['bookings']:
        if row['key'] in seen:raise ReservationError('duplicate booking')
        seen.add(row['key'])
        if not row['gpu'] or row['state'] in ('settled','cancelled_before_post'):continue
        pending+=number(row['lease_seconds'])
        if row['state']!='terminal_unsettled':active.add(row['ref'])
    # 新週の全使用は、他者/他研究との帰属が不明なため研究消費に保守加算する。
    epoch_floor=number(ledger['settled_floor_seconds']);current=max(used,epoch_floor)
    study_upper=carry+current+pending+reserved+lease+future
    provider_need=pending+reserved+lease+future
    provider_left=total-used
    occupied=active|set(live_gpu_refs)
    budget=study_upper<=cap_seconds and provider_need<=provider_left
    return {'historical_carry_seconds':float(carry),'current_epoch_usage_upper_seconds':float(current),
        'local_pending_seconds':float(pending),'api_reserved_seconds':float(reserved),'new_lease_seconds':float(lease),
        'future_seconds':float(future),'study_total_upper_seconds':float(study_upper),'study_cap_seconds':cap_seconds,
        'provider_available_before_reservations_seconds':float(provider_left),'provider_need_seconds':float(provider_need),
        'active_gpu_refs':sorted(occupied),'concurrent_gpu_limit':2,'budget_fits':budget,
        'concurrency_fits':len(occupied)<2,'permitted':budget and len(occupied)<2,
        'api_local_reservation_overlap_not_deducted':True}
