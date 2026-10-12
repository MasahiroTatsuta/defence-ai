"""238の関数/層別時間を原本JSONから独立集計。モデル/pickle/nativeはロードしない。"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / '2026-10-12_v110-forward-detail'
sys.path.insert(0, str(BASE))
from common import directory, plan, read, save, sha, stamp
from verify_job import verify_job


def audit():
    job, = plan()['jobs']
    report = verify_job(job)
    assert report == read(directory(job) / 'recovery_report.json')
    archive = directory(job) / 'recovered'
    run, = (archive / 'files').glob(job['run_prefix'] + '*')
    profiles, rows, analyses = [], [], []
    for saved in read(run / 'summary.json')['completed_matches']:
        path = run / saved['directory'] / 'profile.json'
        profile = read(path)
        profiles.append(profile)
        roots = [span for span in profile['spans'] if span['label'] == 'forward' and span['parent'] is None]
        if not roots:
            continue
        root = roots[0]
        descendant_ids = {root['id']}
        descendants = []
        for span in profile['spans'][root['id'] + 1:]:
            if span['parent'] in descendant_ids:
                descendant_ids.add(span['id'])
                descendants.append(span)
        spans = [root, *descendants]
        for span in spans:
            children = [child for child in spans if child['parent'] == span['id']]
            residual = span['seconds'] - sum(child['seconds'] for child in children)
            assert residual >= -1e-8, span['label']
            rows.append(dict(condition=profile['card']['condition'], color=profile['card']['color'],
                label=span['label'], status=span['status'], inclusive_seconds=span['seconds'],
                self_and_uninstrumented_seconds=max(0, residual)))
        stats = profile['cprofile']
        analyses.append(dict(card=profile['card'], status=profile['status'],
            first_forward=root, cprofile_function_count=len(stats),
            top_cumulative=sorted(stats, key=lambda row: row['cumulative_seconds'], reverse=True)[:30],
            top_self=sorted(stats, key=lambda row: row['self_seconds'], reverse=True)[:30],
            top_modules=sorted([span for span in descendants if span['label'].startswith('module:')],
                               key=lambda row: row['seconds'], reverse=True)[:30],
            profile_sha256=sha(path)))
    if rows:
        with (HERE / 'first_forward_modules.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
            writer.writeheader(); writer.writerows(rows)
    result = dict(**report, independently_rechecked_at=stamp(),
        analyses=analyses, active_jobs=0, recovery_pending_jobs=0,
        shortening_implemented=False, performance_samples_added_this_audit=0)
    save(HERE / 'verification.json', result)
    for analysis in analyses:
        print(analysis['card']['condition'], analysis['card']['color'], analysis['status'],
              'first forward:', analysis['first_forward']['seconds'])
        for row in analysis['top_self'][:6]:
            print(' self', round(row['self_seconds'], 6), 'cumulative', round(row['cumulative_seconds'], 6),
                  row['filename'], row['line'], row['function'])
    print(report['checks']['status'], '原本', report['archived_files'], '件')


if __name__ == '__main__':
    audit()
