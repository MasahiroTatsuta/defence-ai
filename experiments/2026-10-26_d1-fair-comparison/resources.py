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
    normal=extra=normal_failure_extra=0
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
    return dict(total_reserved_bytes=total,cap_bytes=b['cap_bytes'],fits=total<=b['cap_bytes'],components=components,
        normal_failure_extra_reserved_bytes=normal_failure_extra,older_attempts_reserved_bytes=extra)


def makespan(values,parallel=5,first_gate=False):
    if not values:return 0.
    initial=values[0] if first_gate else 0.;remaining=values[1:] if first_gate else values
    lanes=[0.]*parallel;heapq.heapify(lanes)
    for seconds in remaining:heapq.heappush(lanes,heapq.heappop(lanes)+seconds)
    return initial+max(lanes)


def pilot_gate(spec,state):
    target=HERE/'pilot_resource_gate.json'
    if target.exists():return read(target)
    pilots=[j for j in spec['jobs'] if j['kind']=='pilot']
    if not all(state['jobs'][j['id']].get('accepted_attempt') for j in pilots):return None
    bounds=read(HERE/'case_resource_bounds.json');fixed=read(HERE/'initial_resource_data.json')['fixed_per_job_bound_bytes'];observed=[];fixed_values=[]
    for job in pilots:
        attempt=HERE/state['jobs'][job['id']]['accepted_attempt'];report=read(attempt/'job01/recovery_report.json');root=Path(report['run_root']);case_sum=0
        for card in job['cards']:
            path=root/card['card_id'];size=artifact_bytes(path);case_sum+=size;seconds=read(path/'parent_wall.json')['seconds'];key=card['opponent']+':'+card['color']
            bounds[key]['case_bound_bytes']=max(bounds[key]['case_bound_bytes'],math.ceil(size*1.5))
            bounds[key]['case_bound_seconds']=max(bounds[key]['case_bound_seconds'],seconds*1.5)
            bounds[key]['D1_native_measured']=True
            observed.append(dict(card_id=card['card_id'],opponent=card['opponent'],color=card['color'],variant=card['variant'],case_bytes=size,parent_seconds=seconds))
        fixed_values.append(artifact_bytes(attempt)-case_sum)
    fixed=max(fixed,math.ceil(max(fixed_values)*1.5)+2*1024**2)
    adjustments={}
    for base in spec['jobs']:
        amount=max(base['all_raw_lease_bytes'],sum(bounds[c['opponent']+':'+c['color']]['case_bound_bytes'] for c in base['cards'])+fixed)
        adjustments[base['id']]=dict(all_raw_lease_bytes=amount,output_lease_bytes=amount-3*1024**2,failure_native_cap_bytes=amount+base['failure_extra_bytes']-3*1024**2)
    confirm=[j for j in read(HERE/'full_design_jobs.json') if j['phase']=='confirmation']
    future_confirm=sum(sum(bounds[c['opponent']+':'+c['color']]['case_bound_bytes'] for g in j['groups'] for c in g)+fixed for j in confirm)
    adjust=dict(status='passed',jobs=adjustments,future_reserved_bytes=future_confirm+128*1024**2,source_plan_sha256=spec['plan_sha256'])
    reservation=reserve(spec,state,adjust)
    def seconds(job):return 900+sum(bounds[c['opponent']+':'+c['color']]['case_bound_seconds'] for c in job['cards'])
    main=[j for j in spec['jobs'] if j['kind']=='main'];guard=[j for j in spec['jobs'] if j['kind']=='guard']
    elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(spec['original_stage_started_utc'])).total_seconds()
    remaining_hours=(makespan([seconds(j) for j in main],first_gate=True)+makespan([seconds(j) for j in guard]))/3600
    confirm_hours=0.
    for stage in ('main','guard'):
        js=[j for j in confirm if j['stage']==stage]
        values=[900+sum(bounds[c['opponent']+':'+c['color']]['case_bound_seconds'] for g in j['groups'] for c in g) for j in js]
        confirm_hours+=makespan(values,first_gate=True)/3600
    good=reservation['fits'] and elapsed/3600+remaining_hours<=24 and confirm_hours<=48
    value=dict(status='passed' if good else 'not_passed',verified_pilot_matches=sum(len(j['cards']) for j in pilots),all_ten_opponent_color_conditions_measured=all(v.get('D1_native_measured') for v in bounds.values()),
        reservation=reservation,bounds=bounds,fixed_with_protocol_bound_bytes=fixed,observed=observed,
        elapsed_exploration_hours=elapsed/3600,remaining_exploration_forecast_hours=remaining_hours,confirmation_forecast_hours=confirm_hours,
        future_confirmation_reserved_bytes=future_confirm,declared_limits_preserved=True,diagnostic_or_pilot_scores_used_for_gate=False)
    if good:save(HERE/'lease_adjustments.json',adjust)
    save(target,value);return value
