"""Unattended gated diagnostic -> TF2 diagnostic -> 2-lane 160-game evaluation."""
import argparse
import fcntl
import os
import re
import time
import urllib.error
from campaign_common import *
from remote import require_saved,preflight,push,current,archive,directory,token,stamp
from verify_campaign import verify_job,aggregate


def ready_jobs(p,completed,active,attempted,stopped):
    if stopped:return []
    assert len(active)<=2
    busy={j['lane'] for j in active};ready=[]
    for job in p['jobs']:
        if job.get('reuse_completed_diagnostics') or job['job'] in completed or job['job'] in attempted or job['lane'] in busy:continue
        if not set(job['requires'])<=completed:continue
        previous=[j for j in p['jobs'] if j['phase']==job['phase'] and j['lane']==job['lane'] and j['job']<job['job']]
        if not all(j['job'] in completed for j in previous):continue
        ready.append(job);busy.add(job['lane'])
        if len(ready)==2-len(active):break
    return ready


def phase_gate(p,completed,reports,phase):
    required=[j for j in p['jobs'] if j['phase']<phase]
    assert all(j['job'] in completed for j in required),'phase prerequisite incomplete'
    for job in required:
        report=verify_job(job);assert report==reports[job['job']]
    if phase>=2:
        records=[r for j in p['jobs'] if j['phase']==1 for r in reports[j['job']]['matches'] if r['variant']=='TF1S']
        assert len(records)==6 and all(r['shared']['received_uuid_valid'] for r in records)
        # Explicitly require observation of surviving missiles from a dead shooter.
        assert sum(r['shared']['dead_source_live_missiles'] for r in records)>0,'dead-shooter live-missile case not observed'


def step(allow_starts=True):
    p=plan();tok=token();completed=set();attempted=set();active=[];failed=[];reports={};recovered_now=[]
    for job in p['jobs']:
        dest=directory(job);proof=dest/'recovery_report.json';launch_path=dest/'launch/launch_report.json'
        if job.get('reuse_completed_diagnostics'):
            if proof.exists():
                report=read(proof)
                assert report['status']=='job_complete_raw_verified' and report['campaign_id']==p['campaign_id']
                assert report['source_kind']=='reused_completed_diagnostics' and report['historical_notebook_status']=='error'
            else:
                report=verify_job(job);save(proof,report);recovered_now.append(job['job'])
            completed.add(job['job']);attempted.add(job['job']);reports[job['job']]=report;continue
        if (dest/'failure_report.json').exists():failed.append(job['job']);attempted.add(job['job']);continue
        if proof.exists():
            report=read(proof);assert report['status']=='job_complete_raw_verified' and report['campaign_id']==p['campaign_id']
            completed.add(job['job']);attempted.add(job['job']);reports[job['job']]=report;continue
        if not launch_path.exists():
            assert not (dest/'launch/post_once.lock').exists(),'unknown POST lock; refuse starts'
            continue
        attempted.add(job['job']);launch=read(launch_path)
        assert launch['status']=='saved_version_verified','unknown POST acceptance: GET reconciliation needed; never retransmit'
        status,_=current(job,tok)
        if status['status'] not in ('complete','error','cancelAcknowledged'):
            active.append(job);continue
        run=archive(job,tok)
        try:
            assert status['status']=='complete','Kaggle '+status['status']
            report=verify_job(job);save(proof,report);reports[job['job']]=report
            completed.add(job['job']);recovered_now.append(job['job'])
            print('回収・原票検査合格:',job['name'],report['completed_matches_verified'],'試合',flush=True)
        except (AssertionError,RuntimeError,ValueError,KeyError) as exc:
            state=read(run/'summary.json') if (run/'summary.json').exists() else {}
            reason=re.sub(r'https?://\S+','[URL]',str(exc).replace(tok,'[REDACTED]'))
            save(dest/'failure_report.json',dict(status='failed_recovered',job=job,reason=reason,
                exception_type=type(exc).__name__,observed_at=stamp(),run_status=state.get('status'),
                completed_prefix_observed=len(state.get('matches',[])),error_matches=state.get('error_matches'),
                completed_prefix_promoted=False,next_jobs_allowed=False,performance_status='not_evaluable',
                inventory_sha256=sha(dest/'recovered/inventory.json')))
            failed.append(job['job'])
    stopped=bool(failed) or (HERE/'stop_after_current.flag').exists()
    started=[]
    if allow_starts:
        for job in ready_jobs(p,completed,active,attempted,stopped):
            require_saved();phase_gate(p,completed,reports,job['phase'])
            for prerequisite in job['requires']:
                prior=p['jobs'][prerequisite-1]
                assert verify_job(prior)==reports[prerequisite]
            for prior in p['jobs']:
                if prior['job']<job['job'] and prior['lane']==job['lane'] and prior['job'] in completed:
                    assert verify_job(prior)==reports[prior['job']]
            pref=preflight(job,tok);push(job,pref,tok)
            active.append(job);started.append(job['job']);attempted.add(job['job'])
    aggregate_path=HERE/'aggregate.json'
    if recovered_now or not aggregate_path.exists() or len(completed)==26:
        # Recheck all bytes/traces for any interim/final aggregate.
        checked=[verify_job(j) for j in p['jobs'] if j['job'] in completed]
        assert all(r==reports[r['job']] for r in checked)
        summary=aggregate(checked,p);save(aggregate_path,summary)
    else:summary=read(aggregate_path)
    status=('complete' if len(completed)==26 else 'failed_waiting_for_active_recovery' if failed and active
        else 'failed_stopped_new_starts' if failed else 'stopped_waiting_for_active_recovery' if stopped and active
        else 'stopped' if stopped else 'running')
    report=dict(status=status,campaign_id=p['campaign_id'],observed_at=stamp(),controller_pid=os.getpid(),
        completed_jobs=sorted(completed),active_jobs=[j['job'] for j in active],failed_jobs=failed,
        started_this_cycle=started,pending_jobs=[j['job'] for j in p['jobs'] if j['job'] not in completed|attempted],
        raw_verified_matches=sum(reports[i]['completed_matches_verified'] for i in completed),
        performance_matches_verified=summary['performance_matches_verified'],diagnostic_matches_verified=summary['diagnostic_matches_verified'],
        maximum_parallel_jobs=2,performance_status=summary['primary'],auto_adopt=False)
    if status=='complete':assert summary['status']=='complete_raw_verified'
    save(HERE/'controller_state.json',report)
    print('状態:',status,'検証完走:',report['raw_verified_matches'],'/184','実行中:',report['active_jobs'],
        '性能検証:',report['performance_matches_verified'],'/160',flush=True)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--watch',action='store_true');parser.add_argument('--step',action='store_true')
    parser.add_argument('--status',action='store_true');parser.add_argument('--stop-new',action='store_true')
    args=parser.parse_args()
    if args.status:print(json.dumps(read(HERE/'controller_state.json'),ensure_ascii=False,indent=2));return
    if args.stop_new:save(HERE/'stop_after_current.flag',dict(requested_at=stamp()));return
    assert args.watch or args.step
    with (HERE/'controller.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require_saved()
        save(HERE/'controller_process.json',dict(pid=os.getpid(),started_at=stamp(),campaign_id=plan()['campaign_id']))
        while True:
            try:
                report=step()
                if not args.watch or report['status'] in ('complete','stopped','failed_stopped_new_starts'):break
            except (urllib.error.URLError,TimeoutError,ConnectionError) as exc:
                # GET/download retries are safe. POST-once locks prohibit resends.
                reason=re.sub(r'https?://\S+','[URL]',str(exc).replace(token(),'[REDACTED]'))
                save(HERE/'controller_network_error.json',dict(observed_at=stamp(),type=type(exc).__name__,reason=reason))
                print('通信待ち:',type(exc).__name__,flush=True)
                if not args.watch or isinstance(exc,urllib.error.HTTPError) and exc.code in (401,403):raise
            time.sleep(45)


if __name__=='__main__':
    try:main()
    except Exception as exc:
        reason=re.sub(r'https?://\S+','[URL]',str(exc).replace(token(),'[REDACTED]'))
        save(HERE/'controller_failure.json',dict(status='controller_stopped',observed_at=stamp(),
            exception_type=type(exc).__name__,reason=reason,new_starts_allowed=False,remote_jobs_not_cancelled=True))
        print('監視停止:',type(exc).__name__,reason,flush=True);raise SystemExit(1)
