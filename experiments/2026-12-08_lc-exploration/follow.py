"""Kaggle現行公式CLIのSSE endpointでログを追跡。状態API・全出力回収と併用する。"""
import argparse
from collections import deque
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import signal
import time
import urllib.error
import urllib.parse
import urllib.request
from transport import API,token,open_api

UPSTREAM='https://github.com/Kaggle/kaggle-cli/blob/main/src/kaggle/api/kaggle_api_extended.py'
class SafeRedirect(urllib.request.HTTPRedirectHandler):
    """完了ログのGCSへのredirect等へAPI認証を転送しない。"""
    def redirect_request(self,request,fp,code,msg,headers,newurl):
        target=urllib.parse.urlsplit(newurl)
        if target.scheme.lower()!='https':
            raise urllib.error.HTTPError(newurl,code,'HTTPS redirect required',headers,fp)
        redirected=super().redirect_request(request,fp,code,msg,headers,newurl)
        def origin(url):
            value=urllib.parse.urlsplit(url)
            return value.scheme.lower(),value.hostname,value.port or (443 if value.scheme.lower()=='https' else 80)
        if redirected is not None and origin(request.full_url)!=origin(newurl):
            redirected.remove_header('Authorization')
        return redirected

def stamp():return datetime.now(timezone.utc).isoformat()
def version_label(version):
    value=str(version)
    number=value[1:] if value.startswith('v') else value
    if not number.isdigit() or int(number)<=0:raise ValueError('positive saved version required')
    return 'v'+str(int(number))

def events(response,seconds=45):
    """終了sentinelをNone、各ログをdictとして返す。受信内容を実行しない。"""
    if not response.headers.get('Content-Type','').lower().startswith('text/event-stream'):
        body=response.read().decode('utf-8',errors='replace')
        try:items=json.loads(body)
        except ValueError:items=[dict(data=line) for line in body.splitlines() if line]
        if not isinstance(items,list):items=[items]
        for item in items:
            if isinstance(item,dict):yield item
        yield None;return
    started=time.monotonic()
    while time.monotonic()-started<seconds:
        line=response.readline()
        if not line:return
        if not line.startswith(b'data:'):continue
        payload=line[5:].strip()
        if payload==b'END_OF_LOG':yield None;return
        try:item=json.loads(payload)
        except ValueError:item=dict(data=payload.decode('utf-8',errors='replace'))
        if isinstance(item,dict):yield item

def save(path,value):
    temporary=path.with_suffix('.saving')
    temporary.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2)+'\n');temporary.replace(path)

def initial_progress(out,state):
    continuity=Path(out)/'progress_continuity.json'
    if continuity.exists():
        previous=json.loads(continuity.read_text())
        if previous.get('event_count',0)>0 and previous.get('last_event_utc'):
            state.update(event_count=previous['event_count'],last_event_utc=previous['last_event_utc'],
                inherited_progress=previous,current_log_event_count=0)
    return state


def follow(kernel,version,out,terminal_state=None):
    owner,slug=kernel.split('/')
    if not all(x and all(c.isalnum() or c in '-_' for c in x) for x in (owner,slug)):raise ValueError('invalid kernel reference')
    label=version_label(version);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    log=out/'events.jsonl';state_path=out/'state.json'
    if log.exists() or state_path.exists():raise ValueError('refuse overwrite; use a fresh log directory')
    state=dict(status='following',pid=os.getpid(),kernel=kernel,version_label=label,started_utc=stamp(),
        upstream=UPSTREAM,event_count=0,recent=[],errors=[])
    initial_progress(out,state);inherited_count=state['event_count']
    seen=0;recent=deque(maxlen=8);size=0
    def interrupted(signum,frame):raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,interrupted)
    save(state_path,state)
    opener=urllib.request.build_opener(SafeRedirect());opener.addheaders=[('User-Agent','defence-ai-client/1.0')]
    try:
        while True:
            ended=False
            request=urllib.request.Request(API+'/kernels/logs/stream/'+kernel+'?versionLabel='+label,
                headers={'Authorization':'Bearer '+token(),'Accept':'text/event-stream, */*'})
            try:
                with open_api(request,opener=opener,timeout=10) as response:
                    state['last_contact_utc']=stamp()
                    for index,event in enumerate(events(response),1):
                        if event is None:ended=True;break
                        if index<=seen:continue
                        data=(json.dumps(event,ensure_ascii=False,allow_nan=False)+'\n').encode()
                        if size+len(data)>16*1024**2:raise RuntimeError('16MiB live log budget reached; preserve log and inspect')
                        with log.open('ab') as output:output.write(data)
                        seen=index;size+=len(data);text=str(event.get('data',''));recent.append(text)
                        if any(x in text for x in ('Traceback (most recent call last)','PapermillExecutionError','RuntimeError:','TimeOut','MemoryLimitExceed')):
                            state['errors'].append(dict(event=seen,data=text))
                        state.update(event_count=inherited_count+seen,current_log_event_count=seen,recent=list(recent),last_event_utc=stamp(),bytes=size);save(state_path,state)
            except urllib.error.HTTPError as exc:
                state['last_connection_note']='HTTP '+str(exc.code)
                if exc.code in (401,403):raise
            except OSError as exc:
                # Read timeout/reconnect is transport state, not a simulator/action timeout.
                state['last_connection_note']=type(exc).__name__+': '+str(exc)
            state['last_checked_utc']=stamp()
            if ended:state['status']='stream_ended';break
            if terminal_state and json.loads(Path(terminal_state).read_text())['status'] in ('complete','failed','stopped'):
                state['status']='terminal_status_observed';break
            save(state_path,state);time.sleep(45)
    except KeyboardInterrupt:state['status']='stopped_by_signal'
    except BaseException as exc:
        state.update(status='error',reason=type(exc).__name__+': '+str(exc));raise
    finally:
        state['finished_utc']=stamp();save(state_path,state)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel',required=True);parser.add_argument('--version',type=int,required=True)
    parser.add_argument('--out',type=Path,required=True);parser.add_argument('--terminal-state',type=Path)
    args=parser.parse_args();follow(args.kernel,args.version,args.out,args.terminal_state)
