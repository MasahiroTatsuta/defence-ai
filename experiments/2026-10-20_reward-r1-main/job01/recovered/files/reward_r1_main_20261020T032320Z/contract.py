"""R0/R1本学習の予算・時計・保存選択。stdlibのみ。"""
import math

TOTAL = 28800
ARM_SECONDS = 10800
READY_SECONDS = 120
DRAIN_SECONDS = 300
VERIFY_SECONDS = 1200
CLOSE_SECONDS = 60
SMOKE_SECONDS = 1800
PAIR_MINIMUM = 2 * (READY_SECONDS + ARM_SECONDS + DRAIN_SECONDS) + VERIFY_SECONDS + CLOSE_SECONDS
TERMINAL = {'complete', 'error', 'cancelAcknowledged'}


def seconds(value):
    result = value.get('seconds', 0) + value.get('nanos', 0) / 1e9
    if not math.isfinite(result) or result < 0:
        raise ValueError('invalid quota duration')
    return result


def budget(baseline, current):
    if baseline['quotaRefreshTime'] != current['quotaRefreshTime']:
        raise ValueError('GPU quota refresh changed; retain old accounting and review budget')
    used = seconds(current['gpuQuota']['timeUsed'])
    prior = used - seconds(baseline['gpuQuota']['timeUsed'])
    if prior < 0 or seconds(current['gpuQuota'].get('timeReserved', {})) != 0:
        raise ValueError('GPU accounting reversed or reserved')
    remaining = math.floor(TOTAL - prior)
    if remaining < PAIR_MINIMUM + SMOKE_SECONDS:
        raise ValueError('insufficient cumulative budget for full smoke and both 3h arms')
    if seconds(current['gpuQuota']['totalTimeAllowed']) - used < remaining:
        raise ValueError('insufficient live GPU quota')
    return dict(total_seconds=TOTAL, already_used_seconds=prior, execution_budget_seconds=remaining,
                quota_refresh=current['quotaRefreshTime'], observed_quota_used_seconds=used,
                main_seconds_per_arm=ARM_SECONDS, drain_seconds_per_arm=DRAIN_SECONDS,
                fresh_smoke_seconds=SMOKE_SECONDS, pair_minimum_seconds=PAIR_MINIMUM,
                max_setup_before_smoke_seconds=remaining - CLOSE_SECONDS - SMOKE_SECONDS - PAIR_MINIMUM)


def duration(clock, expected):
    start, end = clock['t0'], clock['deadline']
    if not all(math.isfinite(x) for x in (start, end)):
        raise ValueError('nonfinite barrier')
    error = abs((end - start) - expected)
    if error > 2 * (math.ulp(start) + math.ulp(end)):
        raise ValueError('training duration changed')
    return end - start


def select(entries, clock):
    limit = duration(clock, ARM_SECONDS)
    valid = [r for r in entries if r['eligible'] is True and math.isfinite(r['elapsed_seconds'])
             and 0 <= r['elapsed_seconds'] <= limit]
    if not valid:
        raise ValueError('no eligible atomic checkpoint')
    chosen = max(valid, key=lambda r: (r['optimizer_updates'], r['epoch']))
    if chosen['optimizer_updates'] < 1000 or chosen['epoch'] < 3:
        raise ValueError('selected checkpoint below 1000 updates/3 epochs')
    return chosen


def verify_final_budget(baseline, current, expected_refresh):
    consumed = seconds(current['gpuQuota']['timeUsed']) - seconds(baseline['gpuQuota']['timeUsed'])
    if (baseline['quotaRefreshTime'] != expected_refresh or current['quotaRefreshTime'] != expected_refresh
            or not 0 <= consumed <= TOTAL or seconds(current['gpuQuota'].get('timeReserved', {})) != 0):
        raise ValueError('final cumulative GPU budget unresolved/exceeded')
    return consumed


def require_prior_jobs_terminal(statuses):
    active = [name for name, value in statuses.items() if value['status'] not in TERMINAL]
    if active:
        raise ValueError('prior R1 attempt still owns unresolved GPU budget; cannot reserve a full new 3h pair: '+', '.join(active))
