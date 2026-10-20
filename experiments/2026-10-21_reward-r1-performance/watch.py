"""試行ごとに30秒監視・SSE・300秒無応答検出・全回収。状態変化だけ出力。"""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time
from common import ROOT,OWNER,read,save,stamp
import launch


def main(attempt):
    attempt=Path(attempt).resolve();execution=read(attempt/'job01/execution.json')
    state=dict(status='watching',pid=os.getpid(),active_session=True,slug=execution['slug'],started_utc=stamp(),interval_seconds=30)
    save(attempt/'watch_state.json',state)
    live=subprocess.Popen([sys.executable,'-B',str(ROOT/'kaggle_nb/follow_logs.py'),'--kernel',OWNER+'/'+execution['slug'],
        '--version','1','--out',str(attempt/'live'),'--terminal-state',str(attempt/'watch_state.json')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    response=subprocess.Popen([sys.executable,'-B',str(ROOT/'kaggle_nb/response_watch.py'),'--experiment',str(attempt),'--watch'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    state.update(sse_pid=live.pid,response_watch_pid=response.pid);save(attempt/'watch_state.json',state)
    previous=None
    try:
        while True:
            if (attempt/'response_watch/retry_request.json').exists() and state.get('remote_status') not in launch.TERMINAL:
                state['retry_required']=True;save(attempt/'watch_state.json',state)
            try:
                status=launch.get(launch.API+'/kernels/status?'+launch.query(execution['slug']),launch.token())['status']
                state.update(remote_status=status,checked_utc=stamp())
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
                state['connection_note']=note;save(attempt/'watch_state.json',state)
            time.sleep(30)
    finally:
        for process in (live,response):
            if process.poll() is None:
                process.terminate()
                try:process.wait(timeout=15)
                except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
        state.update(sse_exit=live.returncode,response_watch_exit=response.returncode)
        save(attempt/'watch_state.json',state)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('attempt',type=Path);main(p.parse_args().attempt)
