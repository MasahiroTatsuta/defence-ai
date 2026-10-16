"""ユーザーの就寝中実行指示による4戦だけの監視。合格後のみ2件目、失敗/24hで停止。"""
from datetime import datetime,timezone
import os
from pathlib import Path
import subprocess
import sys
import time
from pool_data import read,save

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def stamp():return datetime.now(timezone.utc).isoformat()


def command(*args):
    subprocess.run([sys.executable,*map(str,args)],cwd=ROOT,check=True,timeout=1800)


def commit(paths,message):
    names=[str(Path(p).relative_to(ROOT)) for p in paths]
    subprocess.run(['git','add','--',*names],cwd=ROOT,check=True)
    # ユーザーが別にstageした変更をこの自動記録へ含めない。
    changed=subprocess.check_output(['git','diff','--name-only','HEAD','--',*names],cwd=ROOT,text=True)
    if changed: subprocess.run(['git','commit','--only','-m',message,'--',*names],cwd=ROOT,check=True)


def main():
    if not (HERE/'job01/post_once.lock').exists():raise RuntimeError('first job must be posted and checked before monitor starts')
    if (HERE/'watch.pid').exists():
        prior=int((HERE/'watch.pid').read_text())
        try:os.kill(prior,0)
        except ProcessLookupError:pass
        else:raise RuntimeError('another monitor is alive')
    (HERE/'watch.pid').write_text(str(os.getpid()))
    started=read(HERE/'watch_state.json')['started_utc'] if (HERE/'watch_state.json').exists() else stamp()
    caffeinate=subprocess.Popen(['/usr/bin/caffeinate','-ims','-w',str(os.getpid())])
    state=dict(status='monitoring',started_utc=started,pid=os.getpid(),caffeinate_pid=caffeinate.pid,
               completed_jobs=[],active_job=1,scope='adapter four diagnostic matches only')
    try:
        for number in (1,2):
            state['active_job']=number;save(HERE/'watch_state.json',state)
            if number==2 and not (HERE/'job02/post_once.lock').exists():
                command(HERE/'release_job.py')
                spec=read(HERE/'campaign.json')
                commit([ROOT/spec['jobs'][1]['notebook'],HERE/'job02_release.json'],
                       'Release second adapter pair after verified first recovery')
                command(HERE/'launch.py','preflight','--job','2')
                commit([HERE/'job02/execution.json',HERE/'job02/preflight'],
                       'Pin second adapter job before one-time POST')
                command(HERE/'launch.py','push','--job','2')
            while True:
                elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(started)).total_seconds()
                if elapsed>86400:raise RuntimeError('24h monitoring deadline reached')
                command(HERE/'launch.py','status','--job',number)
                status=read(HERE/f'job{number:02d}/latest-status.json')['status']
                state.update(last_observed_utc=stamp(),kernel_status=status);save(HERE/'watch_state.json',state)
                if status in ('complete','error','cancelAcknowledged'):
                    command(HERE/'launch.py','recover','--job',number)
                    report=read(HERE/f'job{number:02d}/recovery_report.json')
                    if report['status']!='api_and_all_files_verified':raise RuntimeError('recovery failed')
                    state['completed_jobs'].append(number);save(HERE/'watch_state.json',state)
                    commit([HERE/f'job{number:02d}'],f'Recover adapter diagnostic job {number} with all raw evidence')
                    break
                time.sleep(30)
        state.update(status='complete',active_job=None,finished_utc=stamp(),verified_adapter_matches=4)
    except BaseException as exc:
        state.update(status='stopped',finished_utc=stamp(),reason=type(exc).__name__+': '+str(exc))
        raise
    finally:
        save(HERE/'watch_state.json',state)
        caffeinate.terminate()
        commit([HERE/'watch_state.json'],'Record adapter monitor completion or stop')


if __name__=='__main__':main()
