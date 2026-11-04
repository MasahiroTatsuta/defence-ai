"""各試行を独立に監視し、片方の通信障害で他の回収を妨げない。"""
TERMINAL={'complete','error','cancelAcknowledged'}
from error_site import error_site

def cycle(backend,now):
 attempts=list(backend.list_attempts());problems=[]
 if not attempts:return {'status':'no_attempt','notify':False}
 for a in attempts:
  if a.get('all_api_recovered'):continue
  try:
   state=backend.poll(a);status=state['remote_status']
   if status in TERMINAL:
    backend.recover_all(a,status);continue
   last=state.get('last_saved_progress_monotonic')
   if last is None:last=a['post_monotonic']
   # nowはpoll開始前に採った値。照会/SSE接続中の新着進捗はnowより後になる。
   # この場合は新しい応答が来ているので再POSTを要求しない。
   if now<last:continue
   if now-last<300 or a.get('retry_dispatched') or a.get('retry_blocked') or now<a.get('retry_not_before_monotonic',0):continue
   backend.preserve_snapshot_and_post_lock(a)
   try:backend.reserve_and_repost_same_conditions(a)
   except backend.BudgetOrSlotUnavailable as exc:
    backend.record_retry_blocked(a,str(exc));problems.append({'attempt':a['id'],'type':'BudgetOrSlotUnavailable'})
  except Exception as exc:
   # URL/tokenを含み得る例外メッセージは通知しない。
   problems.append({'attempt':a['id'],'type':type(exc).__name__,'site':error_site(exc)})
 refreshed=list(backend.list_attempts())
 if problems:return {'status':'attention_required','notify':True,'problems':problems}
 if refreshed and all(a.get('remote_status') in TERMINAL and a.get('all_api_recovered') for a in refreshed):
  return {'status':'all_terminal_and_recovered','notify':True}
 return {'status':'monitoring','notify':False}
