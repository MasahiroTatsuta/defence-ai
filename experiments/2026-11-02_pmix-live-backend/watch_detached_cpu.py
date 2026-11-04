"""新GPU工程と独立して、旧CPU2件を終端・全回収まで監視する。"""
import time
from urllib.error import HTTPError,URLError
from common import HERE,save,stamp
from backend import Backend
from monitor import cycle
from restart_policy import NAMES,require_watcher,policy
class Detached(Backend):
 def __init__(self):super().__init__(include_detached=True)
 def list_attempts(self):
  from pathlib import Path
  return [a for a in super().list_attempts() if Path(a['id']).name in NAMES]
def main():
 policy();b=Detached()
 state={'status':'watching','started_utc':stamp(),'scope':'legacy_cpu_494_495_only'}
 save(HERE/'detached_monitor_state.json',state)
 try:
  while True:
   try:result=cycle(b,time.monotonic())
   except (HTTPError,URLError,TimeoutError,OSError) as exc:
    if isinstance(exc,HTTPError) and exc.code!=429 and not 500<=exc.code<=599:raise
    state.update(status='reconnecting',last_connection_error_type=type(exc).__name__,last_connection_error_code=exc.code if isinstance(exc,HTTPError) else None,last_connection_error_utc=stamp())
    save(HERE/'detached_monitor_state.json',state)
    time.sleep(30);continue
   state.update(status=result['status'],last_poll_utc=stamp())
   save(HERE/'detached_monitor_state.json',state)
   if result['notify']:b.notify_once(result)
   if result['status']=='all_terminal_and_recovered':return
   time.sleep(30)
 except Exception as exc:
  state.update(status='attention_required',error_type=type(exc).__name__,at=stamp())
  save(HERE/'detached_monitor_state.json',state);raise
 finally:b.close()
if __name__=='__main__':main()
