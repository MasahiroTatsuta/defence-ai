"""GET-only recovery audit; no simulator, ML imports, POST, or retry."""
import json
from pathlib import Path
import sys
import traceback
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXEC = ROOT / 'experiments/2026-10-06_ep1-retry'
sys.path.insert(0, str(EXEC))
from campaign_common import plan, read, save, sha, code_hashes
from remote import settings, directory, stamp
import remote
from verify_campaign import aggregate


def main():
    p = plan()
    reports, inventories, pins, pairs = [], {}, {}, []
    for job in p['jobs'][:6]:
        latest = HERE / job['name']
        meta = read(latest / 'latest-metadata.json')
        status = read(latest / 'latest-status.json')
        launch = read(directory(job) / 'launch/launch_report.json')
        settings(meta, job)
        assert meta['id'] == launch['kernel_id']
        assert meta['currentVersionNumber'] == job['version'] == 1
        assert meta['dockerImage'] == p['docker_image']
        assert code_hashes(read(latest / 'latest-notebook.ipynb')) == code_hashes(read(ROOT / job['notebook']))
        inputs = read(directory(job) / 'launch/preflight.json')['inputs']
        assert inputs == {slug.split('/')[-1]: (2 if slug.endswith('/defence-ai4') else 1) for slug in job['kernel_inputs']}
        for slug, version in inputs.items():
            assert read(directory(job) / f'launch/{slug}-metadata.json')['currentVersionNumber'] == version
            assert read(directory(job) / f'launch/{slug}-status.json')['status'] == 'complete'
        names = [f.get('fileName') or f['fileNameNullable'] for f in read(latest / 'latest-output-index.json')]
        assert len(names) == len(set(names))
        archive = directory(job) / 'recovered'
        inventory = read(archive / 'inventory.json')
        for name, pin in inventory.items():
            path = archive / name[4:] if name.startswith('api/') else archive / 'files' / name
            assert path.stat().st_size == pin['bytes'] and sha(path) == pin['sha256'], name
        inventories[job['name']] = dict(files=len(inventory), bytes=sum(v['bytes'] for v in inventory.values()), inventory_sha256=sha(archive / 'inventory.json'))
        if job['job'] == 5:
            assert status['status'] == read(archive / 'status.json')['status'] == 'error'
            assert names == [] and read(latest / 'latest-kernel-log.json') == []
            assert set(inventory) == {'api/' + n for n in ('metadata.json', 'notebook.ipynb', 'status.json', 'output-index.json', 'kernel-log.json', 'kernel-log.txt')}
            assert read(directory(job) / 'failure_report.json')['api_only_archive']
            # Reproduce the transport failure with saved API responses. The
            # empty-index assertion occurs before any archive files are written.
            with patch.object(remote, 'current', return_value=(status, {'metadata': meta})), patch.object(remote, 'fetch_files', return_value=([], '[]')):
                try:
                    remote.archive(job, 'unused-fixture-token')
                except AssertionError as exc:
                    line = traceback.extract_tb(exc.__traceback__)[-1].line
                    assert line.startswith('assert names and len(names)==len(set(names))'), line
                else:
                    raise AssertionError('empty output unexpectedly accepted')
        else:
            assert status['status'] == 'complete'
            selected = {n for n in names if n.startswith(job['run_prefix']) and '/__pycache__/' not in n}
            assert selected == {n for n in inventory if not n.startswith('api/')}
            assert all('/__pycache__/' in n for n in set(names) - selected)
            report = read(directory(job) / 'recovery_report.json')
            assert report['status'] == 'job_complete_raw_verified' and report['campaign_id'] == p['campaign_id']
            assert report['error_matches'] == 0 and report['inventory_sha256'] == sha(archive / 'inventory.json')
            reports.append(report)
            pairs.extend(dict(job=job['job'], phase=job['phase'], **pair) for pair in report['pair_checks'])
        for f in latest.iterdir():
            if f.is_file(): pins[str(f.relative_to(ROOT))] = dict(bytes=f.stat().st_size, sha256=sha(f))
        pins[str((archive / 'inventory.json').relative_to(ROOT))] = dict(sha256=sha(archive / 'inventory.json'))
        report_path = directory(job) / ('failure_report.json' if job['job'] == 5 else 'recovery_report.json')
        pins[str(report_path.relative_to(ROOT))] = dict(bytes=report_path.stat().st_size, sha256=sha(report_path))
    result = aggregate(reports, p)
    assert result['diagnostic_matches_verified'] == 14 and result['performance_matches_verified'] == 0
    assert result['statistics_status'] == 'not_evaluable' and result['primary'] == 'no_candidate_selected'
    assert len([v for v in pairs if v['phase'] == 1]) == 4
    assert len([v for v in pairs if v['phase'] == 2]) == 3
    assert read(HERE / 'process_check.json') == {'controller_pid': False, 'caffeinate_pid': False}
    failure = read(EXEC / 'controller_failure.json')
    assert failure['status'] == 'controller_stopped' and failure['exception_type'] == 'AssertionError'
    state = read(EXEC / 'controller_state.json')
    assert state['status'] == 'failed_stopped_new_starts' and state['completed_jobs'] == [1, 2, 3, 4, 6]
    assert state['failed_jobs'] == [5] and state['active_jobs'] == []
    matches = [m for r in reports for m in r['matches']]
    summary = dict(status='available_outputs_recovered_and_verified', observed_at=stamp(), campaign_id=p['campaign_id'],
        completed_jobs=[r['job'] for r in reports], failed_jobs=[5], active_jobs=[],
        readonly_matches=8, behavior_matches=6, missing_behavior_matches=2, performance_matches=0,
        fight_errors_in_verified_matches=0, failed_job_fight_errors=None, failed_job_cause='unconfirmed',
        output_files=sum(v['files'] - 6 for v in inventories.values()), api_originals=36,
        files=sum(v['files'] for v in inventories.values()), bytes=sum(v['bytes'] for v in inventories.values()),
        nn_calls_verified=sum(m['nn']['checked_forward_calls'] for m in matches),
        readonly_exact_paired_nn_calls=sum(v['exact_nn_calls_compared'] for v in pairs if v['phase'] == 1),
        behavior_changed_actions=sum(m['fallback']['changed_actions'] for m in matches if m['variant'] == 'EP1'),
        max_conservative_action_seconds=max(m['fallback']['max_conservative_action_seconds'] for m in matches),
        peak_rss_bytes=max(m['peak_rss_bytes'] for m in matches),
        pairs=pairs, inventories=inventories, primary='no_candidate_selected', statistics_status='not_evaluable',
        post_attempts_this_recovery=0, automatic_adoption=False, controller_failure_preserved=True)
    summary['empty_output_transport_assertion_reproduced'] = True
    for f in [EXEC / 'controller_failure.json', EXEC / 'controller_state.json', EXEC / 'watcher_start.json',
              EXEC / 'job05/failure_report.json', HERE / 'process_check.json', HERE / 'latest_jobs.json']:
        pins[str(f.relative_to(ROOT))] = dict(bytes=f.stat().st_size, sha256=sha(f))
    save(HERE / 'verification.json', dict(status='passed', source_sha256=sha(Path(__file__)), evidence=pins,
        independent_rechecks=[1, 2, 3, 4, 6], no_local_simulator_or_ml=True))
    save(HERE / 'result.json', summary)
    save(HERE / 'independent_aggregate.json', result)
    print(json.dumps({k:v for k,v in summary.items() if k not in ('pairs','inventories')}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
