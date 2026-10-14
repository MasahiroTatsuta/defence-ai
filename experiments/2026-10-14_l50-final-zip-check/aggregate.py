"""L50提出ZIPの固定4戦・実体プローブを集計。性能標本へ加算しない。"""
from decimal import Decimal
from common import *


def aggregate(reports, campaign):
    assert campaign['planned_matches'] == 4
    assert len(campaign['jobs']) == 2 and [len(j['schedule']) for j in campaign['jobs']] == [1, 3]
    assert len({r['job'] for r in reports}) == len(reports)
    by_job = {job['job']: job for job in campaign['jobs']}
    scheduled = [card for job in campaign['jobs'] for card in job['schedule']]
    assert len({(c['condition'], c['seed'], c['color']) for c in scheduled}) == 4
    expected = {('L50_BenchMark', 'Agents/BenchMark', color) for color in ('Red', 'Blue')}
    expected |= {('L50_H4', 'H4', color) for color in ('Red', 'Blue')}
    assert {(c['condition'], c['opponent'], c['color']) for c in scheduled} == expected
    assert all(c['agent'] == 'FinalL50' for c in scheduled)
    assert scheduled[0]['condition'] == 'L50_BenchMark' and scheduled[0]['color'] == 'Red'
    matches = {}
    for report in reports:
        assert report['status'] == 'job_complete_raw_verified' and report['campaign_id'] == campaign['campaign_id']
        job = by_job[report['job']]
        assert report['completed_matches_verified'] == len(report['matches']) == len(job['schedule'])
        assert report['error_matches'] == 0
        assert all(report[k] is True for k in ('l50_zip_verified', 'l50_probe_verified', 'policy_packages_verified'))
        assert report['l50_zip_sha256'] == campaign['l50_zip_sha256']
        assert report['l50_files_sha256'] == campaign['l50_files'] == campaign['l50_files_sha256']
        assert report['performance_matches_added'] == 0 and report['submitted'] is False
        for item, card in zip(report['matches'], job['schedule']):
            assert item['card'] == card and item['status'] == 'passed' and item['error'] is False
            key = (card['condition'], card['seed'], card['color'])
            assert key not in matches
            assert set(item['outcome']) == {'win', 'loss', 'draw'}
            assert all(type(v) is int and v in (0, 1) for v in item['outcome'].values())
            assert sum(item['outcome'].values()) == 1
            score = Decimal(str(item['own_score']))
            assert score.is_finite() and Decimal(0) <= score <= Decimal(1)
            assert set(item['max_action_seconds']) == {'Red', 'Blue'}
            for elapsed in item['max_action_seconds'].values():
                elapsed = Decimal(str(elapsed))
                assert elapsed.is_finite() and Decimal(0) <= elapsed <= Decimal(str(campaign['action_seconds']))
            rss = item['peak_rss_bytes']
            assert type(rss) is int and 0 < rss <= campaign['memory_gib'] * 1024**3
            matches[key] = item
    complete = len(reports) == len(campaign['jobs']) and len(matches) == campaign['planned_matches']
    if complete:
        assert set(matches) == {(c['condition'], c['seed'], c['color']) for c in scheduled}
    conditions = {}
    for condition in sorted({c['condition'] for c in scheduled}):
        selected = [item for key, item in matches.items() if key[0] == condition]
        conditions[condition] = dict(verified_matches=len(selected),
            planned_matches=sum(c['condition'] == condition for c in scheduled),
            outcomes={name: sum(m['outcome'][name] for m in selected) for name in ('win', 'loss', 'draw')})
    return dict(status='complete' if complete else 'provisional_not_evaluable', campaign_id=campaign['campaign_id'],
        distribution_version=campaign['distribution_version'], verified_matches=len(matches), planned_matches=4,
        verified_jobs=sorted(r['job'] for r in reports), verified_match_errors=0,
        error_matches=0 if complete else None, conditions=conditions,
        submission_zip_offline_verified=complete, l50_zip_sha256=campaign['l50_zip_sha256'],
        l50_zip_bytes=campaign['l50_zip_bytes'], l50_files_sha256=campaign['l50_files'],
        zip_and_probe_verified_jobs=sorted(r['job'] for r in reports),
        submitted=False, performance_samples_added=0, performance_matches_added=0,
        diagnostic_matches_verified=len(matches), old_environment_matches_added=0,
        decision='submission_zip_offline_verified' if complete else 'not_evaluable',
        auto_adopt=False, candidate_selected=False,
        max_action_seconds=max((max(m['max_action_seconds'].values()) for m in matches.values()), default=None),
        peak_rss_bytes=max((m['peak_rss_bytes'] for m in matches.values()), default=None),
        matches=[matches[(c['condition'], c['seed'], c['color'])] for c in scheduled
                 if (c['condition'], c['seed'], c['color']) in matches])


if __name__ == '__main__':
    campaign = plan()
    reports = [read(directory(j) / 'recovery_report.json') for j in campaign['jobs']
               if (directory(j) / 'recovery_report.json').exists()]
    result = aggregate(reports, campaign)
    save(HERE / 'aggregate.json', result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
