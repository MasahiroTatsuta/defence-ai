"""同じセッションで18戦全回収まで監視。最初3戦監査後のみ残りを最大3並列。"""
from datetime import datetime,timezone
from pathlib import Path
import os,subprocess,sys,time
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
    if not (HERE/'job01/post_once.lock').exists():raise ValueError('post first job before monitoring')
    if (HERE/'watch_state.json').exists():raise ValueError('do not overwrite prior watch state')
    state=dict(status='monitoring',pid=os.getpid(),started_utc=stamp(),completed_jobs=[],active_jobs=[1],failed_jobs=[],scope='timing pair2 then unstarted triple3; no performance adoption')
    caffeinate=subprocess.Popen(['/usr/bin/caffeinate','-dimsu','-w',str(os.getpid())]);state['caffeinate_pid']=caffeinate.pid
    save(HERE/'watch_state.json',state)
    current=dict(runtime=str(HERE.relative_to(ROOT)),monitor_pid=os.getpid(),known_completed_matches=0)
    current.update(status='monitoring',active_session=True,watch_status_file=str((HERE/'watch_state.json').relative_to(ROOT)),watch_pid=os.getpid(),caffeinate_pid=caffeinate.pid,scope='CPU timing pair plus remaining triple')
    save(ROOT/'experiments/2026-10-17_pool-watch/current.json',current)
    try:
        released=False
        while state['active_jobs']:
            for number in list(state['active_jobs']):
                command(HERE/'launch.py','status','--job',number)
                status=read(HERE/f'job{number:02d}/latest-status.json')['status']
                state.update(last_observed_utc=stamp(),kernel_status=status,checking_job=number);save(HERE/'watch_state.json',state)
                if status not in ('complete','error','cancelAcknowledged'):continue
                state['status']='recovering';save(HERE/'watch_state.json',state)
                # 失敗Notebookも原本を必ず回収し、他の実行中Notebookの回収を継続する。
                try:
                    command(HERE/'launch.py','recover','--job',number)
                    command(HERE/'audit_local.py','--job',number)
                except subprocess.CalledProcessError:
                    state['failed_jobs'].append(number)
                else:
                    state['completed_jobs'].append(number)
                state['active_jobs'].remove(number);state['status']='monitoring';save(HERE/'watch_state.json',state)
                commit([HERE/f'job{number:02d}'],f'Recover CPU trained-weight diagnostic job {number} with raw evidence')
            if not released and state['completed_jobs']==[1] and not state['failed_jobs']:
                command(HERE/'release_job.py');spec=read(HERE/'campaign.json')
                paths=[ROOT/j['notebook'] for j in spec['jobs'][1:]]+[HERE/f'job{n:02d}_release.json' for n in (2,)]
                commit(paths,'Release remaining fifteen CPU diagnostic cards after first triple recovery and audit')
                for number in (2,):
                    command(HERE/'launch.py','preflight','--job',number)
                    commit([HERE/f'job{number:02d}/execution.json',HERE/f'job{number:02d}/preflight'],f'Pin CPU diagnostic job {number} execution before POST')
                    command(HERE/'launch.py','push','--job',number)
                    state['active_jobs'].append(number);save(HERE/'watch_state.json',state)
                released=True
            if state['active_jobs']:
                if (datetime.now(timezone.utc)-datetime.fromisoformat(state['started_utc'])).total_seconds()>86400:raise TimeoutError('fixed 24h monitor deadline')
                time.sleep(30)
        state.update(status='failed' if state['failed_jobs'] else 'complete',finished_utc=stamp(),verified_matches=sum(read(HERE/f'job{n:02d}/audit.json')['verified_matches'] for n in state['completed_jobs']))
    except BaseException as exc:
        state.update(status='stopped',reason=type(exc).__name__+': '+str(exc),stopped_utc=stamp());raise
    finally:
        save(HERE/'watch_state.json',state);caffeinate.terminate()
if __name__=='__main__':main()
