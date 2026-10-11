"""7戦NotebookのGET監視・原本回収・独立検査。新規POSTを送らない。"""
import fcntl
import os
import time
from remote import *
from verify_recovery import verify


def main():
    socket.setdefaulttimeout(30)
    with (HERE/'watch.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require_saved()
        save(HERE/'watch-process.json', dict(pid=os.getpid(), started_at=stamp(), post_allowed=False))
        deadline = time.monotonic()+4*3600
        while True:
            try:
                status, _ = current(token())
                print(stamp(), '状態:', status['status'], flush=True)
                save(HERE/'watch-state.json', dict(status=status['status'], observed_at=stamp(), pid=os.getpid(), diagnostic_matches_verified=0, post_allowed=False))
                if status['status'] in ('complete', 'error', 'cancelAcknowledged'):
                    run = archive(token())
                    if status['status'] != 'complete' or run is None:
                        save(HERE/'failure_report.json', dict(status='failed_outputs_archived', observed_at=stamp(), remote_status=status, cause_confirmed=False, performance_samples_added=0))
                        break
                    report = verify()
                    save(HERE/'watch-state.json', dict(status='complete_verified', observed_at=stamp(), pid=os.getpid(), diagnostic_matches_verified=report['diagnostic_matches_verified'], post_allowed=False))
                    print('回収・独立検査合格: 7診断戦、性能追加0', flush=True)
                    break
            except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
                save(HERE/'network-pending.json', dict(type=type(exc).__name__, observed_at=stamp(), retry='GET_only'))
                print('GET通信待ち:', type(exc).__name__, flush=True)
                if isinstance(exc, urllib.error.HTTPError) and exc.code in (401,403): raise
            if time.monotonic() >= deadline: raise TimeoutError('4-hour monitor budget exceeded; no Notebook restarted')
            time.sleep(45)


if __name__ == '__main__':
    try: main()
    except Exception as exc:
        reason = re.sub(r'https?://\S+', '[URL]', str(exc).replace(token(), '[REDACTED]'))
        save(HERE/'watch-failure.json', dict(status='stopped', observed_at=stamp(), type=type(exc).__name__, reason=reason, post_allowed=False, remote_not_cancelled=True))
        print('監視停止:', type(exc).__name__, reason, flush=True)
        raise SystemExit(1)
