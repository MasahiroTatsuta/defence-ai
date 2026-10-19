"""固定カード完備の正規化済み原票だけを受けるseed単位の採否計算。実行機能なし。"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics

PLAN = Path(__file__).resolve().parent.parent / '2026-10-19_seminar-gap-review/cards.csv'
PLAN_SHA = '595255775e21a357d35dcbdd0a05421ac3c9dbdbadea666cf31cbd58360f170a'
PRIMARY = ('H4', 'C0')
HELDOUT = ('A25', 'B26')
COLORS = ('Red', 'Blue')


def estimate(values):
    if len(values) < 2 or not all(math.isfinite(v) for v in values):
        raise ValueError('at least two finite seed units required')
    mean = statistics.mean(values)
    se = statistics.stdev(values) / math.sqrt(len(values))
    return dict(n=len(values), mean=mean, se=se,
                positive_2se=mean > 0 and se > 0 and mean >= 2 * se,
                negative_2se=mean < 0 and -mean >= 2 * se)


def planned(stage, phase):
    if hashlib.sha256(PLAN.read_bytes()).hexdigest() != PLAN_SHA:
        raise ValueError('frozen cards changed')
    if stage not in ('exploration', 'confirmation') or phase not in ('primary', 'all'):
        raise ValueError('unknown comparison stage/phase')
    with PLAN.open(newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['stage'] == stage
                and (phase == 'all' or r['opponent'] in PRIMARY)]
    return {(r['stage'], int(r['seed']), r['opponent'], r['color'], r['variant']) for r in rows}


def evaluate(rows, stage, phase):
    expected = planned(stage, phase)
    actual = {}
    for row in rows:
        key = (row['stage'], row['seed'], row['opponent'], row['color'], row['variant'])
        if key in actual:
            raise ValueError('duplicate result row')
        if key not in expected or type(row['seed']) is not int:
            raise ValueError('unplanned result row')
        if row['error'] is not False or row['verified'] is not True or row['offline'] is not True or row['cold'] is not True:
            raise ValueError('failed/unverified/non-offline/non-cold match')
        for name, limit in [('score', 1), ('action_max_seconds', 3), ('peak_rss_gib', 7.5)]:
            value = row[name]
            if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= limit:
                raise ValueError('invalid score or fixed limit violation: ' + name)
        digest = row['artifact_sha256']
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError('missing artifact hash')
        actual[key] = row['score']
    if set(actual) != expected:
        raise ValueError('missing result rows; do not count failed/missing matches as success')
    seeds = sorted({k[1] for k in expected})
    if len(seeds) != (20 if stage == 'exploration' else 50):
        raise ValueError('changed seed count')

    def differences(opponents, baseline, color=None):
        selected_colors = COLORS if color is None else (color,)
        result = []
        for seed in seeds:
            if all((stage, seed, opponent, c, 'R1') in actual for opponent in opponents for c in selected_colors):
                result.append(statistics.mean(
                    actual[stage, seed, opponent, c, 'R1'] - actual[stage, seed, opponent, c, baseline]
                    for opponent in opponents for c in selected_colors))
        return estimate(result)

    diagnostics, checks = {}, {}
    for baseline in ('R0', 'C0'):
        prefix = 'R1-' + baseline
        primary = differences(PRIMARY, baseline)
        diagnostics[prefix + '/primary'] = primary
        checks[prefix + '/primary_positive_2se'] = primary['positive_2se']
        for opponent in PRIMARY:
            summary = differences((opponent,), baseline)
            diagnostics[prefix + '/' + opponent] = summary
            # 既定の主相手別非負はR1-R0。C0比較には主混合2SEと色別保護を適用。
            if baseline == 'R0':
                checks[prefix + '/' + opponent + '/nonnegative'] = summary['mean'] >= 0
            for color in COLORS:
                summary = differences((opponent,), baseline, color)
                diagnostics[prefix + '/' + opponent + '/' + color] = summary
                checks[prefix + '/' + opponent + '/' + color + '/no_negative_2se'] = not summary['negative_2se']
        if phase == 'all':
            summary = differences(HELDOUT, baseline)
            diagnostics[prefix + '/heldout'] = summary
            checks[prefix + '/heldout_nonnegative'] = summary['mean'] >= 0
            for opponent in (*HELDOUT, 'BenchMark'):
                summary = differences((opponent,), baseline)
                diagnostics[prefix + '/' + opponent] = summary
                checks[prefix + '/' + opponent + '/no_negative_2se'] = not summary['negative_2se']
                for color in COLORS:
                    summary = differences((opponent,), baseline, color)
                    diagnostics[prefix + '/' + opponent + '/' + color] = summary
                    checks[prefix + '/' + opponent + '/' + color + '/no_negative_2se'] = not summary['negative_2se']
    return dict(status='passed' if all(checks.values()) else 'not_passed', stage=stage, phase=phase,
        rows=len(rows), seed_units=len(seeds), checks=checks, estimates=diagnostics, cards_sha256=PLAN_SHA,
        limitation='入力verifiedは回収器の宣言。API/CPU環境/ミッション一致/重み固定の監査接続は別途必要。学習法再現性の判定ではない。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--rows', type=Path, required=True, help='正規化済み原票listのJSON')
    parser.add_argument('--stage', choices=['exploration', 'confirmation'], required=True)
    parser.add_argument('--phase', choices=['primary', 'all'], required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError('fresh output required')
    report = evaluate(json.loads(args.rows.read_bytes()), args.stage, args.phase)
    report['input_sha256'] = hashlib.sha256(args.rows.read_bytes()).hexdigest()
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
