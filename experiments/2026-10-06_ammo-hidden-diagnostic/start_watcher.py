"""Start a saved diagnostic controller and tie idle-sleep inhibition to it."""
import fcntl
import os
from pathlib import Path
import subprocess
import sys
from campaign_common import HERE, ROOT, save, plan, read
from remote import require_saved, stamp


def main():
    assert sys.argv[1:] == ['--launch'], 'use --launch only for the authorized saved campaign'
    require_saved()
    with (HERE/'controller.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
    if (HERE/'watcher_start.json').exists():
        previous = read(HERE/'watcher_start.json')
        try: os.kill(previous['controller_pid'],0)
        except ProcessLookupError: pass
        else: raise RuntimeError('watcher is already running')
    import certifi
    environment = dict(os.environ, SSL_CERT_FILE=certifi.where())
    with (HERE/'controller.log').open('ab',buffering=0) as output:
        child = subprocess.Popen([sys.executable,'-u',str(HERE/'controller.py'),'--watch'],cwd=ROOT,
            env=environment,stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
        inhibitor = subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(child.pid)],cwd=ROOT,
            stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
    evidence = dict(started_at=stamp(),controller_pid=child.pid,caffeinate_pid=inhibitor.pid,
        campaign_id=plan()['campaign_id'],implementation_commit=subprocess.check_output(['git','rev-parse','--short','HEAD'],cwd=ROOT,text=True).strip(),
        maximum_parallel_jobs=1,diagnostic_matches=0,diagnostic_forward_calls=8,conditional_resume_forward_calls=8,automatic_adoption=False,
        certificate_verification=True)
    save(HERE/'watcher_start.json',evidence)
    print('監視開始:',child.pid,'idle sleep抑制:',inhibitor.pid,flush=True)


if __name__ == '__main__': main()
