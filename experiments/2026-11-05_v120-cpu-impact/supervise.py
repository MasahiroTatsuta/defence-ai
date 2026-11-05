"""30秒の省エネ監視。初回全回収gate後に後続、300秒無進捗を予算内で再POST。"""
import fcntl,os,subprocess,sys,time
from datetime import datetime,timezone,timedelta
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp,OWNER
import launch

def monitor(job):
 lock=(HERE/(job['id']+'.lock')).open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 owned={};last={};accepted=None;retried=set()
 state=dict(status='watching',pid=os.getpid(),job=job['id'],started_utc=stamp());save(HERE/(job['id']+'_state.json'),state)
 try:
  attempts=sorted(p for p in (HERE/'runs').glob('*_'+job['id']) if (p/'job01/post_once.lock').exists()) if (HERE/'runs').exists() else []
  if not any(not (a/'failure.json').exists() for a in attempts):attempts.append(launch.post(dict(job,is_retry=True) if attempts else job))
  while True:
   active=[]
   for a in attempts:
    if (a/'failure.json').exists():continue
    if (a/'completion.json').exists():accepted=accepted or a;continue
    if a not in owned:
     live=a/'live';live.mkdir(exist_ok=True);save(a/'watch_state.json',dict(status='watching',remote_status='queued',started_utc=read(a/'job01/execution.json')['started_utc']))
     sse=subprocess.Popen([sys.executable,'-B',str(HERE/'follow.py'),'--kernel',OWNER+'/'+read(a/'job01/execution.json')['slug'],'--version','1','--out',str(live),'--terminal-state',str(a/'watch_state.json')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
     response=subprocess.Popen([sys.executable,'-B',str(ROOT/'kaggle_nb/response_watch.py'),'--experiment',str(a),'--watch'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);owned[a]=[sse,response]
    try:
     remote,result=launch.inspect(a)
     if last.get(a)!=remote:print(stamp(),a.name,remote,flush=True);last[a]=remote
     save(a/'watch_state.json',dict(status='complete' if result else 'watching',remote_status=remote,started_utc=read(a/'job01/execution.json')['started_utc']))
     if result:
      accepted=accepted or a
      for process in owned[a]:
       if process.poll() is None:process.terminate()
       process.wait(timeout=15)
     else:active.append(a)
    except (OSError,TimeoutError) as exc:
     active.append(a);state['last_connection_error_type']=type(exc).__name__
   if accepted and not active:
    result=read(accepted/'completion.json');save(HERE/(job['id']+'_completion.json'),result);state.update(status='complete',at=stamp());save(HERE/(job['id']+'_state.json'),state);return
   for a in active:
    if accepted or a in retried or not (a/'response_watch/retry_request.json').exists():continue
    retry=dict(job,is_retry=True)
    try:
     new=launch.post(retry);attempts.append(new);retried.add(a);save(a/'retry_action.json',dict(status='reposted_same_condition',new_attempt=str(new),at=stamp()))
    except BlockingIOError:pass
   save(HERE/(job['id']+'_state.json'),state);time.sleep(30)
 except BaseException as exc:
  state.update(status='attention_required',error_type=type(exc).__name__,at=stamp());save(HERE/(job['id']+'_state.json'),state);raise

def all_jobs():
 lock=(HERE/'all.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 awake=subprocess.Popen(['caffeinate','-dimsu','-w',str(os.getpid())]) if sys.platform=='darwin' else None
 state=dict(status='first',pid=os.getpid(),started_utc=stamp(),active_session=True);save(HERE/'supervisor_state.json',state)
 try:
  p=read(HERE/'plan.json');mib=1024**2
  first=dict(id='first',cards=[p['first']],session_seconds=5400,output_cap_bytes=60*mib,all_raw_cap_bytes=64*mib)
  rest=dict(id='rest',cards=p['rest'],session_seconds=14400,output_cap_bytes=90*mib,all_raw_cap_bytes=96*mib)
  if not (HERE/'first_completion.json').exists():monitor(first)
  state['status']='rest_and_impact';save(HERE/'supervisor_state.json',state)
  children={}
  while True:
   for name,job in [('rest',rest),('impact',read(HERE/'impact_job.json') if (HERE/'impact_job.json').exists() else None)]:
    if job is None or name in children or (HERE/(name+'_completion.json')).exists():continue
    prior=read(HERE/(name+'_state.json')) if (HERE/(name+'_state.json')).exists() else {}
    if prior.get('status')=='watching' and prior.get('pid'):
     command=subprocess.run(['ps','-o','args=','-p',str(prior['pid'])],capture_output=True,text=True).stdout
     if 'supervise.py '+name in command:children[name]=None;continue
    save(HERE/(name+'_job.json'),job)
    with (HERE/(name+'.process.log')).open('ab') as out:children[name]=subprocess.Popen([sys.executable,'-B','-u',str(HERE/'supervise.py'),name],stdout=out,stderr=subprocess.STDOUT,cwd=ROOT)
   if children and any(child is not None and child.poll() not in (None,0) for child in children.values()):raise RuntimeError('diagnostic child failed; other child monitors continue independently')
   for name,child in children.items():
    if child is None and not (HERE/(name+'_completion.json')).exists():
     prior=read(HERE/(name+'_state.json'));command=subprocess.run(['ps','-o','args=','-p',str(prior['pid'])],capture_output=True,text=True).stdout
     if 'supervise.py '+name not in command:raise RuntimeError('adopted diagnostic monitor stopped')
   if all((HERE/(name+'_completion.json')).exists() for name in ['rest','impact']):break
   if datetime.now(timezone.utc)>=datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc']):raise TimeoutError('fixed whole-study deadline')
   time.sleep(30)
  state.update(status='all_recovered_verified',active_session=False,at=stamp());save(HERE/'supervisor_state.json',state)
 except BaseException as exc:
  state.update(status='attention_required',error_type=type(exc).__name__,active_session=False,at=stamp());save(HERE/'supervisor_state.json',state);raise
 finally:
  if awake:awake.terminate();awake.wait(timeout=15)

if __name__=='__main__':
 if len(sys.argv)==1:all_jobs()
 else:monitor(read(HERE/(sys.argv[1]+'_job.json')))
