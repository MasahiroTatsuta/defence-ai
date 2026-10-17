"""276のnative成功/回収監査後、未着手277の3戦だけを監視・全回収。"""
from datetime import datetime,timezone
import os
from pathlib import Path
import subprocess
import sys
import time
from pool_data import read,save
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]

def main():
    os.environ['PYTHONDONTWRITEBYTECODE']='1'
    assert read(HERE/'job01/audit.json')['status']=='passed' and (HERE/'job02/post_once.lock').exists()
    assert not (HERE/'resume_watch_state.json').exists()
    state=dict(status='monitoring',pid=os.getpid(),started_utc=datetime.now(timezone.utc).isoformat(),active_jobs=[2],
        completed_jobs=[1],failed_jobs=[],scope='remaining three; original local recovery failure retained')
    caffeinate=subprocess.Popen(['/usr/bin/caffeinate','-dimsu','-w',str(os.getpid())]);state['caffeinate_pid']=caffeinate.pid
    def command(*args):subprocess.run([sys.executable,'-B',*map(str,args)],cwd=ROOT,check=True,timeout=2400)
    try:
        while True:
            command(HERE/'launch.py','status','--job',2)
            status=read(HERE/'job02/latest-status.json')['status']
            state.update(last_observed_utc=datetime.now(timezone.utc).isoformat(),kernel_status=status);save(HERE/'resume_watch_state.json',state)
            if status in ('complete','error','cancelAcknowledged'):
                state['status']='recovering';save(HERE/'resume_watch_state.json',state)
                command(HERE/'launch.py','recover','--job',2);command(HERE/'audit_local.py','--job',2)
                state.update(status='complete',active_jobs=[],completed_jobs=[1,2],finished_utc=datetime.now(timezone.utc).isoformat());break
            time.sleep(30)
    except BaseException as exc:
        state.update(status='failed',failed_jobs=[2],reason=type(exc).__name__+': '+str(exc));raise
    finally:save(HERE/'resume_watch_state.json',state);caffeinate.terminate()

if __name__=='__main__':main()
