"""実ZIP14戦の低負荷監視・全回収。同セッション中の修正判断はCodexが行う。"""
from datetime import datetime,timezone
import os
from pathlib import Path
import subprocess
import sys
import time
from pool_data import read,save
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def stamp():return datetime.now(timezone.utc).isoformat()
def command(*args):subprocess.run([sys.executable,*map(str,args)],cwd=ROOT,check=True,timeout=2400)
def commit(paths,message):
    names=[str(Path(p).relative_to(ROOT)) for p in paths]
    subprocess.run(['git','add','--',*names],cwd=ROOT,check=True)
    changed=subprocess.check_output(['git','diff','--name-only','HEAD','--',*names],cwd=ROOT,text=True)
    if changed:subprocess.run(['git','commit','--only','-m',message,'--',*names],cwd=ROOT,check=True)

def main():
    os.environ['PYTHONDONTWRITEBYTECODE']='1'
    assert (HERE/'job01/post_once.lock').exists() and not (HERE/'watch_state.json').exists()
    state=dict(status='monitoring',pid=os.getpid(),started_utc=stamp(),active_jobs=[1],completed_jobs=[],failed_jobs=[],
        scope='actual experimental A/B ZIP compatibility14; strength unknown, no public upload')
    caffeinate=subprocess.Popen(['/usr/bin/caffeinate','-dimsu','-w',str(os.getpid())]);state['caffeinate_pid']=caffeinate.pid
    save(HERE/'watch_state.json',state)
    save(ROOT/'experiments/2026-10-17_pool-watch/current.json',dict(runtime=str(HERE.relative_to(ROOT)),
        status='monitoring',active_session=True,watch_pid=os.getpid(),monitor_pid=os.getpid(),caffeinate_pid=caffeinate.pid,
        watch_status_file=str((HERE/'watch_state.json').relative_to(ROOT))))
    try:
        while state['active_jobs']:
            for n in list(state['active_jobs']):
                command(HERE/'launch.py','status','--job',n)
                status=read(HERE/f'job{n:02d}/latest-status.json')['status']
                state.update(last_observed_utc=stamp(),checking_job=n,kernel_status=status);save(HERE/'watch_state.json',state)
                if status not in ('complete','error','cancelAcknowledged'):continue
                state['status']='recovering';save(HERE/'watch_state.json',state)
                try:
                    command(HERE/'launch.py','recover','--job',n);command(HERE/'audit_local.py','--job',n)
                except subprocess.CalledProcessError:state['failed_jobs'].append(n)
                else:state['completed_jobs'].append(n)
                state['active_jobs'].remove(n);state['status']='monitoring';save(HERE/'watch_state.json',state)
                commit([HERE/f'job{n:02d}'],f'Recover actual experimental ZIP compatibility job {n} and all raw evidence')
            if not state['failed_jobs']:
                for n,requires in [(2,[1]),(3,[1]),(4,[3])]:
                    if n in state['active_jobs']+state['completed_jobs'] or not set(requires)<=set(state['completed_jobs']):continue
                    command(HERE/'release_job.py','--job',n);job=read(HERE/'campaign.json')['jobs'][n-1]
                    commit([ROOT/job['notebook'],HERE/f'job{n:02d}_release.json'],f'Release actual ZIP job {n} after full predecessor recovery')
                    command(HERE/'launch.py','preflight','--job',n)
                    commit([HERE/f'job{n:02d}/execution.json',HERE/f'job{n:02d}/preflight'],f'Pin actual ZIP job {n} before POST')
                    command(HERE/'launch.py','push','--job',n);state['active_jobs'].append(n);save(HERE/'watch_state.json',state)
            if state['active_jobs']:
                assert (datetime.now(timezone.utc)-datetime.fromisoformat(state['started_utc'])).total_seconds()<86400
                time.sleep(30)
        state.update(status='failed' if state['failed_jobs'] else 'complete',finished_utc=stamp(),
            verified_matches=sum(read(HERE/f'job{n:02d}/audit.json')['verified_matches'] for n in state['completed_jobs']))
    except BaseException as exc:
        state.update(status='stopped',reason=type(exc).__name__+': '+str(exc),stopped_utc=stamp());raise
    finally:save(HERE/'watch_state.json',state);caffeinate.terminate()

if __name__=='__main__':main()
