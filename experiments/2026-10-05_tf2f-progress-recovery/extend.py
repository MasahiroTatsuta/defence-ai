"""Include jobs recovered while the first independent verification was running."""
from concurrent.futures import ThreadPoolExecutor
import os
import socket
import certifi
from recover import HERE, CAMPAIGN, plan, read, save, sha, verify_job, aggregate, observe, token, stamp


def main():
    os.environ['SSL_CERT_FILE'] = certifi.where()
    socket.setdefaulttimeout(30)
    p = plan()
    initial = read(HERE / 'verification.json')
    reports = [read(HERE / 'verified_jobs' / ('job%02d.json' % i)) for i in initial['recovered_jobs']]
    for r in reports:
        assert sha(HERE / 'verified_jobs' / ('job%02d.json' % r['job'])) == initial['reports_sha256'][str(r['job'])]
        assert r == read(CAMPAIGN / ('job%02d' % r['job']) / 'recovery_report.json')
    additional = [j for j in p['jobs'] if j['job'] not in initial['recovered_jobs']
                  and (CAMPAIGN / j['name'] / 'recovery_report.json').exists()]
    for job in additional:
        report = verify_job(job)
        assert report == read(CAMPAIGN / job['name'] / 'recovery_report.json')
        save(HERE / 'verified_jobs' / (job['name'] + '.json'), report)
        reports.append(report)
        print('追加独立原票再検査合格:', job['name'], report['completed_matches_verified'], flush=True)
    reports.sort(key=lambda r: r['job'])
    launched = [j for j in p['jobs'] if (CAMPAIGN / j['name'] / 'launch/launch_report.json').exists()]
    tok = token()
    with ThreadPoolExecutor(max_workers=4) as pool:
        observations = list(pool.map(lambda j: observe(j, tok, 'final_live_api'), launched))
    save(HERE / 'final_live_api_verification.json', dict(observed_at=stamp(), jobs=observations,
        manual_post_count=0, certificate_verification=True))
    inventories = []
    for r in reports:
        assert next(o for o in observations if o['job'] == r['job'])['status'] == 'complete'
        inventory_path = CAMPAIGN / ('job%02d' % r['job']) / 'recovered/inventory.json'
        assert sha(inventory_path) == r['inventory_sha256']
        inventory = read(inventory_path)
        inventories.append(dict(job=r['job'], files=len(inventory),
            bytes=sum(v['bytes'] for v in inventory.values()), inventory_sha256=sha(inventory_path)))
    rows = [m for r in reports for m in r['matches']]
    ids = [(m['phase'], m['seed'], m['color'], m['opponent'], m['variant']) for m in rows]
    assert len(ids) == len(set(ids))
    final = dict(initial, finished_at=stamp(), recovered_jobs=[r['job'] for r in reports],
        added_jobs=[j['job'] for j in additional], inventories=inventories,
        total_matches_verified=len(rows), raw_files=sum(v['files'] for v in inventories),
        raw_bytes=sum(v['bytes'] for v in inventories),
        reports_sha256={r['job']: sha(HERE / 'verified_jobs' / ('job%02d.json' % r['job'])) for r in reports},
        performance_pairs_verified=sum(len(r['pair_checks']) for r in reports if r['phase'] == 2),
        max_conservative_action_seconds=max(m['channel']['max_conservative_action_seconds'] for m in rows),
        max_rss_gib=max(m['peak_rss_bytes'] for m in rows) / 1024**3,
        max_match_wall_seconds=max(m['elapsed_seconds'] for m in rows),
        nn_forward_calls_verified=sum(m['channel']['all_nn_calls_mask_and_hidden_verified'] for m in rows),
        aggregate=aggregate(reports, p), final_live_api_sha256=sha(HERE / 'final_live_api_verification.json'))
    save(HERE / 'final_verification.json', final)
    save(HERE / 'final_controller_snapshot.json', read(CAMPAIGN / 'controller_state.json'))
    print({k: final[k] for k in ('finished_at', 'recovered_jobs', 'total_matches_verified', 'raw_files', 'raw_bytes', 'aggregate')})


if __name__ == '__main__':
    main()
