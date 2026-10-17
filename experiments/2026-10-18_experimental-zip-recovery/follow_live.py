"""現行公式CLIと同じSSEで実行中ログを低負荷で保存。依存追加なし。"""
from collections import deque
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import socket
import sys
import time
import urllib.request

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'kaggle_nb'))
from fetch_kernel import API,token
SOURCE='https://github.com/Kaggle/kaggle-cli/blob/main/src/kaggle/api/kaggle_api_extended.py'
SOURCE_SHA='8451a5eb7ad0fbb1e86162954291ed15a7e9a8c2721af133e1519a983cd0bd34'
def stamp():return datetime.now(timezone.utc).isoformat()
def save(path,value):
    temp=path.with_suffix('.saving');temp.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2)+'\n');temp.replace(path)

def main():
    state_path=HERE/'live_follow_state.json';output=HERE/'kernel277_live_events.jsonl'
    assert not output.exists() and not state_path.exists(),'do not overwrite a previous live monitor'
    seen=0;recent=deque(maxlen=8);errors=[]
    state=dict(status='following',pid=os.getpid(),started_utc=stamp(),kernel='masahirotatsuta/defence-ai277',version=1,
        upstream=SOURCE,upstream_source_sha256=SOURCE_SHA,event_count=0,errors=[],native_started_utc='2026-10-17T18:28:59+00:00')
    save(state_path,state)
    while True:
        request=urllib.request.Request(API+'/kernels/logs/stream/masahirotatsuta/defence-ai277?versionLabel=v1',
            headers={'Authorization':'Bearer '+token(),'Accept':'text/event-stream, */*'})
        ended=False;index=0;start=time.monotonic()
        try:
            with urllib.request.urlopen(request,timeout=10) as response:
                state['last_contact_utc']=stamp()
                if not response.headers.get('Content-Type','').startswith('text/event-stream'):
                    body=response.read();parsed=json.loads(body);events=parsed if isinstance(parsed,list) else [parsed]
                    iterator=iter(events);ended=True
                else:
                    def sse():
                        nonlocal ended
                        while time.monotonic()-start<45:
                            line=response.readline()
                            if not line:break
                            if not line.startswith(b'data:'):continue
                            payload=line[5:].strip()
                            if payload==b'END_OF_LOG':ended=True;break
                            try:yield json.loads(payload)
                            except ValueError:yield dict(data=payload.decode(errors='replace'))
                    iterator=sse()
                for event in iterator:
                    index+=1
                    if index<=seen:continue
                    with output.open('a') as f:f.write(json.dumps(event,ensure_ascii=False,allow_nan=False)+'\n')
                    seen=index;data=str(event.get('data',''));recent.append(data)
                    if any(t in data for t in ('Traceback (most recent call last)','PapermillExecutionError','RuntimeError:','TimeOut','MemoryLimitExceed')):
                        errors.append(dict(event=seen,data=data))
                    state.update(event_count=seen,last_event_utc=stamp(),recent=list(recent),errors=errors)
                    save(state_path,state)
        except (OSError,ValueError) as exc:
            state.update(last_connection_note=type(exc).__name__+': '+str(exc))
        state.update(event_count=seen,last_checked_utc=stamp(),recent=list(recent),errors=errors)
        if ended:
            state.update(status='stream_ended',finished_utc=stamp());save(state_path,state);return
        native=ROOT/'experiments/2026-10-17_cpu-timing-resume/resume_watch_state.json'
        if json.loads(native.read_text())['status'] in ('complete','failed'):
            state.update(status='terminal_status_observed',finished_utc=stamp());save(state_path,state);return
        save(state_path,state);time.sleep(20)

if __name__=='__main__':main()
