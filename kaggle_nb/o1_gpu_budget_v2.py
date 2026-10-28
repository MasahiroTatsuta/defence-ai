"""O1全8hを維持し、実測4回を根拠にmain構築上限を900秒へ制限。"""
from decimal import Decimal

MAIN_COMPONENTS = dict(input_and_bookkeeping=100, setup=900, environment=300,
                       two_training_arms=2*11220, final_checks_and_drain=600, platform_exit=60)
MAIN_LEASE = sum(MAIN_COMPONENTS.values())
SMOKE_LEASE = 2400
CAP = 28800


def plan(spent):
    spent=Decimal(str(spent))
    if not spent.is_finite() or spent<0:raise ValueError('invalid cumulative spend')
    total=spent+SMOKE_LEASE+MAIN_LEASE
    return dict(cap_seconds=CAP,cumulative_spent_seconds=float(spent),smoke_lease_seconds=SMOKE_LEASE,
        main_lease_seconds=MAIN_LEASE,main_components=MAIN_COMPONENTS.copy(),
        main_training_per_arm_seconds=10800,main_arm_timeout_seconds=11220,
        smoke_matches_per_arm=4,smoke_min_updates_per_arm=32,
        total_upper_bound_seconds=float(total),margin_seconds=float(Decimal(CAP)-total),fits=total<=CAP,
        preparation_overrun_action='fail_before_training_no_shortened_arms')
