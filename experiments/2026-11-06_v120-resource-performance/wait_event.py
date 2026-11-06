"""新規エラーか全native回収完了だけモデルへ通知。"""
import json,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
while True:
 p=HERE/'supervisor_state.json'
 if p.exists():
  s=json.loads(p.read_bytes())
  if s['status'] in ('attention_required','all_recovered_verified'):
   print(json.dumps(dict(event=s['status'],state=s),ensure_ascii=False),flush=True);break
  found=False
  for f in HERE.glob('*_state.json'):
   if f==p:continue
   a=json.loads(f.read_bytes())
   if a.get('status')=='attention_required' and a.get('at','')>=s['started_utc']:
    print(json.dumps(dict(event='attention_required',job=f.stem,state=a)),flush=True);found=True;break
  if found:break
 time.sleep(30)
