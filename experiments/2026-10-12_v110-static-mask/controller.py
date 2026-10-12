"""開始済み初回診断をGETだけで回収する。POSTはremote.py pushから一度だけ。"""
import argparse
import fcntl
import http.client
import os
import time
from remote import *
from verify_job import verify_job


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--watch', action='store_true')
    args = parser.parse_args()
    require_saved()
    job, = plan()['jobs']
    assert (directory(job) / 'launch/accepted.json').is_file()
    deadline = time.monotonic() + 4 * 3600
    with (HERE / 'controller.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        save(HERE / 'controller_process.json', dict(pid=os.getpid(), started_at=stamp()))
        while True:
            try:
                status, _ = current(job, token())
                state = dict(status=status['status'], observed_at=stamp(), active_jobs=1,
                             performance_samples_added=0, auto_adopt=False, candidate_selected=False)
                if status['status'] in ('complete', 'error', 'cancelAcknowledged'):
                    run = archive(job, token())
                    if status['status'] == 'complete':
                        report = verify_job(job)
                        save(directory(job) / 'recovery_report.json', report)
                        state.update(status='complete', active_jobs=0, checks=report['checks'])
                    else:
                        state.update(status='failed_recovered', active_jobs=0,
                                     reason='Kaggle未完走。原本保持。', run_directory=str(run) if run else None)
                    save(HERE / 'controller_state.json', state)
                    print(state, flush=True)
                    break
                save(HERE / 'controller_state.json', state)
                print(status['status'], flush=True)
            except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as exc:
                save(HERE / 'network_pending.json', dict(observed_at=stamp(), type=type(exc).__name__, post_retry=False))
                if isinstance(exc, urllib.error.HTTPError) and exc.code in (401, 403):
                    raise
            if not args.watch:
                break
            if time.monotonic() >= deadline:
                raise TimeoutError('GET監視4時間上限、再POSTなし')
            time.sleep(30)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        save(HERE / 'controller_failure.json', dict(observed_at=stamp(), type=type(exc).__name__,
            reason=safe_error(exc), post_retry=False))
        raise SystemExit(1)
