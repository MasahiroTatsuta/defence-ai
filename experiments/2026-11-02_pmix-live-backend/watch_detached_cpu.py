"""新GPU工程と独立して、旧CPU2件を終端・全回収まで監視する。"""
import time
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
 try:
  while True:
   result=cycle(b,time.monotonic())
   if result['notify']:b.notify_once(result)
   if result['status']=='all_terminal_and_recovered':return
   time.sleep(30)
 finally:b.close()
if __name__=='__main__':main()
