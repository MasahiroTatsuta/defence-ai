"""通常の段階完了ではモデルを起こさず、要対応または全完了だけ通知。"""
import json,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
while True:
 p=HERE/'supervisor_state.json'
 if p.exists():
  root=json.loads(p.read_bytes())
  if root['status'] in ('attention_required','all_recovered_verified'):
   print(json.dumps(dict(event=root['status'],state=root),ensure_ascii=False),flush=True);break
  found=False
  for name in ('first','rest','impact'):
   f=HERE/(name+'_state.json')
   if f.exists():
    state=json.loads(f.read_bytes())
    if state['status']=='attention_required' and state.get('at','')>=root['started_utc']:
     print(json.dumps(dict(event='attention_required',job=name,state=state)),flush=True);found=True;break
  if found:break
 time.sleep(30)
