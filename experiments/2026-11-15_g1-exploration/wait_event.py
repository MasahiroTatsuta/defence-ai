"""全完了・新規未解決error・controller消失だけを標準出力へ返して終了する。"""
import json,os,time
from common import HERE,read
if __name__=='__main__':
 while True:
  done=HERE/'all_cases_completion.json'
  if done.exists():print(json.dumps(dict(event='exploration_complete')),flush=True);break
  found=[str(p) for p in (HERE/'live'/n for n in ('error.json','post_error.json')) if p.exists()]
  if found:print(json.dumps(dict(event='unresolved_error',receipts=found)),flush=True);break
  s=HERE/'live/state.json'
  if s.exists():
   try:os.kill(read(s)['pid'],0)
   except ProcessLookupError:print(json.dumps(dict(event='controller_exited')),flush=True);break
   except Exception:pass
  time.sleep(20)
