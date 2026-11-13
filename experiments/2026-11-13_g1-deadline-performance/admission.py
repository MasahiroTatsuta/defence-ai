"""設計の残時計・容量を読取り検査。起動解放票を生成せず、APIも呼ばない。"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def assess(budget, now, *, extra_reserved_bytes=0, proposed_matches=160,
           new_concurrency=3, requested_retries=0, external_ready=False):
    if now.tzinfo is None:
        raise ValueError('timezone-aware UTC time required')
    deadline = datetime.fromisoformat(budget['original_deadline_utc'])
    remaining = (deadline - now).total_seconds()
    reasons = []
    if remaining < budget['total_wall_seconds']:
        reasons.append('17hの準備から最終出力までが元期限に収まらない')
    if type(extra_reserved_bytes) is not int or extra_reserved_bytes < 0:
        raise ValueError('nonnegative integer retention required')
    if budget['proposed_global_reserved_bytes'] + extra_reserved_bytes > budget['cap_bytes']:
        reasons.append('全保持16GiB超過')
    if proposed_matches != 160:
        reasons.append('固定探索160戦を変更しない')
    if type(new_concurrency) is not int or not 1 <= new_concurrency <= 3:
        reasons.append('新CPUは最大3件')
    elif new_concurrency < 3:
        reasons.append('17h票は3枠が前提。少ない枠には別の全工程再予測が必要')
    if type(requested_retries) is not int or requested_retries != 0:
        reasons.append('Source/CPU retry予約は消費済み')
    fits = not reasons
    # external_ready引数だけでは解放できない。凍結実装/監査票の接続は別工程。
    reasons.extend(budget['unresolved_before_launch'])
    return dict(status='design_only_not_launch_authorization', checked_utc=now.isoformat(),
                remaining_seconds=remaining, budget_fits_now=fits,
                external_ready_flag_is_not_evidence=external_ready,
                launch_ready=False, G1_adoption_released=False, reasons=reasons,
                selected='unchanged_R0', network_used=False, POST=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--at', help='検算用のtimezone付きISO時刻。省略時は現在UTC')
    args = parser.parse_args()
    now = datetime.fromisoformat(args.at) if args.at else datetime.now(timezone.utc)
    budget = json.loads((HERE / 'full_pipeline_budget.json').read_bytes())
    result = assess(budget, now)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['budget_fits_now'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
