"""試行ごとに30秒監視・SSE・300秒無応答検出・全回収。状態変化だけ出力。"""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time
from common import HERE,ROOT,OWNER,read,save,stamp
import launch


def alive(pid):
    if not pid:return False
    try:os.kill(pid,0);return True
    except ProcessLookupError:return False


def prepare_live(attempt):
    live_path=attempt/'live';previous={}
    if live_path.exists():
        if (live_path/'state.json').exists():previous=read(live_path/'state.json')
        saved=attempt/('live_previous_'+str(time.time_ns()));live_path.rename(saved)
        previous['preserved_source']=str(saved/'state.json')
    live_path.mkdir(parents=True)
    if previous:save(live_path/'progress_continuity.json',previous)
    return live_path


def main(attempt):
    attempt=Path(attempt).resolve();execution=read(attempt/'job01/execution.json')
    prior=read(attempt/'watch_state.json') if (attempt/'watch_state.json').exists() else {}
    state=dict(status='watching',pid=os.getpid(),active_session=True,slug=execution['slug'],started_utc=prior.get('started_utc',stamp()),interval_seconds=60)
    if prior.get('remote_status'):state['remote_status']=prior['remote_status']
    save(attempt/'watch_state.json',state)
    owned=[]
    if alive(prior.get('sse_pid')):
        state.update(sse_pid=prior['sse_pid'],sse_adopted=True)
    else:
        # A dead logger's immutable files must never be overwritten on restart.
        live_path=prepare_live(attempt)
        live=subprocess.Popen([sys.executable,'-B',str(HERE/'follow.py'),'--kernel',OWNER+'/'+execution['slug'],
            '--version','1','--out',str(live_path),'--terminal-state',str(attempt/'watch_state.json')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        owned.append(live);state['sse_pid']=live.pid
        # The response timer must see preserved actual progress before it starts.
        ready_until=time.monotonic()+10
        while not (live_path/'state.json').exists():
            if live.poll() is not None or time.monotonic()>=ready_until:
                raise RuntimeError('SSE progress state unavailable on resume')
            time.sleep(.05)
    if alive(prior.get('response_watch_pid')):
        state.update(response_watch_pid=prior['response_watch_pid'],response_watch_adopted=True)
    else:
        response=subprocess.Popen([sys.executable,'-B',str(ROOT/'kaggle_nb/response_watch.py'),'--experiment',str(attempt),'--watch'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        owned.append(response);state['response_watch_pid']=response.pid
    save(attempt/'watch_state.json',state)
    previous=None
    try:
        while True:
            if (attempt/'response_watch/retry_request.json').exists() and state.get('remote_status') not in launch.TERMINAL:
                state['retry_required']=True;save(attempt/'watch_state.json',state)
            try:
                status=launch.get(launch.API+'/kernels/status?'+launch.query(execution['slug']),launch.token())['status']
                state.update(remote_status=status,checked_utc=stamp(),connection_error_active=False)
                if status!=previous:print(stamp(),execution['slug'],status,flush=True);previous=status
                if (attempt/'response_watch/retry_request.json').exists() and status not in launch.TERMINAL:state['retry_required']=True
                save(attempt/'watch_state.json',state)
                if status in launch.TERMINAL:
                    state['status']='recovering';save(attempt/'watch_state.json',state)
                    try:
                        report,size=launch.recover(attempt)
                        state.update(status='complete',raw_bytes=size,verified_matches=report['verified_matches'],active_session=False,finished_utc=stamp())
                    except (OSError,TimeoutError):raise
                    except Exception as exc:
                        state.update(status='failed',reason=type(exc).__name__+': '+str(exc),active_session=False,finished_utc=stamp())
                    save(attempt/'watch_state.json',state);return
            except (OSError,ValueError) as exc:
                note=type(exc).__name__+': '+str(exc)
                if state.get('connection_note')!=note:print(stamp(),note,flush=True)
                state['connection_note']=note;state['connection_error_active']=True;save(attempt/'watch_state.json',state)
            time.sleep(60)
    finally:
        for process in owned:
            if process.poll() is None:
                process.terminate()
                try:process.wait(timeout=15)
                except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
        state.update(owned_monitor_exits={str(p.pid):p.returncode for p in owned},
            adopted_monitors_exit_on_terminal_state=True)
        save(attempt/'watch_state.json',state)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('attempt',type=Path);main(p.parse_args().attempt)
