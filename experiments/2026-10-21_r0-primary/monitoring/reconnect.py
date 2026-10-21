"""Retry-Afterを守って接続監視だけ再開。実験・POST条件には触れない。"""
import datetime
import json
import os
from pathlib import Path
import signal
import sys
import time
import urllib.error
import urllib.request
BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE))
import launch
from common import save,stamp,verified_tls
verified_tls()
p=BASE/'monitoring/rate_limit_incident.json'
s=json.loads(p.read_text());deadline=datetime.datetime.fromisoformat(s['retry_not_before'])
while True:
    while (delay:=(deadline-datetime.datetime.now(datetime.timezone.utc)).total_seconds())>0:time.sleep(min(30,delay))
    req=urllib.request.Request(launch.API+'/kernels/status?'+launch.query('defence-ai349'),headers={'Authorization':'Bearer '+launch.token()})
    try:
        with urllib.request.urlopen(req,timeout=20) as response:
            status=json.loads(response.read())
        s.update(reconnected_utc=stamp(),probe_status=status)
        save(p,s)
        break
    except urllib.error.HTTPError as exc:
        delay=max(60,int(exc.headers.get('Retry-After','60')))+10
        s.setdefault('cooldown_probes',[]).append(dict(at=stamp(),http_code=exc.code,retry_after_seconds=delay))
    except OSError as exc:
        delay=60
        s.setdefault('cooldown_probes',[]).append(dict(at=stamp(),reason=type(exc).__name__,retry_after_seconds=delay))
    deadline=datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(seconds=delay)
    s['retry_not_before']=deadline.isoformat();save(p,s)
    print(stamp(),'connection cooldown extended',delay,'seconds',flush=True)
for name in s['active_attempts']:
    watch=json.loads((BASE/name/'watch_state.json').read_text())
    for key in ('sse_pid','pid'):
        try:os.kill(watch[key],signal.SIGCONT)
        except ProcessLookupError:pass
    time.sleep(3)
try:os.kill(s['paused_pids'][0],signal.SIGCONT)
except ProcessLookupError:pass
s.update(local_workers_resumed_utc=stamp(),local_workers_paused=False);save(p,s)
f=BASE/'monitor_context.json';context=json.loads(f.read_text());context['connection_incident'].update(local_network_workers_paused=False,resumed_utc=stamp());save(f,context)
print(stamp(),'local monitoring resumed; native jobs were never stopped',flush=True)
