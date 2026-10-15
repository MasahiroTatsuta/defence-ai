"""起動済みの修正後1対だけをGET監視・回収。POST/後続起動/CPU再抽選なし。"""
import os
import time
import urllib.error
from launch import HERE, current, recover_now, save, stamp, token


def main():
    save(HERE/'monitor_process.json',dict(pid=os.getpid(),started_at=stamp(),scope='only already accepted job01',post_retry=False))
    deadline=time.monotonic()+14400
    while time.monotonic()<deadline:
        try:
            status=current()['status']
            save(HERE/'monitor_state.json',dict(status=status,checked_at=stamp(),pid=os.getpid(),subsequent_jobs_started=0))
            if status in ('complete','error','cancelAcknowledged'):
                recover_now()
                save(HERE/'monitor_state.json',dict(status='finished_recovery',remote_status=status,checked_at=stamp(),
                    pid=os.getpid(),subsequent_jobs_started=0))
                return
        except (urllib.error.URLError,TimeoutError,ConnectionError) as exc:
            save(HERE/'network_pending.json',dict(type=type(exc).__name__,checked_at=stamp(),retry='GET only'))
        time.sleep(30)
    raise TimeoutError('監視4時間上限。再POST/再起動なし')


if __name__=='__main__':
    try:main()
    except BaseException as exc:
        reason=str(exc).replace(token() or 'NEVER_CREDENTIAL', '[REDACTED]')
        save(HERE/'monitor_failure.json',dict(type=type(exc).__name__,reason=reason,at=stamp(),post_retry=False))
        print('監視停止:',type(exc).__name__,flush=True)
        raise SystemExit(1)
