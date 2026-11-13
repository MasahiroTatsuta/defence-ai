"""30秒script監視。正常な工程完了は内部処理、全完了/未解決errorだけ通知。"""
from datetime import datetime,timezone
import fcntl,os,subprocess,sys,time
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from transport import API,get,token
from platform_api import query
from bootstrap_control import TERMINAL,failure_details,wants_retry,total
from recover import fetch
from launch import post,RUNS
from verify import verify
from watch_utils import follower,stop_follower


def main():
    assert not (HERE/'completion.json').exists()
    verified_tls();jobs=read(HERE/'plan.json')['jobs'];attempts=sorted(p for p in RUNS.glob('*') if (p/'job01/post_once.lock').exists())
    accepted={p.stem:read(p) for p in (HERE/'accepted').glob('*.json')};watch={};failed=False
    awake=subprocess.Popen(['caffeinate','-i','-w',str(os.getpid())]) if sys.platform=='darwin' else None
    try:
        while True:
            pending=[];retry=[]
            for a in attempts:
                done=a/'recovery_done.json'
                if not done.exists():
                    if a not in watch:watch[a]=follower(a)
                    slug=read(a/'job01/execution.json')['slug']
                    try:r=get(API+'/kernels/status?'+query(slug),token());save(a/'status.json',r)
                    except OSError:r=dict(status='unknown')
                    if r['status'] in TERMINAL:
                        try:fetch(slug,a/'job01/recovered')
                        except Exception as exc:save(a/'recovery_error.json',failure_details(exc));pending.append(a);continue
                        try:report=verify(a)
                        except Exception as exc:report=dict(status='failed_all_raw_recovered',**failure_details(exc));failed=True
                        save(done,report);stop_follower(watch[a])
                    else:
                        pending.append(a)
                        if wants_retry(a,r) and not (a/'retry_action.json').exists():retry.append(a)
                        continue
                report=read(done)
                if report['status']!='all_raw_independently_verified':
                    resolved=a/'resolution.json'
                    if resolved.exists() and read(resolved)['status']=='fixed_source_retry_started':continue
                    failed=True;continue
                jobid=report['job_id']
                if jobid not in accepted:
                    accepted[jobid]=report;save(HERE/'accepted'/(jobid+'.json'),report)
                    if jobid=='source':save(HERE/'source_completion.json',report)
            now=datetime.now(timezone.utc);deadline=datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])
            if now>=deadline and len(accepted)<len(jobs):failed=True
            if not failed and len(pending)<3:
                target=None
                for old in retry:
                    j=read(old/'job.json')
                    if j['id'] not in accepted:target=(next(x for x in jobs if x['id']==j['id']),j['serial']+1,old);break
                if target is None:
                    launched={read(a/'job.json')['id'] for a in attempts}
                    ready=[j for j in jobs if j['id'] not in launched and all(x in accepted for x in j['requires'])]
                    if ready:target=(ready[0],1,None)
                if target:
                    j,serial,old=target
                    try:
                        assert total(HERE)+j['all_raw_cap_bytes']<read(HERE/'budget.json')['new_reserved_bytes']
                        a=post(j,serial);attempts.append(a);pending.append(a);watch[a]=follower(a)
                        if old:save(old/'retry_action.json',dict(status='same_source_seed_conditions_reposted',new_attempt=str(a),at=stamp()))
                    except BlockingIOError:pass
                    except Exception as exc:save(HERE/'live/post_error.json',failure_details(exc));failed=True
            save(HERE/'live/state.json',dict(status='review_required' if failed else 'monitoring',pid=os.getpid(),at=stamp(),accepted=sorted(accepted),pending=[str(a) for a in pending],attempts=len(attempts)))
            if not pending:
                if failed:raise RuntimeError('new unresolved error; all started attempts fully recovered; originals retained')
                if len(accepted)==len(jobs):
                    save(HERE/'source_all_completion.json',dict(status='G1_Source_CPU_contract_all_recovered_independently_verified',at=stamp(),matches=0,reports=accepted,new_GPU=0,performance_samples_added=0))
                    print('OUT G1 Source CPU contract all outputs recovered and independently verified',flush=True);return
            time.sleep(30)
    finally:
        if awake:awake.terminate()


if __name__=='__main__':
    with (HERE/'controller.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:main()
        except BaseException as exc:save(HERE/'live/error.json',failure_details(exc));raise
