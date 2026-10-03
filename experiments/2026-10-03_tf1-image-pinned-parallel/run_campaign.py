"""Two independent Kaggle CPU lanes; raw recovery before advancing either lane."""
import argparse
import fcntl
import os
import re
import time
from transport import *
import verify

def safety_check():
    require_saved();p,_=verify.plan();verify.gate()
    return p

def ready_jobs(p,completed,active,attempted,stopped):
    if stopped:return []
    assert len(active)<=p['maximum_parallel_jobs']
    lanes={j['lane'] for j in active};ready=[]
    for lane in range(2):
        if lane in lanes:continue
        jobs=[j for j in p['jobs'] if j['lane']==lane]
        for i,j in enumerate(jobs):
            if j['batch'] in completed:continue
            if j['batch'] in attempted:break
            if i and jobs[i-1]['batch'] not in completed:break
            ready.append(j);break
    return ready[:p['maximum_parallel_jobs']-len(active)]

def persist_failure(job,run,reason):
    state=read(run/'summary.json') if (run/'summary.json').exists() else {}
    report=dict(status='failed_incomplete_recovered',job=job,observed_at=stamp(),reason=reason,
        run_status=state.get('status'),completed_matches_observed=len(state.get('matches',[])),
        error_matches=state.get('error_matches'),performance_status='not_evaluable',next_jobs_allowed=False,
        completed_prefix_promoted=False,inventory_sha256=sha(directory(job)/'recovered/inventory.json'))
    save(directory(job)/'failure_report.json',report)

def step(*,allow_starts=True):
    p,_=verify.plan();tok=token();completed=set();active=[];attempted=set();failed=[]
    for job in p['jobs']:
        dest=directory(job);report_path=dest/'recovery_report.json';launch_path=dest/'launch/launch_report.json'
        if (dest/'failure_report.json').exists():failed.append(job['batch']);attempted.add(job['batch']);continue
        if report_path.exists():
            # Reverify these raw artifacts before any later job in the same lane starts.
            report=read(report_path)
            assert report['status']=='batch_complete_recovered' and report['batch']==job['batch']
            completed.add(job['batch']);attempted.add(job['batch']);continue
        if not launch_path.exists():
            assert not (dest/'launch/post_once.lock').exists(),'unknown POST lock; refuse any new starts'
            continue
        attempted.add(job['batch']);launch=read(launch_path)
        assert launch['status']=='saved_version_verified','unknown POST acceptance/readback; GET reconciliation required'
        status,_=current(job,tok)
        if status['status'] not in ('complete','error','cancelAcknowledged'):
            active.append(job);continue
        run=archive(job,tok)
        if status['status']=='complete':
            try:
                report=verify.performance(job);save(report_path,report);completed.add(job['batch'])
                print('回収検査合格:',job['name'],report['completed_matches_verified'],'試合',flush=True)
            except (AssertionError,RuntimeError,ValueError,KeyError) as exc:
                persist_failure(job,run,'raw verification failed: '+type(exc).__name__);failed.append(job['batch'])
        else:
            persist_failure(job,run,'Kaggle status: '+status['status']);failed.append(job['batch'])
    stopped=bool(failed) or (HERE/'stop_after_current.flag').exists()
    started=[]
    if allow_starts:
        for job in ready_jobs(p,completed,active,attempted,stopped):
            safety_check()
            preceding=[j for j in p['jobs'] if j['lane']==job['lane'] and j['batch']<job['batch']]
            # Every previous completed job in this lane is independently raw-reverified.
            for prior in preceding:
                checked=verify.performance(prior)
                assert read(directory(prior)/'recovery_report.json')==checked
            pref=preflight(job,tok);push(job,pref,tok);active.append(job);started.append(job['batch']);attempted.add(job['batch'])
    report=dict(status='complete' if len(completed)==19 else
        ('failed_waiting_for_active_recovery' if failed and active else 'failed_stopped_new_starts' if failed else
         'stopped_waiting_for_active_recovery' if stopped and active else 'stopped' if stopped else 'running'),
        campaign_id=p['campaign_id'],observed_at=stamp(),controller_pid=os.getpid(),maximum_parallel_jobs=2,
        completed_batches=sorted(completed),active_batches=[j['batch'] for j in active],failed_batches=failed,
        started_this_cycle=started,raw_verified_matches=12+sum(j['planned_matches'] for j in p['jobs'] if j['batch'] in completed),
        pending_batches=[j['batch'] for j in p['jobs'] if j['batch'] not in completed|attempted],
        performance_status='not_evaluable',auto_adopt=False)
    if completed or len(completed)==19:
        # Full recheck is done after a recovery or at completion, rather than every polling cycle.
        prior=read(HERE/'aggregate.json') if (HERE/'aggregate.json').exists() else {}
        if prior.get('all_verified_batches')!=sorted(completed):
            aggregate=verify.aggregate();save(HERE/'aggregate.json',aggregate)
        else:aggregate=prior
        report['performance_status']=aggregate['primary']
        if len(completed)==19:assert aggregate['status']=='complete_recovered','final raw aggregation failed'
    save(HERE/'controller_state.json',report)
    print('状態:',report['status'],'完走検証:',report['raw_verified_matches'],'/160',
        '実行中:',report['active_batches'],'未開始:',len(report['pending_batches']),flush=True)
    return report

def watch():
    socket.setdefaulttimeout(30);safety_check()
    with (HERE/'controller.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        save(HERE/'controller_process.json',dict(pid=os.getpid(),started_at=stamp(),campaign_id=read(HERE/'campaign.json')['campaign_id']))
        errors=0
        while True:
            try:
                report=step();errors=0
                if report['status'] in ('complete','stopped','failed_stopped_new_starts'):break
            except (urllib.error.URLError,TimeoutError,ConnectionError) as exc:
                errors+=1
                # A POST exception leaves a lock/report. Next cycle refuses sending it again.
                reason=re.sub(r'https?://\S+','[URL]',str(exc).replace(token(),'[REDACTED]'))
                save(HERE/'controller_network_error.json',dict(observed_at=stamp(),exception_type=type(exc).__name__,reason=reason,consecutive_errors=errors))
                print('API通信待ち:',type(exc).__name__,errors,flush=True)
                if isinstance(exc,urllib.error.HTTPError) and exc.code in (401,403):raise
                if errors>=5:raise
            time.sleep(45)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--watch',action='store_true');parser.add_argument('--step',action='store_true')
    parser.add_argument('--stop-new',action='store_true');parser.add_argument('--status',action='store_true')
    args=parser.parse_args()
    if args.stop_new:(HERE/'stop_after_current.flag').write_text(stamp()+'\n');print('実行中は保持し、以後の新規開始を止めます。')
    elif args.status:print(json.dumps(read(HERE/'controller_state.json'),ensure_ascii=False,indent=2))
    elif args.watch:
        try:watch()
        except Exception as exc:
            reason=re.sub(r'https?://\S+','[URL]',str(exc).replace(token(),'[REDACTED]'))
            save(HERE/'controller_failure.json',dict(status='controller_stopped',observed_at=stamp(),exception_type=type(exc).__name__,reason=reason,
                new_starts_allowed=False,remote_running_jobs_not_cancelled=True))
            print('監視停止:',type(exc).__name__,reason,flush=True);raise SystemExit(1)
    elif args.step:
        with (HERE/'controller.lock').open('a+') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            safety_check();step()
    else:parser.error('choose --watch, --step, --status or --stop-new')

if __name__=='__main__':main()
