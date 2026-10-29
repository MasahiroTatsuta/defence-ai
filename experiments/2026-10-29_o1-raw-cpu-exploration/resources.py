"""全既保持・未開始・追試・失敗時原本の動的予約とpilot後資源ゲート。"""
import copy,heapq,math
from datetime import datetime,timezone
from pathlib import Path
from common import HERE,read,save,sha


def artifact_bytes(path):
    return sum(p.stat().st_size for p in Path(path).rglob('*') if p.is_file() and '__pycache__' not in p.parts)


def ledger():
    p=HERE/'lease_adjustments.json'
    return read(p) if p.exists() and read(p)['status']=='passed' else {}


def job_bound(base,adjust=None):
    adjust=ledger() if adjust is None else adjust
    value=adjust.get('jobs',{}).get(base['id'],{});job=copy.deepcopy(base)
    assert set(value)<=set(('all_raw_lease_bytes','output_lease_bytes','failure_native_cap_bytes'))
    for key,amount in value.items():assert type(amount) is int and amount>=base[key];job[key]=amount
    return job


def reserve(spec,state,adjust=None):
    adjust=ledger() if adjust is None else adjust
    normal=normal_failure_extra=0
    extra=spec['budget'].get('prior_failed_attempt_bytes',0)
    for base in spec['jobs']:
        job=job_bound(base,adjust);item=state['jobs'][job['id']];chosen=item.get('accepted_attempt')
        if not chosen and item['attempts']:
            last=item['attempts'][-1];watch=HERE/last/'watch_state.json'
            if not watch.exists() or read(watch).get('status')!='failed':chosen=last
        if item.get('accepted_attempt'):normal+=artifact_bytes(HERE/chosen)
        else:
            normal+=job['all_raw_lease_bytes']
            if chosen:normal_failure_extra+=job['failure_extra_bytes']
        for name in item['attempts']:
            if name==chosen:continue
            path=HERE/name;inv=path/'job01/recovered/inventory.json'
            extra+=artifact_bytes(path) if inv.exists() else job['all_raw_lease_bytes']+job['failure_extra_bytes']
    b=spec['budget'];future=adjust.get('future_reserved_bytes',b['future_reserved_bytes']);assert future>=b['future_reserved_bytes']
    components=dict(baseline=b['baseline_retained_bytes'],candidate_copies=0,future=future,normal_jobs=normal,retry=max(b['retry_reserved_bytes'],extra+normal_failure_extra))
    total=sum(components.values())
    return dict(total_reserved_bytes=total,cap_bytes=b['cap_bytes'],fits=total<=b['cap_bytes'] and extra+normal_failure_extra<=b['retry_reserved_bytes'],components=components,
        normal_failure_extra_reserved_bytes=normal_failure_extra,older_attempts_reserved_bytes=extra)


def makespan(values,parallel=5,first_gate=False):
    if not values:return 0.
    initial=values[0] if first_gate else 0.;remaining=values[1:] if first_gate else values
    lanes=[0.]*parallel;heapq.heapify(lanes)
    for seconds in remaining:heapq.heappush(lanes,heapq.heappop(lanes)+seconds)
    return initial+max(lanes)


def pilot_gate(spec,state):
    return None
