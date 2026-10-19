"""30秒間隔の状態監視。終端で全回収を実行し、失敗は成功に変換しない。"""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from build import HERE, ROOT, read, save
sys.path.insert(0, str(ROOT/'kaggle_nb'))
from fetch_kernel import API, get, token
import urllib.parse

def main():
    socket.setdefaulttimeout(40)
    execution=read(HERE/'job01/execution.json')
    state=dict(status='running',pid=os.getpid(),slug=execution['slug'])
    previous=None
    query=urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug=execution['slug']))
    while True:
        state['checked_utc']=datetime.now(timezone.utc).isoformat()
        try:
            value=get(API+'/kernels/status?'+query,token())
            status=value['status'];state['remote_status']=status
            if status!=previous:print(state['checked_utc'],status,flush=True);previous=status
            save(HERE/'watch_state.json',state)
            if status in ('complete','error','cancelAcknowledged'):
                result=subprocess.run([sys.executable,'-B',str(HERE/'launch.py'),'recover','--job','1'])
                state.update(status='complete' if result.returncode==0 else 'failed',recovery_exit=result.returncode)
                save(HERE/'watch_state.json',state)
                return result.returncode
        except (OSError,ValueError) as exc:
            note=type(exc).__name__+': '+str(exc)
            if state.get('connection_note')!=note:print(state['checked_utc'],note,flush=True)
            state['connection_note']=note;save(HERE/'watch_state.json',state)
        time.sleep(30)

if __name__=='__main__':sys.exit(main())
