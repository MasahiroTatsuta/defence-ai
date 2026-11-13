"""30秒scriptで後続/無応答/全回収を処理。新規未解決errorと全完了だけ通知。"""
from datetime import datetime,timezone
import fcntl,os,subprocess,sys,time
from common import HERE,ROOT,OWNER,read,save,stamp,verified_tls
from transport import API,get,token
from platform_api import query
from bootstrap_control import TERMINAL,failure_details,wants_retry
from recover import fetch
from launch import post,RUNS
from verify import verify,after_accept,reservation_check
from watch_utils import follower,stop_follower


def main():
 assert not (HERE/'completion.json').exists() and not (HERE/'all_cases_completion.json').exists()
 verified_tls();jobs=read(HERE/'plan.json')['jobs'];attempts=sorted(p for p in RUNS.glob('*') if (p/'job01/post_once.lock').exists());watch={}
 accepted={p.stem:read(p) for p in (HERE/'accepted').glob('*.json')};gate_error=False;awake=subprocess.Popen(['caffeinate','-i','-w',str(os.getpid())]) if sys.platform=='darwin' else None
 try:
  while True:
   pending=[];retry=[];unresolved=[]
   for a in attempts:
    if not (a/'recovery_done.json').exists():
     if a not in watch:watch[a]=follower(a)
     slug=read(a/'job01/execution.json')['slug']
     try:r=get(API+'/kernels/status?'+query(slug),token());save(a/'status.json',r)
     except OSError:r=dict(status='unknown')
     if r['status'] in TERMINAL:
      try:fetch(slug,a/'job01/recovered')
      except Exception as exc:save(a/'recovery_error.json',failure_details(exc));pending.append(a);continue
      try:report=verify(a)
      except Exception as exc:report=dict(status='failed_all_raw_recovered',**failure_details(exc))
      save(a/'recovery_done.json',report);stop_follower(watch[a])
     else:
      pending.append(a)
      if wants_retry(a,r) and not (a/'retry_action.json').exists():retry.append(a)
   # Select earliest POST whose full recovery passed; do not pick a higher score or first finisher.
   for job in jobs:
    same=sorted([a for a in attempts if read(a/'job.json')['id']==job['id']],key=lambda a:read(a/'job.json')['serial'])
    selected=None
    for a in same:
     done=a/'recovery_done.json'
     if not done.exists():break
     report=read(done)
     if report['status']=='all_raw_independently_verified':selected=(a,report);break
     resolved=a/'resolution.json'
     if not resolved.exists():unresolved.append(a)
    if selected and job['id'] not in accepted:
     a,report=selected;accepted[job['id']]=report;save(HERE/'accepted'/(job['id']+'.json'),report)
     try:after_accept(report)
     except Exception as exc:
      save(HERE/'live/gate_error.json',failure_details(exc));gate_error=True
      print('OUT ERROR gate requires correction; started jobs continue to full recovery',flush=True)
   deadline=datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc']);expired=datetime.now(timezone.utc)>=deadline
   if expired and len(accepted)<len(jobs):gate_error=True
   if not unresolved and not gate_error and len(pending)<3:
    target=None
    for old in retry:
     j=read(old/'job.json')
     if j['id'] not in accepted:target=(next(x for x in jobs if x['id']==j['id']),j['serial']+1,old);break
    if target is None:
     launched={read(a/'job.json')['id'] for a in attempts}
     ready=[j for j in jobs if j['id'] not in launched and j['id'] not in accepted and not j.get('already_complete',False) and all(n in accepted for n in j['requires'])]
     if ready:target=(ready[0],ready[0].get('planned_serial',1),None)
    if target:
     j,serial,old=target
     try:
      reservation_check();a=post(j,serial);attempts.append(a);pending.append(a);watch[a]=follower(a)
      if old:save(old/'retry_action.json',dict(status='same_Source_seed_conditions_reposted',new_attempt=str(a),at=stamp()))
     except BlockingIOError:pass
     except Exception as exc:
      save(HERE/'live/post_error.json',failure_details(exc));gate_error=True
      print('OUT ERROR post requires correction; started jobs continue to full recovery',flush=True)
   save(HERE/'live/state.json',dict(status='review_required_draining' if unresolved or gate_error else 'monitoring',pid=os.getpid(),at=stamp(),accepted=sorted(accepted),pending=[str(a) for a in pending],attempts=len(attempts),unresolved=[str(a) for a in unresolved]))
   if not pending:
    if unresolved or gate_error:raise RuntimeError('new unresolved error; every started attempt fully recovered and preserved')
    if len(accepted)==len(jobs):
     save(HERE/'all_cases_completion.json',dict(status='native12_resource20_all_recovered_independently_verified',at=stamp(),matches=32,reports=accepted,new_GPU=0,performance_samples_added=0))
     print('OUT G1 all native12/resource20 recovered and independently verified',flush=True);return
   time.sleep(30)
 finally:
  if awake:awake.terminate()

if __name__=='__main__':
 with (HERE/'controller.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  try:main()
  except BaseException as exc:save(HERE/'live/error.json',failure_details(exc));raise
