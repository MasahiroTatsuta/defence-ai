"""ローカル接続障害時の直列回収。native・POST・統計条件は変更しない。"""
import json,os,signal,time
from pathlib import Path
from datetime import datetime,timezone
BASE=Path(__file__).resolve().parent.parent
p=BASE/'monitoring/serial_recovery.json';state=json.loads(p.read_text())
def save():
 q=p.with_suffix('.saving');q.write_text(json.dumps(state,indent=2)+'\n');q.replace(p)
def resume(pid):
 try:os.kill(pid,signal.SIGCONT)
 except ProcessLookupError:pass
started=datetime.fromisoformat(state['at'])
while (delay:=60-(datetime.now(timezone.utc)-started).total_seconds())>0:time.sleep(min(30,delay))
for name in state['active_attempts']:
 w=json.loads((BASE/name/'watch_state.json').read_text());resume(w['pid']);resume(w['sse_pid'])
 state['currently_resumed']=name;save();print('serial monitor resumed',name,flush=True)
 while True:
  w=json.loads((BASE/name/'watch_state.json').read_text())
  if w['status'] in ('complete','failed'):break
  time.sleep(30)
 state.setdefault('terminal',[]).append(dict(attempt=name,status=w['status']));save()
 if w['status']=='failed':break
for pid in state['paused_pids']:resume(pid)
state.update(finished_utc=datetime.now(timezone.utc).isoformat(),all_local_workers_resumed=True);save()
print('serial recovery finished; controller resumed',flush=True)
