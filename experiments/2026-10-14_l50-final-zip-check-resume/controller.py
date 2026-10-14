"""最初1戦の全原票・ZIP検査合格後に残3戦。異常時は新規停止・GET回収。"""
import argparse
import fcntl
import http.client
import os
import time
from remote import *
from verify_job import verify_job
from aggregate import aggregate


def failure(job, exc, run=None):
    confirmed = 0
    unreadable = []
    if run:
        for path in run.glob('matches/*/0/validation_results.json'):
            try:
                raw = read(path)
                confirmed += sum(bool(item.get('error')) for item in raw.get('details', {}).values())
            except (ValueError, TypeError, AttributeError, OSError):
                unreadable.append(str(path.relative_to(run)))
    save(directory(job) / 'failure_report.json', dict(status='failed_outputs_or_acceptance_recorded',
        observed_at=stamp(), job=job['job'], type=type(exc).__name__, reason=safe_error(exc),
        confirmed_match_errors=confirmed, all_match_errors_known=False, performance_samples_added=0,
        submission_zip_offline_verified=False, submitted=False, unreadable_error_records=unreadable))
    save(HERE / 'stop_after_current.flag', dict(requested_at=stamp(), reason='failed job; GET-only recovery'))


def step(allow_starts=True):
    campaign = plan()
    tok = token()
    completed, attempted, reports, active, failed, recovery_pending = set(), set(), [], [], [], []
    for job in campaign['jobs']:
        dest = directory(job)
        if (dest / 'failure_report.json').exists():
            attempted.add(job['job']); failed.append(job['job']); continue
        if (dest / 'recovery_report.json').exists():
            try:
                report = read(dest / 'recovery_report.json')
                assert report == verify_job(job), '保存した回収証拠が変わりました'
            except (AssertionError, RuntimeError, ValueError, KeyError, TypeError, OSError) as exc:
                failure(job, exc)
                attempted.add(job['job']); failed.append(job['job']); continue
            completed.add(job['job']); attempted.add(job['job']); reports.append(report); continue
        if not (dest / 'launch/accepted.json').exists():
            if (dest / 'launch/post_once.lock').exists():
                failure(job, RuntimeError('POST受理不明。再送せず、同版GETで確認が必要'))
                attempted.add(job['job']); failed.append(job['job'])
            continue
        attempted.add(job['job'])
        run = None
        try:
            status, _ = current(job, tok)
            if status['status'] not in ('complete', 'error', 'cancelAcknowledged'):
                active.append(job); continue
            if status['status'] != 'complete':
                save(HERE / 'stop_after_current.flag', dict(requested_at=stamp(), reason='terminal failed Notebook'))
            run = archive(job, tok)
            assert status['status'] == 'complete' and run is not None, 'Kaggle未完走または出力なし'
            report = verify_job(job)
            save(dest / 'recovery_report.json', report)
            completed.add(job['job']); reports.append(report)
            print('回収・全原票/ZIP検査合格:', job['name'], len(job['schedule']), '戦', flush=True)
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as exc:
            if isinstance(exc, urllib.error.HTTPError) and 400 <= exc.code < 500 and exc.code not in (408, 429):
                failure(job, exc, run); failed.append(job['job'])
            else:
                active.append(job); recovery_pending.append(job['job'])
                save(dest / 'recovery_pending.json', dict(observed_at=stamp(), type=type(exc).__name__, retry='same_version_GET_only'))
        except (AssertionError, RuntimeError, ValueError, KeyError, TypeError, OSError) as exc:
            failure(job, exc, run); failed.append(job['job'])
    stopped = bool(failed) or (HERE / 'stop_after_current.flag').exists()
    started = []
    if allow_starts and not recovery_pending:
        for job in ready_jobs(campaign, completed, active, attempted, stopped):
            try:
                require_saved()
                push(job, tok)
            except Exception as exc:
                # 受理後のGET失敗でも、実行中の他系統を回収してから終了する。
                save(HERE / 'stop_after_current.flag', dict(requested_at=stamp(), reason='launch check failed'))
                if (directory(job) / 'launch/accepted.json').exists():
                    active.append(job); attempted.add(job['job'])
                    save(directory(job) / 'launch_issue.json', dict(observed_at=stamp(), type=type(exc).__name__,
                        reason=safe_error(exc), retry='GET_only'))
                else:
                    failure(job, exc); failed.append(job['job']); attempted.add(job['job'])
                break
            active.append(job); attempted.add(job['job']); started.append(job['job'])
    summary = aggregate(reports, campaign)
    by_job = {job['job']: job for job in campaign['jobs']}
    confirmed_errors = sum(read(directory(by_job[index]) / 'failure_report.json')['confirmed_match_errors'] for index in failed)
    summary.update(failed_jobs=failed, confirmed_match_errors=confirmed_errors, all_match_errors_known=summary['status'] == 'complete')
    if failed:
        summary.update(status='failed_not_evaluable', decision='not_evaluable', submission_zip_offline_verified=False)
    save(HERE / 'aggregate.json', summary)
    status = ('complete' if len(completed) == len(campaign['jobs']) else 'failed_waiting_for_active_recovery' if stopped and active
        else 'failed_stopped_new_starts' if failed else 'stopped' if stopped else 'running')
    result = dict(status=status, campaign_id=campaign['campaign_id'], observed_at=stamp(), pid=os.getpid(),
        completed_jobs=sorted(completed), active_jobs=[j['job'] for j in active], failed_jobs=failed,
        recovery_pending_jobs=recovery_pending, started_this_cycle=started,
        confirmed_match_errors=confirmed_errors, all_match_errors_known=summary['all_match_errors_known'],
        pending_jobs=[j['job'] for j in campaign['jobs'] if j['job'] not in attempted],
        verified_matches=summary['verified_matches'], planned_matches=4, auto_adopt=False, candidate_selected=False,
        submission_zip_offline_verified=summary['submission_zip_offline_verified'], submitted=False,
        performance_samples_added=0, max_parallel=campaign['max_parallel'])
    save(HERE / 'controller_state.json', result)
    print('状態:', status, '検証済み:', summary['verified_matches'], '/4 実行中:', result['active_jobs'], flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--watch', action='store_true')
    parser.add_argument('--step', action='store_true')
    parser.add_argument('--recover-only', action='store_true')
    parser.add_argument('--stop-new', action='store_true')
    args = parser.parse_args()
    if args.stop_new:
        save(HERE / 'stop_after_current.flag', dict(requested_at=stamp())); return
    assert args.watch or args.step or args.recover_only
    socket.setdefaulttimeout(30)
    with (HERE / 'controller.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require_saved()
        save(HERE / 'controller_process.json', dict(pid=os.getpid(), started_at=stamp(), max_parallel=plan()['max_parallel']))
        deadline = time.monotonic() + plan()['monitor_hours'] * 3600
        while True:
            try:
                result = step(allow_starts=not args.recover_only)
                if not args.watch or result['status'] in ('complete', 'stopped', 'failed_stopped_new_starts'):
                    break
            except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as exc:
                save(HERE / 'network_pending.json', dict(observed_at=stamp(), type=type(exc).__name__, post_retry=False))
                if any((directory(j) / 'launch/post_once.lock').exists() and not (directory(j) / 'launch/accepted.json').exists() for j in plan()['jobs']):
                    save(HERE / 'stop_after_current.flag', dict(requested_at=stamp(), reason='POST acceptance unknown'))
                if not args.watch or isinstance(exc, urllib.error.HTTPError) and exc.code in (401, 403):
                    raise
            if time.monotonic() >= deadline:
                save(HERE / 'stop_after_current.flag', dict(requested_at=stamp(), reason='monitor time limit; no remote restart'))
                raise TimeoutError('監視4時間上限。Notebookは再開始しません')
            time.sleep(45)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        save(HERE / 'controller_failure.json', dict(status='controller_stopped', observed_at=stamp(),
            type=type(exc).__name__, reason=safe_error(exc), remote_jobs_not_cancelled=True, post_retry=False,
            submission_zip_offline_verified=False, submitted=False, performance_samples_added=0))
        print('監視停止:', type(exc).__name__, safe_error(exc), flush=True)
        raise SystemExit(1)
