"""モデルをタイマーで起こさず、新エラー/全完了だけ標準出力へ返す。"""
import json,os,sys,time
from common import HERE,read

if __name__=='__main__':
 while True:
  done=HERE/'all_cases_completion.json'
  if done.exists():print(json.dumps(dict(event='all_native_resource_complete',receipt=str(done))),flush=True);break
  errors=[HERE/'live'/name for name in ('error.json','gate_error.json','post_error.json')]
  found=[str(p) for p in errors if p.exists()]
  found += [str(p) for p in (HERE/'runs').glob('*/recovery_error.json') if not (p.parent/'recovery_done.json').exists()]
  if found:print(json.dumps(dict(event='new_unresolved_error',receipts=found)),flush=True);break
  state=HERE/'live/state.json'
  if state.exists():
   pid=read(state).get('pid')
   if pid:
    try:os.kill(pid,0)
    except ProcessLookupError:
     print(json.dumps(dict(event='controller_exited_without_completion',pid=pid)),flush=True);break
  time.sleep(15)
