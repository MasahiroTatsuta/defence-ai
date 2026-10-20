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
    response_monitor = subprocess.Popen([sys.executable,'-B',str(ROOT/'kaggle_nb/response_watch.py'),
        '--experiment',str(HERE),'--watch'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    state['response_watch_pid'] = response_monitor.pid
    awake = None
    if sys.platform == 'darwin':
        awake = subprocess.Popen(['caffeinate','-dimsu','-w',str(os.getpid())],
                                 stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        state['caffeinate_pid'] = awake.pid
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
                request = HERE/'response_watch/retry_request.json'
                if request.exists() and not state.get('retry_required') and status not in ('complete','error','cancelAcknowledged'):
                    state['retry_required'] = True
                    print('300秒無応答: 同条件の新規アップロードが必要。旧版の監視/回収は継続。',flush=True)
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
    except KeyboardInterrupt:
        state.update(status='stopped',active_session=False,finished_utc=stamp())
        raise
    finally:
        if live.poll() is None:
            live.terminate()
            try:
                live.wait(timeout=15)
            except subprocess.TimeoutExpired:
                live.kill()
                live.wait(timeout=5)
        if response_monitor.poll() is None:
            response_monitor.terminate()
            response_monitor.wait(timeout=15)
        state['response_watch_exit'] = response_monitor.returncode
        if awake is not None and awake.poll() is None:
            awake.terminate()
            awake.wait(timeout=15)
        state['sse_exit'] = live.returncode
        save(HERE/'watch_state.json',state)


if __name__ == '__main__':
    sys.exit(main())
