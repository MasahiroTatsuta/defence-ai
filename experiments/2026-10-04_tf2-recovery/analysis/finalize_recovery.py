"""Read-only full raw replay and independent arithmetic for the completed campaign."""
from pathlib import Path
from datetime import datetime
import csv
import json
import math
import os
import sys

HERE = Path(__file__).resolve().parent.parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from campaign_common import plan, read, save, sha, code_hashes
from remote import require_saved, stamp
from verify_campaign import verify_job, aggregate


def estimate(values):
    assert len(values) == 20 and all(math.isfinite(x) for x in values)
    mean = sum(values) / 20
    se = math.sqrt(sum((x - mean) ** 2 for x in values) / (20 * 19))
    return dict(n=20, mean=mean, se=se)


def same(actual, expected):
    assert actual['n'] == expected['n'] == 20
    for field in ('mean', 'se'):
        assert math.isclose(actual[field], expected[field], rel_tol=1e-12, abs_tol=1e-12)


def main():
    require_saved()
    p = plan()
    snapshot = read(HERE / 'final_recovery_snapshot.json')
    live = read(HERE / 'final_live_api_verification.json')
    assert snapshot['campaign_id'] == live['campaign_id'] == p['campaign_id']
    state = snapshot['controller']
    assert state == read(HERE / 'controller_state.json') and state['status'] == 'complete'
    assert state['completed_jobs'] == list(range(1, 27))
    assert not state['active_jobs'] and not state['pending_jobs'] and not state['failed_jobs']
    assert live['completed_new_notebooks'] == len(live['jobs']) == 25
    assert {r['job'] for r in live['jobs']} == set(range(2, 27))
    for r in live['jobs']:
        job = p['jobs'][r['job'] - 1]
        assert r['status'] == 'complete' and r['saved_source_settings_image_verified']
        assert r['version'] == 1 and r['saved_code_sha256'] == code_hashes(read(ROOT / job['notebook']))
    reports, inventories, proofs = [], [], {}
    for job in p['jobs']:
        report = verify_job(job)
        assert report == snapshot['reports'][str(job['job'])]
        reports.append(report)
        proofs[str(job['job'])] = sha(HERE / job['name'] / 'recovery_report.json')
        if job['job'] != 1:
            inv = HERE / job['name'] / 'recovered/inventory.json'
            data = read(inv)
            inventories.append(dict(job=job['job'], inventory_sha256=sha(inv),
                                    files=len(data), bytes=sum(v['bytes'] for v in data.values())))
        print('全原票再検査合格:', job['job'], report['completed_matches_verified'], '試合', flush=True)
    calculated = aggregate(reports, p)
    assert calculated == snapshot['aggregate'] == read(HERE / 'aggregate.json')
    assert calculated['status'] == 'complete_raw_verified'
    assert calculated['performance_matches_verified'] == 160 and calculated['diagnostic_matches_verified'] == 24
    assert all(r['error_matches'] == 0 for r in reports)
    save(HERE / 'final_raw_verification.json', dict(status='all184_raw_replays_passed',
         finished_at=stamp(), source_sha256=sha(Path(__file__)), reports_sha256=proofs,
         inventories=inventories, campaign_id=p['campaign_id']))
    rows = [r for report in reports for r in report['matches']]
    assert len(rows) == 184
    phase1 = [r for r in rows if r['phase'] == 1 and r['variant'] == 'TF1S']
    assert len(phase1) == 6 and all(r['shared']['received_uuid_valid'] for r in phase1)
    assert sum(r['shared']['dead_source_live_missiles'] for r in phase1) > 0
    performance = [dict(r, job=report['job']) for report in reports if report['phase'] == 3 for r in report['matches']]
    lookup = {(r['seed'], r['color'], r['opponent'], r['variant']): r for r in performance}
    seeds = list(range(26100410, 26100430))
    assert len(performance) == len(lookup) == 160
    assert set(lookup) == {(s, c, o, v) for s in seeds for c in ('Red', 'Blue')
                          for o in ('H4', 'BenchMark') for v in ('A', 'TF2')}
    manual, differences, adverse = dict(groups={}, comparisons={}), [], False
    score = lambda s, c, o, v: lookup[(s, c, o, v)]['score']
    for variant in ('A', 'TF2'):
        manual['groups'][variant] = {}
        for opponent in ('H4', 'BenchMark'):
            result = estimate([(score(s, 'Red', opponent, variant) + score(s, 'Blue', opponent, variant)) / 2 for s in seeds])
            same(result, calculated['groups'][variant][opponent]['seed_balanced_score'])
            manual['groups'][variant][opponent] = result
            outcomes = {k: sum(r['outcome'] == k and r['opponent'] == opponent and r['variant'] == variant
                              for r in performance) for k in ('win', 'loss', 'draw')}
            assert sum(outcomes.values()) == 40
            assert {k: v for k, v in outcomes.items() if v} == calculated['groups'][variant][opponent]['outcomes']
    for opponent in ('H4', 'BenchMark'):
        colors = {c: estimate([score(s, c, opponent, 'TF2') - score(s, c, opponent, 'A') for s in seeds]) for c in ('Red', 'Blue')}
        values = []
        for seed in seeds:
            red = score(seed, 'Red', opponent, 'TF2') - score(seed, 'Red', opponent, 'A')
            blue = score(seed, 'Blue', opponent, 'TF2') - score(seed, 'Blue', opponent, 'A')
            delta = (red + blue) / 2
            values.append(delta)
            differences.append(dict(seed=seed, opponent=opponent, red_delta=red, blue_delta=blue, seed_delta=delta))
        result = estimate(values)
        same(result, calculated['comparisons'][opponent]['delta'])
        for color in ('Red', 'Blue'):
            same(colors[color], calculated['comparisons'][opponent]['by_color'][color])
        for e in (result, *colors.values()):
            if e['mean'] < 0 and (e['se'] == 0 or -e['mean'] >= 2 * e['se']):
                adverse = True
        manual['comparisons'][opponent] = dict(delta=result, by_color=colors,
                                              z_se=result['mean'] / result['se'] if result['se'] else None)
    main_delta = manual['comparisons']['H4']['delta']
    selected = main_delta['mean'] > 0 and main_delta['se'] > 0 and main_delta['mean'] >= 2 * main_delta['se'] and not adverse
    assert adverse == calculated['adverse_signal']
    assert calculated['primary'] == ('independent_retest_candidate' if selected else 'no_candidate_selected')
    for name, data, fields in (
        ('final_match_scores.csv', performance, ['job', 'seed', 'color', 'opponent', 'variant', 'score', 'outcome', 'elapsed_seconds']),
        ('final_seed_differences.csv', differences, ['seed', 'opponent', 'red_delta', 'blue_delta', 'seed_delta']),
    ):
        with (HERE / name).open('w', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=fields, extrasaction='ignore', lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        with (HERE / name).open() as file:
            assert len(list(csv.DictReader(file))) == len(data)
    process = read(HERE / 'watcher_start.json')
    ended = {}
    for name in ('controller_pid', 'caffeinate_pid'):
        try:
            os.kill(process[name], 0)
        except ProcessLookupError:
            ended[name] = True
        else:
            ended[name] = False
    assert all(ended.values()) and not (HERE / 'controller_failure.json').exists()
    max_action = max(r['shared']['max_conservative_action_seconds'] for r in rows)
    max_rss = max(r['peak_rss_bytes'] for r in rows) / 1024 ** 3
    max_wall = max(r['elapsed_seconds'] for r in rows if 'elapsed_seconds' in r)
    assert max_action <= 3 and max_rss <= 7.5 and max_wall <= 1800
    result = dict(status='all184_outputs_recovered_independently_raw_verified', finished_at=stamp(),
        campaign_id=p['campaign_id'], snapshot_sha256=sha(HERE / 'final_recovery_snapshot.json'),
        live_api_verification_sha256=sha(HERE / 'final_live_api_verification.json'),
        raw_verification_sha256=sha(HERE / 'final_raw_verification.json'), analysis_source_sha256=sha(Path(__file__)),
        reports_sha256=proofs, inventories=inventories, total_matches_verified=184,
        new_matches_verified=182, reused_diagnostic_matches=2, newly_recorded_since_last_recovery=32,
        diagnostic_matches_verified=24, performance_matches_verified=160, performance_pairs_verified=80,
        complete_seed_blocks=seeds, errors_in_recovered_match_outputs=0,
        historical_failed_notebook_status_preserved='error', historical_recorded_errors_preserved=1,
        raw_files=sum(x['files'] for x in inventories), raw_bytes=sum(x['bytes'] for x in inventories),
        old_reused_source_files_verified=126, max_conservative_action_seconds=max_action,
        max_rss_gib=max_rss, max_match_wall_seconds=max_wall, aggregate=calculated,
        independent_arithmetic=manual, score_csv_sha256=sha(HERE / 'final_match_scores.csv'),
        seed_differences_csv_sha256=sha(HERE / 'final_seed_differences.csv'), watcher_processes_ended=ended,
        watcher_started_at=process['started_at'], watcher_completed_at=state['observed_at'],
        total_unattended_wall_seconds=(datetime.fromisoformat(state['observed_at']) - datetime.fromisoformat(process['started_at'])).total_seconds(),
        manual_post_count=0, active_jobs=[], pending_jobs=[], automatic_adoption=False, selection_status=calculated['primary'])
    save(HERE / 'final_recovery_verification.json', result)
    save(HERE / 'final_aggregate.json', calculated)
    assert not any(n == 'torch' or n == 'ray' or n.startswith('ASRCAISim1') for n in sys.modules)
    print('最終回収・全原票・独立統計検査完了', json.dumps({k: result[k] for k in (
        'finished_at', 'total_matches_verified', 'raw_files', 'raw_bytes', 'max_conservative_action_seconds',
        'max_rss_gib', 'max_match_wall_seconds', 'total_unattended_wall_seconds', 'selection_status')}, ensure_ascii=False), flush=True)
    print('独立対応差/SE:', json.dumps(manual['comparisons'], ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
