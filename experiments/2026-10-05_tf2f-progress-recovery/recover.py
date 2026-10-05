"""GET-only observation and independent verification of completed TF2F jobs."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import socket
import sys

import certifi

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CAMPAIGN = ROOT / 'experiments/2026-10-05_tf2-feedback-channel-retry'
sys.path.insert(0, str(CAMPAIGN))
from campaign_common import plan, read, save, sha, code_hashes
from remote import API, OWNER, get, token, query, settings, stamp, source, image
from verify_campaign import verify_job, aggregate


def observe(job, tok, archive_name='live_api'):
    pulled = get(API + '/kernels/pull?' + query(job['slug']), tok)
    status = get(API + '/kernels/status?' + query(job['slug']), tok)
    launch = read(CAMPAIGN / job['name'] / 'launch/launch_report.json')
    meta = pulled['metadata']
    settings(meta, job)
    assert meta['id'] == launch['kernel_id']
    assert meta['currentVersionNumber'] == job['version'] == 1
    assert meta['dockerImage'] == image()
    assert code_hashes(json.loads(pulled['blob']['source'])) == code_hashes(read(source(job)))
    dest = HERE / archive_name / job['name']
    save(dest / 'metadata.json', meta)
    save(dest / 'status.json', status)
    (dest / 'notebook.ipynb').write_text(pulled['blob']['source'])
    return dict(job=job['job'], kernel=OWNER + '/' + job['slug'],
                kernel_id=meta['id'], version=1, status=status['status'],
                observed_at=stamp(), saved_code_and_settings_verified=True,
                metadata_sha256=sha(dest / 'metadata.json'),
                notebook_sha256=sha(dest / 'notebook.ipynb'),
                status_sha256=sha(dest / 'status.json'))


def main():
    os.environ['SSL_CERT_FILE'] = certifi.where()
    socket.setdefaulttimeout(30)
    started = stamp()
    p = plan()
    snapshot = read(CAMPAIGN / 'controller_state.json')
    save(HERE / 'controller_snapshot.json', snapshot)
    jobs = [j for j in p['jobs'] if j['job'] in snapshot['completed_jobs']]
    launched = [j for j in p['jobs'] if (CAMPAIGN / j['name'] / 'launch/launch_report.json').exists()]
    tok = token()
    with ThreadPoolExecutor(max_workers=4) as pool:
        observations = list(pool.map(lambda j: observe(j, tok), launched))
    inputs = []
    for slug, version in [('defence-ai4', 2), ('defence-ai11', 1),
                          ('defence-ai64', 1), ('defence-ai65', 1), ('defence-ai66', 1)]:
        pulled = get(API + '/kernels/pull?' + query(slug), tok)
        status = get(API + '/kernels/status?' + query(slug), tok)
        assert pulled['metadata']['currentVersionNumber'] == version
        assert status['status'] == 'complete'
        save(HERE / 'live_api' / slug / 'metadata.json', pulled['metadata'])
        save(HERE / 'live_api' / slug / 'status.json', status)
        inputs.append(dict(kernel=OWNER + '/' + slug, version=version, status='complete'))
    save(HERE / 'live_api_verification.json', dict(observed_at=stamp(), jobs=observations,
        inputs=inputs, manual_post_count=0, certificate_verification=True))
    reports, inventories = [], []
    for job in jobs:
        report = verify_job(job)
        assert report == read(CAMPAIGN / job['name'] / 'recovery_report.json')
        assert next(v for v in observations if v['job'] == job['job'])['status'] == 'complete'
        save(HERE / 'verified_jobs' / (job['name'] + '.json'), report)
        inventory = read(CAMPAIGN / job['name'] / 'recovered/inventory.json')
        inventories.append(dict(job=job['job'], files=len(inventory),
            bytes=sum(v['bytes'] for v in inventory.values()),
            inventory_sha256=report['inventory_sha256']))
        reports.append(report)
        print('独立原票再検査合格:', job['name'], report['completed_matches_verified'], flush=True)
    rows = [m for r in reports for m in r['matches']]
    identifiers = [(m['phase'], m['seed'], m['color'], m['opponent'], m['variant']) for m in rows]
    assert len(identifiers) == len(set(identifiers))
    result = dict(status='completed_outputs_independently_reverified', started_at=started,
        finished_at=stamp(), campaign_id=p['campaign_id'],
        snapshot_sha256=sha(HERE / 'controller_snapshot.json'),
        recovered_jobs=[r['job'] for r in reports], inventories=inventories,
        total_matches_verified=len(rows), error_matches=0,
        diagnostic_pairs_verified=sum(len(r['pair_checks']) for r in reports if r['phase'] == 1),
        saved_states_verified=sum(c.get('capture_states_verified', 0)
            for r in reports for c in r['pair_checks']),
        performance_pairs_verified=sum(len(r['pair_checks']) for r in reports if r['phase'] == 2),
        raw_files=sum(v['files'] for v in inventories), raw_bytes=sum(v['bytes'] for v in inventories),
        max_conservative_action_seconds=max(m['channel']['max_conservative_action_seconds'] for m in rows),
        max_rss_gib=max(m['peak_rss_bytes'] for m in rows) / 1024**3,
        max_match_wall_seconds=max(m['elapsed_seconds'] for m in rows),
        nn_forward_calls_verified=sum(m['channel']['all_nn_calls_mask_and_hidden_verified'] for m in rows),
        reports_sha256={r['job']: sha(HERE / 'verified_jobs' / ('job%02d.json' % r['job'])) for r in reports},
        aggregate=aggregate(reports, p), manual_post_count=0, automatic_adoption=False,
        independent_monitor_continues=True)
    save(HERE / 'verification.json', result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('inventories', 'reports_sha256')}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
