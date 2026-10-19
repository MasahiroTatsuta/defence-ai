"""所有するRay子孫を追跡し、実barrier+3h+300秒で強制終了する親watchdog。"""
from pathlib import Path
import subprocess
import time
from io_utils import read

def hard_limit(start,timeout,deadline,clockfile):
    limit=min(start+timeout,deadline-30)
    if clockfile.exists():
        clock=read(clockfile);limit=min(limit,clock['deadline']+300)
    else:limit=min(limit,start+120)
    return limit

def run(command,logfile,*,timeout,deadline,cwd,env):
    import psutil
    logfile=Path(logfile);clockfile=logfile.parent/'clock.json';start=time.monotonic();owned={};proc=None
    def capture():
        if proc is None:return
        try:
            parent=psutil.Process(proc.pid)
            for p in [parent]+parent.children(recursive=True):owned[p.pid]=p.create_time()
        except psutil.NoSuchProcess:pass
    def alive():
        result=[]
        for pid,birth in owned.items():
            try:
                p=psutil.Process(pid)
                if p.create_time()==birth and p.status()!=psutil.STATUS_ZOMBIE:result.append(p)
            except psutil.NoSuchProcess:pass
        return result
    print('開始:',logfile,flush=True)
    with logfile.open('w') as log:
        try:
            proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,cwd=cwd,env=env,start_new_session=True)
            last=start
            while proc.poll() is None:
                capture();now=time.monotonic();limit=hard_limit(start,timeout,deadline,clockfile)
                if now>=limit:
                    for p in alive():
                        try:p.kill()
                        except psutil.NoSuchProcess:pass
                    raise TimeoutError('arm readiness/barrier+drain watchdog: '+str(logfile))
                if now-last>=30:print(logfile.parent.name,'実行中',round((now-start)/60,1),'分',flush=True);last=now
                time.sleep(min(.5,max(.001,limit-now)))
            if proc.returncode!=0:raise RuntimeError('arm process failed: '+str(logfile))
        finally:
            capture()
            for p in alive():
                try:p.terminate()
                except psutil.NoSuchProcess:pass
            _,pending=psutil.wait_procs(alive(),timeout=5)
            for p in pending:
                try:p.kill()
                except psutil.NoSuchProcess:pass
            psutil.wait_procs(pending,timeout=5)
            if proc is not None:proc.wait(timeout=5)
    print('完了:',logfile,flush=True)
