"""GPUの保守予約。ローカルPOST原本を正とし、APIの一覧フラグだけでは解放しない。stdlibのみ。"""
from contextlib import contextmanager
from decimal import Decimal, ROUND_FLOOR
import fcntl
import hashlib
import json
from pathlib import Path
import re

TERMINAL = frozenset(('complete', 'error', 'cancelAcknowledged'))
CAP = 28800
class ReservationError(ValueError):
    pass

def _read(path): return json.loads(Path(path).read_bytes())
def _sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ReservationError('finite nonnegative number required')
    try: result = Decimal(str(value))
    except Exception as exc: raise ReservationError('invalid number') from exc
    if not result.is_finite() or result < 0: raise ReservationError('negative/nonfinite duration')
    return result

def duration(value):
    if not isinstance(value, dict): raise ReservationError('protobuf duration required')
    seconds, nanos = number(value.get('seconds', 0)), number(value.get('nanos', 0))
    if seconds != int(seconds) or nanos != int(nanos) or nanos >= 10**9:
        raise ReservationError('invalid duration seconds/nanos')
    return seconds + nanos / Decimal(10**9)

def key(ref, version):
    if not isinstance(ref, str) or not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_-]+', ref):
        raise ReservationError('owner/slug required')
    if type(version) is not int or version <= 0: raise ReservationError('positive saved version required')
    return ref + '|v' + str(version)

@contextmanager
def booking_lock(root):
    with (Path(root) / '.gpu_booking.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try: yield
        finally: fcntl.flock(lock, fcntl.LOCK_UN)

def cancel_prepared(execution_path):
    """POST前の予約だけを解除。受付不明/POST済みは解除しない。"""
    execution_path = Path(execution_path).resolve(); job = execution_path.parent
    if execution_path.name != 'execution.json' or job.name != 'job01' or execution_path.parents[2].name != 'runs':
        raise ReservationError('expected runs/attempt/job01/execution.json')
    with booking_lock(execution_path.parents[3]):
        if (job/'post_once.lock').exists(): raise ReservationError('posted/unknown request cannot be locally cancelled')
        _read(execution_path)
        receipt = dict(status='cancelled_before_post', execution_sha256=_sha(execution_path),
                       request_sha256=_sha(job/'request.json') if (job/'request.json').exists() else None)
        with (job/'reservation_cancelled.json').open('x') as stream:
            json.dump(receipt, stream, sort_keys=True)

def collect(roots, baseline, owner):
    """準備中/POST済み/受付不明も予約する。終端+全回収+精算証拠が揃う版だけ解放。"""
    bookings = []
    floors = [Decimal(0)]
    for root in sorted({Path(p).resolve() for p in roots}):
        root_booking_start = len(bookings)
        settled = {};last_settled_spent=Decimal(0)
        for proof_name,quota_name in (('independent_verification.json','quota_final.json'),('route_independent_verification.json','route_quota_final.json'),('main_independent_verification.json','main_quota_final.json')):
            proof_path=root/proof_name
            if not proof_path.exists():continue
            proof = _read(proof_path)
            if proof.get('status') == 'all_submitted_versions_all_originals_independently_verified':
                final_path = root / quota_name
                if _sha(final_path) != proof['quota_final_sha256']: raise ReservationError('settled quota SHA differs')
                final = _read(final_path); old = _read(root / 'quota_initial.json')
                if old['quotaRefreshTime'] != baseline['quotaRefreshTime'] or duration(old['gpuQuota']['timeUsed']) != duration(baseline['gpuQuota']['timeUsed']):
                    raise ReservationError('settlement baseline differs; never reset old usage')
                if final['quotaRefreshTime'] != old['quotaRefreshTime']: raise ReservationError('quota epoch changed')
                spent = duration(final['gpuQuota']['timeUsed'])-duration(old['gpuQuota']['timeUsed'])
                if spent < last_settled_spent or spent != number(proof['reported_gpu_usage_seconds']): raise ReservationError('settled usage differs or regressed')
                last_settled_spent=spent
                floors.append(spent)
                for item in proof['attempts']:
                    if item['remote_status'] not in TERMINAL: raise ReservationError('nonterminal settlement')
                    k = key(item['kernel_ref'], 1)
                    if k in settled and any(item.get(field)!=settled[k].get(field) for field in ('remote_status','inventory_sha256')): raise ReservationError('conflicting settlement identity')
                    settled[k] = item
        for lock in (root/'runs').glob('*/job01/post_once.lock'):
            if not (lock.parent/'execution.json').is_file():raise ReservationError('POST lock without execution ledger')
        for path in sorted((root / 'runs').glob('*/job01/execution.json')):
            e = _read(path); job = path.parent
            request_path = job / 'request.json'
            req = _read(request_path) if request_path.exists() else None
            ref = req['slug'] if req else owner + '/' + e['slug']
            k = key(ref, e['version'])
            is_gpu = e['kind'] in ('smoke', 'main')
            if e['kind'] not in ('sources', 'sources_input', 'smoke', 'main'): raise ReservationError('unknown execution kind')
            lease = e['lease_seconds']
            if type(lease) is not int or lease <= 0: raise ReservationError('positive lease required')
            if req:
                if req['enableGpu'] is not is_gpu or req['sessionTimeoutSeconds'] != lease:
                    raise ReservationError('request/execution hardware or lease differs')
                if is_gpu and req.get('machineShape') != 'NvidiaTeslaT4': raise ReservationError('unexpected GPU hardware')
            status = 'acceptance_unknown' if (job/'post_once.lock').exists() else 'prepared'
            cancellation = job/'reservation_cancelled.json'
            if cancellation.exists():
                proof_cancel = _read(cancellation)
                if ((job/'post_once.lock').exists() or proof_cancel.get('status') != 'cancelled_before_post'
                        or proof_cancel['execution_sha256'] != _sha(path)
                        or proof_cancel['request_sha256'] != (_sha(request_path) if req else None)):
                    raise ReservationError('invalid pre-POST cancellation')
                status = 'cancelled_before_post'
            if k in settled:
                item = settled[k]; arc = job/'recovered'
                if not (job/'post_once.lock').exists(): raise ReservationError('unposted settled booking')
                if _sha(arc/'inventory.json') != item['inventory_sha256']: raise ReservationError('recovery SHA differs')
                inventory = _read(arc/'inventory.json')
                for name in ('status.json', 'metadata.json'):
                    p = arc/name; pin = inventory[name]
                    if p.stat().st_size != pin['bytes'] or _sha(p) != pin['sha256']: raise ReservationError('terminal evidence differs')
                remote, meta = _read(arc/'status.json'), _read(arc/'metadata.json')
                if remote['status'] != item['remote_status'] or meta['ref'] != ref or meta['currentVersionNumber'] != e['version'] or meta['enableGpu'] is not is_gpu:
                    raise ReservationError('terminal version/hardware/status differs')
                status = 'settled'
            elif (job/'recovered/status.json').exists():
                # 終端でも未監査・未精算なら最大leaseを残す。
                if _read(job/'recovered/status.json').get('status') in TERMINAL: status = 'terminal_unsettled'
            bookings.append(dict(key=k, ref=ref, version=e['version'], gpu=is_gpu,
                lease_seconds=lease, state=status, execution=str(path)))
        # 初回・経路の各2群は、途中中断で実行票が未配置でも両群を予約する。
        for stage,roles,lease,folder in (('initial',{'Ctrain','Pmix'},3300,'prepared_pair'),('route',{'Pmix-route0','Pmix-route4'},2300,'prepared_route'),('main',{'Ctrain','Pmix'},12880,'prepared_main')):
            intent_path=root/(stage+'_pair_reservation.json')
            if not intent_path.exists():continue
            intent = _read(intent_path); plan_path = root/(stage+'_pair_plan.json')
            if intent.get('schema')!='pmix-'+stage+'-pair-reservation-v1' or not plan_path.is_file() or _sha(plan_path)!=intent.get('plan_sha256'):
                raise ReservationError('pair reservation plan mismatch')
            plan=_read(plan_path); jobs=intent.get('jobs')
            if plan.get('schema')!='pmix-'+stage+'-pair-v1' or not isinstance(jobs,list) or len(jobs)!=2 or {x.get('role') for x in jobs}!=roles:
                raise ReservationError('pair reservation malformed')
            actual={x['key'] for x in bookings[root_booking_start:]}
            for item in jobs:
                role=item['role'];row=plan.get('jobs',{}).get(role,{});rel=Path(row.get('prepared',''))
                if rel.is_absolute() or '..' in rel.parts or not (root/rel).resolve().is_relative_to((root/folder).resolve()):raise ReservationError('unsafe reserved pair path')
                epath=root/rel/'job01/execution.json';rpath=root/rel/'job01/request.json'
                if not epath.is_file() or not rpath.is_file() or _sha(epath)!=item.get('execution_sha256') or _sha(rpath)!=item.get('request_sha256') or row.get('sha256',{}).get('job01/execution.json')!=_sha(epath) or row.get('sha256',{}).get('job01/request.json')!=_sha(rpath):raise ReservationError('reserved pair original changed')
                e=_read(epath);req=_read(rpath);ref=owner+'/'+item.get('slug','')
                if e.get('role')!=role or e.get('kind')!=('main' if stage=='main' else 'smoke') or e.get('slug')!=item.get('slug') or e.get('version')!=1 or e.get('lease_seconds')!=lease or req.get('slug')!=ref or req.get('enableGpu') is not True or req.get('machineShape')!='NvidiaTeslaT4' or req.get('sessionTimeoutSeconds')!=lease:raise ReservationError('reserved pair hardware or identity differs')
                k=key(ref,1)
                if k not in actual:
                    bookings.append(dict(key=k,ref=ref,version=1,gpu=True,lease_seconds=lease,state='prepared',execution=str(epath)))
    # 同じ版を指すaliasは1つ。異なる資源条件や精算状態なら推測せず拒否する。
    unique = {}
    for row in bookings:
        k = row['key']
        if k in unique:
            if any(row[n] != unique[k][n] for n in ('gpu','lease_seconds','state')):
                raise ReservationError('conflicting duplicate booking')
        else: unique[k] = row
    return dict(bookings=list(unique.values()), settled_floor_seconds=float(max(floors)))

def assess(ledger, baseline, quota, *, new_lease_seconds, future_seconds, exclude_key=None, study_cap_seconds=CAP, cap_approval=None):
    if type(study_cap_seconds) is not int or study_cap_seconds <= 0:
        raise ReservationError('positive integer study cap required')
    if study_cap_seconds > CAP:
        if not isinstance(cap_approval,dict) or not (
            cap_approval.get('schema')=='gpu-study-cap-approval-v1'
            and cap_approval.get('scope')=='2026-10-27_o1-study'
            and cap_approval.get('approved') is True
            and type(cap_approval.get('cap_seconds')) is int
            and cap_approval['cap_seconds']==study_cap_seconds
            and isinstance(cap_approval.get('user_instruction'),str)
            and cap_approval['user_instruction'].strip()
        ):raise ReservationError('study cap increase requires explicit matching user approval')
    if quota['quotaRefreshTime'] != baseline['quotaRefreshTime']:
        raise ReservationError('quota epoch changed; carried spend must be explicitly reconciled')
    used = duration(quota['gpuQuota']['timeUsed']); initial = duration(baseline['gpuQuota']['timeUsed'])
    if used < initial: raise ReservationError('quota counter regressed below baseline')
    reserved = duration(quota['gpuQuota']['timeReserved'])
    total = duration(quota['gpuQuota']['totalTimeAllowed'])
    spent = max(used-initial, number(ledger['settled_floor_seconds']))
    pending, active = Decimal(0), []
    seen = set()
    for row in ledger['bookings']:
        if row['key'] in seen: raise ReservationError('duplicate booking not canonicalized')
        seen.add(row['key'])
        if row['key'] == exclude_key or not row['gpu'] or row['state'] in ('settled','cancelled_before_post'): continue
        pending += number(row['lease_seconds'])
        if row['state'] != 'terminal_unsettled': active.append(row['key'])
    new, future = number(new_lease_seconds), number(future_seconds)
    if new != int(new) or new <= 0: raise ReservationError('new lease must be positive integer seconds')
    # API予約の帰属明細がないので、local pendingとの重複を勝手に控除しない。
    accounted = spent+pending+reserved+new+future
    provider_available = total-(initial+spent)-reserved
    max_new = min(Decimal(study_cap_seconds)-spent-pending-reserved-future, provider_available-pending-future)
    maximum = max(0, int(max_new.to_integral_value(rounding=ROUND_FLOOR)))
    return dict(study_cap_seconds=study_cap_seconds, settled_or_reported_spent_seconds=float(spent),
        local_unsettled_full_lease_seconds=float(pending), api_reserved_seconds=float(reserved),
        api_reservation_overlap_not_proven=True, new_lease_seconds=int(new), future_seconds=float(future),
        total_upper_bound_seconds=float(accounted), provider_remaining_seconds=float(provider_available),
        max_new_lease_seconds=maximum, budget_fits=accounted<=study_cap_seconds and pending+new+future<=provider_available,
        active_gpu_booking_keys=active, concurrent_gpu_limit=1,
        concurrency_fits=not active, permitted=accounted<=study_cap_seconds and pending+new+future<=provider_available and not active)

def require(report):
    if not report['permitted']:
        raise ReservationError('GPU reservation/slot refused: '+json.dumps(report,ensure_ascii=False,sort_keys=True))
