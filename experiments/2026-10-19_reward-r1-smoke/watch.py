"""30秒GETとSSE併用。終端で成功/失敗とも全回収。自動POSTなし。"""
import os
import socket
import subprocess
import sys
import time
import urllib.parse
from common import HERE, ROOT, OWNER, read, save, stamp, verified_tls


def main():
    verified_tls()
    sys.path.insert(0,str(ROOT/'kaggle_nb'))
    from fetch_kernel import API, get, token
    socket.setdefaulttimeout(40)
    execution = read(HERE/'job01/execution.json')
    state = dict(status='watching',pid=os.getpid(),active_session=True,slug=execution['slug'],started_utc=stamp(),interval_seconds=30)
    save(HERE/'watch_state.json',state)
    live = subprocess.Popen([sys.executable,'-B',str(ROOT/'kaggle_nb/follow_logs.py'),
        '--kernel',OWNER+'/'+execution['slug'],'--version','1','--out',str(HERE/'live'),
        '--terminal-state',str(HERE/'watch_state.json')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    state['sse_pid'] = live.pid
    previous = None
    try:
        query = urllib.parse.urlencode(dict(user_name=OWNER,kernel_slug=execution['slug']))
        while True:
            try:
                response = get(API+'/kernels/status?'+query,token())
                status = response['status']
                state.update(remote_status=status,checked_utc=stamp())
                if status != previous:
                    print(stamp(),execution['slug'],status,flush=True)
                    previous = status
                save(HERE/'watch_state.json',state)
                if status in ('complete','error','cancelAcknowledged'):
                    state['status'] = 'recovering'
                    save(HERE/'watch_state.json',state)
                    result = subprocess.run([sys.executable,'-B',str(HERE/'launch.py'),'recover'])
                    state.update(status='complete' if result.returncode==0 else 'failed',active_session=False,
                                 recovery_exit=result.returncode,finished_utc=stamp())
                    save(HERE/'watch_state.json',state)
                    return result.returncode
            except (OSError, ValueError) as exc:
                note = type(exc).__name__+': '+str(exc)
                if state.get('connection_note') != note:
                    print(stamp(),note,flush=True)
                state['connection_note'] = note
                save(HERE/'watch_state.json',state)
            time.sleep(30)
    finally:
        if live.poll() is None:
            live.terminate()
            try:
                live.wait(timeout=15)
            except subprocess.TimeoutExpired:
                live.kill()
                live.wait(timeout=5)
        state['sse_exit'] = live.returncode
        save(HERE/'watch_state.json',state)


if __name__ == '__main__':
    sys.exit(main())
