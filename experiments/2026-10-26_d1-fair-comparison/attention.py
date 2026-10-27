import json,time,os,subprocess
from pathlib import Path
p=Path(__file__).resolve().parent
last=None
while True:
 try:
  s=json.loads((p/'state.json').read_text()); active=[]
  for name in s.get('active_attempts',[]):
   try:
    w=json.loads((p/name/'watch_state.json').read_text());live=json.loads((p/name/'live/state.json').read_text()) if (p/name/'live/state.json').exists() else {};active.append((name,w.get('status'),w.get('remote_status'),w.get('retry_required',False),dict(saved_response_received=live.get('event_count',0)>0,new_errors=live.get('errors',[]))))
   except FileNotFoundError:active.append((name,'starting',None,False))
  value={'status':s['status'],'verified_matches':s['verified_matches'],'active':active,'errors':s.get('errors'),'stop_reason':s.get('stop_reason')}
  if value!=last:print(json.dumps(value,ensure_ascii=False),flush=True);last=value
  if s['status'] in ('stopped_at_gate','exploration_passed','confirmation_passed'):break
  z=subprocess.run(['ps','-p',str(s['pid']),'-o','stat='],capture_output=True,text=True).stdout.strip()
  if not z or z.startswith('Z'):print('controller_exited',s['pid'],flush=True);break
 except (FileNotFoundError,json.JSONDecodeError):pass
 time.sleep(30)
