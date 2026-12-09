"""30秒scriptで起動/無応答再POST/全回収/検査を処理。全完了と未解決errorだけを通知する。"""
from datetime import datetime,timezone
import fcntl,os,subprocess,sys,time
from common import HERE,read,save,stamp,verified_tls
from transport import API,get,token
from platform_api import query
from bootstrap_control import TERMINAL,failure_details,wants_retry
from recover import fetch
from launch import post,RUNS
from verify import verify
from watch_utils import follower,stop_follower


def main():
 assert not (HERE/'all_cases_completion.json').exists()
 verified_tls();plan=read(HERE/'plan.json');jobs=plan['jobs']
 attempts=sorted(p for p in RUNS.glob('*') if (p/'job01/post_once.lock').exists());watch={}
 accepted={p.stem:read(p) for p in (HERE/'accepted').glob('*.json')};halt=False
 awake=subprocess.Popen(['caffeinate','-i','-w',str(os.getpid())]) if sys.platform=='darwin' else None
 try:
  while True:
   pending=[];retry=[];failed=[]
   for a in attempts:
    if (a/'recovery_done.json').exists():continue
    if a not in watch:watch[a]=follower(a)
    slug=read(a/'job01/execution.json')['slug']
    try:r=get(API+'/kernels/status?'+query(slug),token());save(a/'status.json',r)
    except OSError:r=dict(status='unknown')
    if r['status'] in TERMINAL:
     try:fetch(slug,a/'job01/recovered')
     except Exception as exc:save(a/'recovery_error.json',failure_details(exc));pending.append(a);continue
     try:report=verify(a)
     except Exception as exc:report=dict(status='failed_all_raw_recovered',remote_status=r['status'],**failure_details(exc))
     save(a/'recovery_done.json',report);stop_follower(watch[a])
    else:
     pending.append(a)
     if wants_retry(a,r) and not (a/'retry_action.json').exists():retry.append(a)
   for job in jobs:
    if job['id'] in accepted:continue
    same=sorted([a for a in attempts if read(a/'job.json')['id']==job['id']],key=lambda a:read(a/'job.json')['serial'])
    for a in same:  # earliest POST whose full recovery passed; never chosen by score
     done=a/'recovery_done.json'
     if not done.exists():break
     report=read(done)
     if report['status']=='all_raw_independently_verified':
      accepted[job['id']]=report;save(HERE/'accepted'/(job['id']+'.json'),report);break
    else:
     if same and all((a/'recovery_done.json').exists() for a in same):failed.append(job['id'])
   if failed:halt=True  # a job whose every attempt failed needs review; no silent reruns
   expired=datetime.now(timezone.utc)>=datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])
   retries_used=sum(read(a/'job.json')['serial']>1 for a in attempts)
   if not halt and not expired and len(pending)<plan['max_parallel']:
    target=None
    for old in retry:
     j=read(old/'job.json')
     if j['id'] not in accepted and retries_used<plan['max_retries']:target=(next(x for x in jobs if x['id']==j['id']),j['serial']+1,old);break
    if target is None:
     launched={read(a/'job.json')['id'] for a in attempts}
     ready=[j for j in jobs if j['id'] not in launched and all(n in accepted for n in j['requires'])]
     if ready:target=(ready[0],1,None)
    if target:
     j,serial,old=target
     try:
      a=post(j,serial);attempts.append(a);pending.append(a);watch[a]=follower(a)
      if old:save(old/'retry_action.json',dict(status='same_conditions_reposted_after_300s_silence',new_attempt=str(a),at=stamp()))
     except BlockingIOError:pass
     except Exception as exc:
      save(HERE/'live/post_error.json',failure_details(exc));halt=True
      print('OUT ERROR post requires correction; started jobs continue to full recovery',flush=True)
   save(HERE/'live/state.json',dict(status='draining_review_required' if halt else 'monitoring',pid=os.getpid(),at=stamp(),accepted=sorted(accepted),pending=[str(a) for a in pending],attempts=len(attempts),failed_jobs=failed,retries_used=retries_used))
   if not pending:
    if halt or expired:raise RuntimeError('unresolved error or deadline; every started attempt recovered and preserved')
    if len(accepted)==len(jobs):
     save(HERE/'all_cases_completion.json',dict(status=plan['completion_status'],at=stamp(),matches=sum(len(j['cards']) for j in jobs),jobs=sorted(accepted),new_GPU=0))
     print('OUT HG '+plan['completion_status'],flush=True);return
   time.sleep(30)
 finally:
  if awake:awake.terminate()

if __name__=='__main__':
 (HERE/'live').mkdir(exist_ok=True)
 with (HERE/'controller.lock').open('a') as lock:   # HG は controller.lock：凍結済みの追試4本（E2C・EVFC・PD2C・RCC）の LOCK_NAMES に入っているので、それらが HG へ枠を譲る（launch.py）
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  try:main()
  except BaseException as exc:save(HERE/'live/error.json',failure_details(exc));raise
