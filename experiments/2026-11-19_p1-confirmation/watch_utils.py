import os,signal,subprocess,sys
from common import HERE,ROOT,OWNER,read,save,sha,stamp
def follower(attempt):
    path=attempt/'live/state.json'
    if path.exists():
        old=read(path);pid=old.get('pid')
        if pid:
            command=subprocess.run(['ps','-p',str(pid),'-o','command='],capture_output=True,text=True).stdout
            if str(HERE/'follow.py') in command:return pid
        # Keep old stream and resume from a new directory with explicit continuity.
        number=1
        while (attempt/f'live_archive_{number}').exists():number+=1
        old_dir=attempt/f'live_archive_{number}';(attempt/'live').rename(old_dir)
        (attempt/'live').mkdir();save(attempt/'live/progress_continuity.json',old)
    e=read(attempt/'job01/execution.json')
    with (attempt/'follow.log').open('ab') as log:
        p=subprocess.Popen([sys.executable,'-B',str(HERE/'follow.py'),'--kernel',OWNER+'/'+e['slug'],'--version','1','--out',str(attempt/'live')],stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
    return p.pid


def stop_follower(pid):
    command=subprocess.run(['ps','-p',str(pid),'-o','command='],capture_output=True,text=True).stdout
    if str(HERE/'follow.py') in command:
        try:os.kill(pid,signal.SIGTERM)
        except ProcessLookupError:pass

