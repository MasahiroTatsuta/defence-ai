"""二つのGPU枠と従来の保守累計予約を同時検査。"""
from kaggle_nb.gpu_reservation import assess,ReservationError

def assess_two(ledger,baseline,quota,*,lease_seconds,future_seconds,approval,live_gpu_refs,cap_seconds=75600):
    if not isinstance(live_gpu_refs,list) or any(not isinstance(x,str) or '/' not in x for x in live_gpu_refs) or len(set(live_gpu_refs))!=len(live_gpu_refs):
        raise ReservationError('complete unique live GPU listing required')
    report=assess(ledger,baseline,quota,new_lease_seconds=lease_seconds,future_seconds=future_seconds,study_cap_seconds=cap_seconds,cap_approval=approval)
    local={row['ref'] for row in ledger['bookings'] if row['gpu'] and row['state'] not in ('settled','cancelled_before_post','terminal_unsettled')}
    live=set(live_gpu_refs)
    # 外部稼働とローカル予約を和集合で計数。見えていない予約も枠を消費する。
    occupied=local|live
    report.update(concurrent_gpu_limit=2,active_gpu_refs=sorted(occupied),concurrency_fits=len(occupied)<2)
    report['permitted']=report['budget_fits'] and report['concurrency_fits']
    return report
