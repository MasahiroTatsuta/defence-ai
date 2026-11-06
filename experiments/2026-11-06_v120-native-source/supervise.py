"""30秒API/SSE監視。Source→先頭1対の全回収→残10。定期モデル起床なし。"""
import fcntl,os,subprocess,sys,time,urllib.error
from datetime import datetime,timezone
from common import HERE,ROOT,OWNER,read,save,sha,stamp
import launch

def monitor(job):
 lock=(HERE/(job['id']+'.lock')).open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 state=dict(status='watching',pid=os.getpid(),job=job['id'],started_utc=stamp());save(HERE/(job['id']+'_state.json'),state)
 owned={};retried=set();accepted=None
 def attempts():
  source=read(HERE/'source_manifest.json')['spec']['files_sha256']
  return sorted(p for p in (HERE/'runs').glob('*_'+job['id']) if (p/'job01/post_once.lock').exists() and read(p/'spec.json')['files_sha256']==source)
 def close_watch(a):
  for process in owned.get(a,[]):
   if process.poll() is None:process.terminate()
   process.wait(timeout=15)
 try:
  current=attempts()
  if not current:
   while True:
    try:
     earlier=any((p/'job01/post_once.lock').exists() for p in (HERE/'runs').glob('*_'+job['id']))
     current=[launch.post(dict(job,is_retry=True) if earlier else job)];break
    except BlockingIOError:time.sleep(30)
  if all((a/'failure.json').exists() for a in current):raise RuntimeError('all earlier attempts failed; preserve originals and repair before relaunch')
  while True:
   active=[]
   for a in current:
    if (a/'failure.json').exists():close_watch(a);continue
    if (a/'completion.json').exists():accepted=accepted or a;close_watch(a);continue
    if a not in owned:
     live=a/'live';live.mkdir(exist_ok=True);save(a/'watch_state.json',dict(status='watching',remote_status='queued',started_utc=read(a/'job01/execution.json')['started_utc']))
     sse=subprocess.Popen([sys.executable,'-B',str(HERE/'follow.py'),'--kernel',OWNER+'/'+read(a/'job01/execution.json')['slug'],'--version','1','--out',str(live),'--terminal-state',str(a/'watch_state.json')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
     response=subprocess.Popen([sys.executable,'-B',str(ROOT/'kaggle_nb/response_watch.py'),'--experiment',str(a),'--watch'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);owned[a]=[sse,response]
    try:
     remote,result=launch.inspect(a)
     save(a/'watch_state.json',dict(status='complete' if result else 'watching',remote_status=remote,started_utc=read(a/'job01/execution.json')['started_utc']))
     if result:accepted=accepted or a;close_watch(a)
     else:active.append(a)
    except (OSError,TimeoutError) as exc:
     if isinstance(exc,urllib.error.HTTPError) and exc.code not in (429,500,502,503,504):raise
     active.append(a);state['last_transient_error_type']=type(exc).__name__
   if accepted and not active:
    result=read(accepted/'completion.json');save(HERE/(job['id']+'_completion.json'),result)
    state.update(status='complete',at=stamp());save(HERE/(job['id']+'_state.json'),state);return result
   for a in active:
    if accepted or a in retried or not (a/'response_watch/retry_request.json').exists():continue
    if (a/'retry_action.json').exists():retried.add(a);continue
    try:
     new=launch.post(dict(job,is_retry=True));current.append(new);retried.add(a)
     save(a/'retry_action.json',dict(status='reposted_same_conditions',new_attempt=str(new),at=stamp()))
    except BlockingIOError:pass
   save(HERE/(job['id']+'_state.json'),state);time.sleep(30)
 except BaseException as exc:
  for a in owned:
   if (a/'failure.json').exists() or (a/'completion.json').exists():close_watch(a)
  state.update(status='attention_required',error_type=type(exc).__name__,at=stamp());save(HERE/(job['id']+'_state.json'),state);raise

def main():
 lock=(HERE/'all.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 awake=subprocess.Popen(['caffeinate','-dimsu','-w',str(os.getpid())]) if sys.platform=='darwin' else None
 state=dict(status='source',pid=os.getpid(),started_utc=stamp(),active_session=True);save(HERE/'supervisor_state.json',state)
 try:
  p=read(HERE/'plan.json')
  if not (HERE/'source_completion.json').exists():monitor(p['source_job'])
  state['status']='first_normal_measured_pair';save(HERE/'supervisor_state.json',state)
  if not (HERE/'neutrality_first_001_completion.json').exists():monitor(p['jobs'][0])
  state['status']='remaining_native10';save(HERE/'supervisor_state.json',state)
  children={}
  while True:
   for job in p['jobs'][1:]:
    name=job['id']
    if name in children or (HERE/(name+'_completion.json')).exists():continue
    prior=read(HERE/(name+'_state.json')) if (HERE/(name+'_state.json')).exists() else {}
    if prior.get('status')=='watching' and prior.get('pid'):
     command=subprocess.run(['ps','-o','args=','-p',str(prior['pid'])],capture_output=True,text=True).stdout
     if 'supervise.py '+name in command:children[name]=None;continue
    with (HERE/(name+'.process.log')).open('ab') as out:children[name]=subprocess.Popen([sys.executable,'-B','-u',str(HERE/'supervise.py'),name],stdout=out,stderr=subprocess.STDOUT,cwd=ROOT)
   for name,child in children.items():
    if child is not None and child.poll() not in (None,0):raise RuntimeError('native child needs repair; other already posted versions remain monitored')
    if child is None and not (HERE/(name+'_completion.json')).exists():
     prior=read(HERE/(name+'_state.json'));command=subprocess.run(['ps','-o','args=','-p',str(prior['pid'])],capture_output=True,text=True).stdout
     if 'supervise.py '+name not in command:raise RuntimeError('adopted child stopped')
   if all((HERE/(j['id']+'_completion.json')).exists() for j in p['jobs']):break
   if datetime.now(timezone.utc)>=datetime.fromisoformat(read(HERE/'native_clock.json')['deadline_utc']):raise TimeoutError('native12 hard12h deadline')
   time.sleep(30)
  from finalize import finalize
  final=finalize();state.update(status='all_recovered_verified',verified_matches=final['verified_matches'],at=stamp(),active_session=False);save(HERE/'supervisor_state.json',state)
 except BaseException as exc:
  state.update(status='attention_required',error_type=type(exc).__name__,at=stamp(),active_session=False);save(HERE/'supervisor_state.json',state);raise
 finally:
  if awake:awake.terminate();awake.wait(timeout=15)

if __name__=='__main__':
 if len(sys.argv)==1:main()
 else:monitor(next(j for j in read(HERE/'plan.json')['jobs'] if j['id']==sys.argv[1]))
