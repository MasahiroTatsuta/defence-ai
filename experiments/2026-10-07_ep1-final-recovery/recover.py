"""Recompute scores from validator originals; seal only after all raw audits pass.

No simulator/ML import and no remote mutation. --statistics-only does not certify
the campaign; it permits independent arithmetic while raw rechecks are running.
"""
import argparse
import csv
import json
import sys
from datetime import datetime
from decimal import Decimal, localcontext
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CAMPAIGN = ROOT / 'experiments/2026-10-06_ep1-mount-resumption'
sys.path.insert(0, str(CAMPAIGN))
from campaign_common import plan, read, save, sha
from verify_campaign import aggregate


def csv_save(name, rows):
    with (HERE / name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def originals(reports):
    rows = []
    for report_path, report in reports:
        run = report_path.parent / 'recovered/files' / report['run_id']
        for m in report['matches']:
            f = run / m['directory'] / '0/validation_results.json'
            assert sha(f) == m['files_sha256']['0/validation_results.json']
            raw = json.loads(f.read_text(), parse_float=Decimal)
            assert raw['own'] == m['color'] and raw['status'] == 'success'
            assert list(raw['details']) == ['0']
            detail = raw['details']['0']
            assert not detail['error'] and not detail['red_error_message'] and not detail['blue_error_message']
            score = Decimal(detail['scores'][m['color']])
            assert score.is_finite() and 0 <= score <= 1 and float(score) == m['score']
            assert sum(raw[k] for k in ('win', 'loss', 'draw')) == 1
            assert raw[m['outcome']] == 1
            rows.append(dict(m, raw_score=score, validator=str(f.relative_to(ROOT)),
                             kernel=report['kernel'], version=report['version']))
    identities = [(m['phase'], m['seed'], m['color'], m['opponent'], m['variant']) for m in rows]
    assert len(identities) == len(set(identities)) == 176
    assert sum(m['phase'] == 1 for m in rows) == 8
    assert sum(m['phase'] == 2 for m in rows) == 8
    assert sum(m['phase'] == 3 for m in rows) == 160
    return rows


def statistics(rows, p, expected):
    perf = [m for m in rows if m['phase'] == 3]
    groups, flags, seed_rows, pairs = {}, [], [], []
    with localcontext() as ctx:
        ctx.prec = 50
        for opponent in ('H4', 'BenchMark'):
            for color in (None, 'Red', 'Blue'):
                differences, am, bm = [], [], []
                for seed in p['performance_seeds']:
                    scores = {}
                    for mode in ('A', 'EP1'):
                        subset = [m for m in perf if m['seed'] == seed and m['opponent'] == opponent
                                  and m['variant'] == mode and (color is None or m['color'] == color)]
                        assert len(subset) == (2 if color is None else 1)
                        scores[mode] = sum(m['raw_score'] for m in subset) / len(subset)
                    diff = scores['EP1'] - scores['A']
                    differences.append(diff); am.append(scores['A']); bm.append(scores['EP1'])
                    seed_rows.append(dict(opponent=opponent, color=color or 'RedBlue', seed=seed,
                        A_mean=str(scores['A']), EP1_mean=str(scores['EP1']), difference=str(diff)))
                n = Decimal(len(differences))
                assert n == 20
                mean = sum(differences) / n
                se = (sum((d - mean) ** 2 for d in differences) / (n * (n - 1))).sqrt()
                group = dict(A_mean=float(sum(am)/n), EP1_mean=float(sum(bm)/n),
                    paired_difference=float(mean), paired_se=float(se), difference_in_se=float(mean/se) if se else None)
                groups[opponent + '/' + (color or 'RedBlue')] = group
                if color is None:
                    for k, v in group.items():
                        assert abs(v - expected['statistics'][opponent][k]) < 1e-12, (opponent, k)
                if mean < 0 and mean <= -2 * se:
                    flags.append(dict(opponent=opponent, color=color))
        assert flags == [dict(opponent=f['opponent'], color=f['color']) for f in expected['negative2SE_flags']]
        primary = groups['H4/RedBlue']
        eligible = primary['paired_se'] > 0 and primary['paired_difference'] > 0 and primary['paired_difference'] >= 2 * primary['paired_se'] and not flags
        assert eligible == expected['independent_confirmation_eligible'] == False
        for opponent in ('H4', 'BenchMark'):
            for seed in p['performance_seeds']:
                for color in ('Red', 'Blue'):
                    selected = {m['variant']: m for m in perf if m['opponent'] == opponent and m['seed'] == seed and m['color'] == color}
                    assert set(selected) == {'A', 'EP1'}
                    a, b = selected['A'], selected['EP1']
                    diff = b['raw_score'] - a['raw_score']
                    pairs.append(dict(opponent=opponent, seed=seed, color=color, A_score=str(a['raw_score']),
                        EP1_score=str(b['raw_score']), difference=str(diff), EP1_target_changes=b['ep1']['proposed_changes'],
                        first_change_time=b['fallback']['first_change_time'],
                        A_missiles_fired=a['own_missiles_fired'], EP1_missiles_fired=b['own_missiles_fired']))
    counts = {}
    for opponent in ('H4', 'BenchMark'):
        for mode in ('A', 'EP1'):
            subset = [m for m in perf if m['opponent'] == opponent and m['variant'] == mode]
            counts[opponent + '/' + mode] = {k: sum(m['outcome'] == k for m in subset) for k in ('win', 'loss', 'draw')}
    result = dict(method='Decimal50 from raw validation_results.json score lexemes; seed Red/Blue averaged first; SE=sqrt(sum((d-mean)^2)/(n*(n-1))), n20',
        groups=groups, negative2SE_flags=flags, independent_confirmation_eligible=eligible,
        all_statistics_equal_to_campaign_within=1e-12, outcomes=counts,
        performance_pairs=80, changed_pairs=sum(p['first_change_time'] is not None for p in pairs),
        EP1_target_changes=sum(p['EP1_target_changes'] for p in pairs),
        paired_scores_increased=sum(Decimal(p['difference']) > 0 for p in pairs),
        paired_scores_decreased=sum(Decimal(p['difference']) < 0 for p in pairs),
        paired_scores_equal=sum(Decimal(p['difference']) == 0 for p in pairs),
        posthoc_pair_counts_are_not_selection_criteria=True)
    save(HERE/'independent_statistics.json', result)
    csv_save('seed_differences.csv', seed_rows)
    csv_save('pair_results.csv', pairs)
    fields = ['kernel', 'version', 'seed', 'color', 'opponent', 'variant', 'raw_score', 'outcome', 'elapsed_seconds', 'max_team_action_seconds', 'peak_rss_bytes', 'validator']
    csv_save('matches.csv', [{k: m[k] for k in fields} for m in perf])
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--statistics-only', action='store_true')
    args = parser.parse_args()
    p = plan()
    new = [(CAMPAIGN/j['name']/'recovery_report.json', read(CAMPAIGN/j['name']/'recovery_report.json')) for j in p['jobs']]
    inherited = [(ROOT/n, read(ROOT/n)) for n in read(CAMPAIGN/'inheritance.json')['reports']]
    reports = new + inherited
    ag = aggregate([r for _, r in new], p)
    assert ag == read(CAMPAIGN/'aggregate.json') and ag['status'] == 'complete_raw_verified'
    stats = statistics(originals(reports), p, ag)
    if args.statistics_only:
        print(json.dumps(stats, ensure_ascii=False, indent=2)); return
    live = read(HERE/'live_verification.json')
    assert live['status'] == 'passed' and live['all26_complete'] and live['post_attempts'] == 0
    assert not any(live['process_alive'].values())
    for n, pin in live['snapshots'].items():
        assert sha(ROOT/n) == pin['sha256'] and (ROOT/n).stat().st_size == pin['bytes']
    raw_checks = [HERE/n for n in ('raw_recheck_new_0.json', 'raw_recheck_new_1.json', 'raw_recheck_inherited_0.json')]
    audited = []
    for f in raw_checks:
        audit = read(f)
        assert audit['status'] == 'passed' and audit['source_sha256'] == sha(HERE/'recheck.py')
        assert audit['campaign_id'] == (p['campaign_id'] if 'new' in f.name else read(CAMPAIGN/'inheritance.json')['parent_campaign_id'])
        audited.extend(audit['jobs'])
    assert len({j['slug'] for j in audited}) == len(audited) == 26
    assert sum(j['matches'] for j in audited) == 176
    assert {j['slug'] for j in audited} == {j['slug'] for j in live['jobs']}
    for j in audited:
        assert sha(ROOT/j['report']) == j['report_sha256']
        assert sha((ROOT/j['report']).parent/'recovered/inventory.json') == j['inventory_sha256']
    failed = {}
    for number, folder in ((124, '2026-10-06_ep1-execution/job01'),
                           (129, '2026-10-06_ep1-retry/job05'),
                           (151, '2026-10-06_ep1-resumption/job01')):
        dest = ROOT/'experiments'/folder
        archive = dest/'recovered'
        for n, pin in read(archive/'inventory.json').items():
            f = archive/n[4:] if n.startswith('api/') else archive/'files'/n
            assert sha(f) == pin['sha256'] and f.stat().st_size == pin['bytes']
        assert (dest/'launch/post_once.lock').exists()
        assert read(archive/'status.json')['status'] == 'error'
        failed[str(number)] = dict(inventory_sha256=sha(archive/'inventory.json'),
            post_once_lock_sha256=sha(dest/'launch/post_once.lock'), counted_as_formal_success=False)
    inventories = []
    for f, r in reports:
        inv = read(f.parent/'recovered/inventory.json')
        assert len([n for n in inv if n.startswith('api/')]) == 6
        inventories.append(dict(kernel=r['kernel'], version=1, matches=r['completed_matches_verified'],
            files=len(inv), bytes=sum(x['bytes'] for x in inv.values()), report=str(f.relative_to(ROOT)),
            report_sha256=sha(f), inventory_sha256=sha(f.parent/'recovered/inventory.json')))
    state = read(CAMPAIGN/'controller_state.json'); watch = read(CAMPAIGN/'watcher_start.json')
    assert state['status'] == 'complete' and state['completed_jobs'] == list(range(1,22))
    assert all(not state[k] for k in ('active_jobs','failed_jobs','recovery_pending_jobs','pending_jobs'))
    assert state['raw_verified_matches'] == 16 and state['performance_matches_verified'] == 160
    save(HERE/'controller_snapshot.json', state)
    rows = [m for _, r in reports for m in r['matches']]
    result = dict(status='all176_raw_verified_no_candidate_selected', observed_at=datetime.now().astimezone().isoformat(),
        campaign_id=p['campaign_id'], latest_kernel='defence-ai192', latest_version=1,
        completed_notebooks=26, diagnostic_matches=16, performance_matches=160, performance_pairs=80,
        inherited_diagnostic_matches=14, newly_completed_matches=162, error_matches=0,
        controller_started_at=watch['started_at'], controller_completed_at=state['observed_at'],
        controller_elapsed_seconds=(datetime.fromisoformat(state['observed_at'])-datetime.fromisoformat(watch['started_at'])).total_seconds(),
        no_active_or_pending_jobs=True, both_processes_ended=True,
        raw_files=sum(i['files'] for i in inventories), raw_bytes=sum(i['bytes'] for i in inventories),
        project_outputs=sum(i['files'] for i in inventories)-156, api_originals=156, inventories=inventories,
        max_conservative_action_seconds=max(m['fallback']['max_conservative_action_seconds'] for m in rows),
        max_rss_gib=max(m['peak_rss_bytes'] for m in rows)/1024**3,
        max_match_wall_seconds=max(m['elapsed_seconds'] for m in rows),
        nn_forward_calls_verified=sum(m['nn']['checked_forward_calls'] for m in rows),
        raw_recheck_sha256={f.name: sha(f) for f in raw_checks}, live_verification_sha256=sha(HERE/'live_verification.json'),
        statistics_sha256=sha(HERE/'independent_statistics.json'), source_sha256=sha(Path(__file__)),
        evidence_sources_sha256={n:sha(HERE/n) for n in ('fetch.py','recheck.py','recover.py')},
        csv_sha256={n:sha(HERE/n) for n in ('matches.csv','pair_results.csv','seed_differences.csv')},
        controller_snapshot_sha256=sha(HERE/'controller_snapshot.json'), aggregate=ag,
        manual_post_count=0, automatic_adoption=False, independent_confirmation_started=False,
        fixed_agent_weights_zip_unchanged=True, old_failed_124_129_151_retained=True,
        retained_failure_evidence=failed,
        local_simulator_ray_ml_started=False)
    save(HERE/'verification.json', result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('inventories','aggregate')}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
