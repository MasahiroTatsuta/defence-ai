"""ホスト専用のAPI間隔・Retry-After共有。GET/SSE/POSTの暗黙再送なし。"""
from datetime import datetime,timezone
from email.utils import parsedate_to_datetime
import fcntl
import json
import time
import urllib.error
import urllib.request
import sys
from common import HERE,ROOT,read,save,stamp
sys.path.insert(0,str(ROOT/'kaggle_nb'))
import fetch_kernel as upstream
API=upstream.API
token=upstream.token
INTERVAL=1.2


def delay_or_grant(now):
    with (HERE/'api_rate.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        p=HERE/'api_rate.json';state=read(p) if p.exists() else {}
        delay=max(state.get('not_before',0),state.get('next_request',0))-now
        if delay>0:return delay
        state.update(next_request=now+INTERVAL,admissions=state.get('admissions',0)+1,last_admission_utc=stamp())
        save(p,state);return 0


def gate():
    while True:
        delay=delay_or_grant(time.time())
        if delay<=0:return
        time.sleep(min(30,delay))


def retry_seconds(value,now):
    try:return max(1,float(value))
    except (ValueError,TypeError):
        try:return max(1,parsedate_to_datetime(value).timestamp()-now)
        except (ValueError,TypeError,OverflowError):return 60


def blocked(headers):
    now=time.time();seconds=retry_seconds(headers.get('Retry-After'),now)
    with (HERE/'api_rate.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        p=HERE/'api_rate.json';state=read(p) if p.exists() else {}
        until=max(state.get('not_before',0),now+seconds+1)
        state.update(not_before=until,retry_not_before_utc=datetime.fromtimestamp(until,timezone.utc).isoformat(),
            last_429_utc=stamp(),last_retry_after_seconds=seconds,http429_count=state.get('http429_count',0)+1)
        save(p,state)


def open_api(request,*,opener=None,timeout=45):
    gate()
    try:return (opener.open if opener else urllib.request.urlopen)(request,timeout=timeout)
    except urllib.error.HTTPError as exc:
        if exc.code==429:blocked(exc.headers)
        raise


def get(url,credential,binary=False):
    request=urllib.request.Request(url,headers={'Authorization':'Bearer '+credential})
    with open_api(request) as response:data=response.read()
    return data if binary else json.loads(data)


# fetch_kernel本体のページングも同じGETを利用。認証・署名URLの扱いは既存部品を維持。
upstream.get=get
fetch_files=upstream.fetch_files
