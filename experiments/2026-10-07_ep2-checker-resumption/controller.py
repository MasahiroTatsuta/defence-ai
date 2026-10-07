"""Verify24 diagnostics before fresh160; recover all active lanes on failure."""
import argparse
import fcntl
import os
import re
import time
import urllib.error
import http.client
from campaign_common import *
from remote import require_saved,preflight,push,current,archive,directory,token,stamp
from verify_campaign import verify_job,aggregate


def ready_jobs(p,completed,active,attempted,stopped):
    if stopped: return []
    busy = {j['lane'] for j in active}
    ready = []
    for job in p['jobs']:
        if job['job'] in attempted or job['lane'] in busy or not set(job['requires']) <= completed: continue
        ready.append(job)
        busy.add(job['lane'])
        if len(ready)+len(active) == p['maximum_parallel_jobs']: break
    return ready


def failure(job,exc,run,tok):
    dest=directory(job)
    state=read(run/'summary.json') if run is not None and (run/'summary.json').exists() else {}
    reason=re.sub(r'https?://\S+','[URL]',str(exc).replace(tok,'[REDACTED]'))
    inventory=dest/'recovered/inventory.json'
    save(dest/'failure_report.json',dict(status='failed_recovered',job=job,reason=reason,
        exception_type=type(exc).__name__,observed_at=stamp(),run_status=state.get('status'),
        completed_prefix_observed=len(state.get('matches',[])),error_matches=state.get('error_matches'),
        next_jobs_allowed=False,performance_samples_added=0,inventory_sha256=sha(inventory) if inventory.exists() else None,
        archive_complete=inventory.exists(),api_only_archive=run is None and inventory.exists()))


def step(allow_starts=True):
    p,tok=plan(),token()
    from inheritance import validate
    validate()
    completed,attempted,active,failed,reports=set(),set(),[],[],{}
    recovery_pending=[]
    for job in p['jobs']:
        dest=directory(job)
        if (dest/'failure_report.json').exists():
            failed.append(job['job']);attempted.add(job['job']);continue
        if (dest/'recovery_report.json').exists():
            report=read(dest/'recovery_report.json')
            assert report['status']=='job_complete_raw_verified' and report['campaign_id']==p['campaign_id']
            completed.add(job['job']);attempted.add(job['job']);reports[job['job']]=report;continue
        if not (dest/'launch/launch_report.json').exists():
            assert not (dest/'launch/post_once.lock').exists(),'unknown POST; never retransmit'
            continue
        attempted.add(job['job']);run=None
        try:
            status,_=current(job,tok)
            if status['status'] not in ('complete','error','cancelAcknowledged'):
                active.append(job);continue
            if status['status']!='complete':
                save(HERE/'stop_after_current.flag',dict(requested_at=stamp(),reason='terminal failed job; GET-only recovery'))
            run=archive(job,tok)
            assert status['status']=='complete','Kaggle '+status['status']+'; cause unconfirmed'
            assert run is not None,'Kaggle complete without project outputs'
            report=verify_job(job)
            save(dest/'recovery_report.json',report)
            reports[job['job']]=report;completed.add(job['job'])
            print('回収・原票検査合格:',job['name'],report['completed_matches_verified'],'試合',flush=True)
        except (urllib.error.URLError,TimeoutError,ConnectionError,http.client.HTTPException) as exc:
            if isinstance(exc,urllib.error.HTTPError) and 400<=exc.code<500 and exc.code not in (408,429):
                failure(job,exc,run,tok);failed.append(job['job'])
            else:
                # Finish the other lane before waiting. Download retries use
                # GET and the same saved version; never restart a notebook.
                active.append(job);recovery_pending.append(job['job'])
                save(dest/'recovery_pending.json',dict(observed_at=stamp(),exception_type=type(exc).__name__,
                    new_starts_allowed=False,post_retry=False))
        except (AssertionError,RuntimeError,ValueError,KeyError,TypeError,OSError) as exc:
            failure(job,exc,run,tok);failed.append(job['job'])
    stopped=bool(failed) or (HERE/'stop_after_current.flag').exists()
    started=[]
    if allow_starts and not recovery_pending:
        for job in ready_jobs(p,completed,active,attempted,stopped):
            try:
                require_saved()
                for prerequisite in job['requires']:
                    assert verify_job(p['jobs'][prerequisite-1])==reports[prerequisite]
                push(job,preflight(job,tok),tok)
                active.append(job);started.append(job['job']);attempted.add(job['job'])
            except (AssertionError,RuntimeError,ValueError,KeyError,TypeError,OSError) as exc:
                if isinstance(exc,(urllib.error.URLError,TimeoutError,ConnectionError)):raise
                reason=re.sub(r'https?://\S+','[URL]',str(exc).replace(tok,'[REDACTED]'))
                save(HERE/'stop_after_current.flag',dict(requested_at=stamp(),reason='start gate failed; recover active lanes'))
                save(directory(job)/'start_blocked.json',dict(observed_at=stamp(),exception_type=type(exc).__name__,reason=reason,
                    new_starts_allowed=False,POST_attempted=(directory(job)/'launch/post_once.lock').exists()))
                if (directory(job)/'launch/launch_report.json').exists():
                    active.append(job);attempted.add(job['job'])
                stopped=True
                break
    summary=aggregate(list(reports.values()),p)
    save(HERE/'aggregate.json',summary)
    status=('complete' if completed=={j['job'] for j in p['jobs']} else 'failed_waiting_for_active_recovery' if failed and active
        else 'failed_stopped_new_starts' if failed else 'stopped_waiting_for_active_recovery' if stopped and active
        else 'stopped' if stopped else 'running')
    report=dict(status=status,campaign_id=p['campaign_id'],observed_at=stamp(),controller_pid=os.getpid(),
        completed_jobs=sorted(completed),active_jobs=[j['job'] for j in active],failed_jobs=failed,
        recovery_pending_jobs=recovery_pending,inherited_diagnostic_matches=4,
        started_this_cycle=started,pending_jobs=[j['job'] for j in p['jobs'] if j['job'] not in completed|attempted],
        raw_verified_matches=summary['diagnostic_matches_verified'],replay_snapshots_verified=0,
        performance_matches_verified=summary['performance_matches_verified'],auto_adopt=False)
    save(HERE/'controller_state.json',report)
    print('状態:',status,'診断:',summary['diagnostic_matches_verified'],'/24','比較:',summary['performance_matches_verified'],'/160','実行中:',report['active_jobs'],flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--watch',action='store_true');parser.add_argument('--step',action='store_true')
    parser.add_argument('--status',action='store_true');parser.add_argument('--stop-new',action='store_true')
    args = parser.parse_args()
    if args.status: print(json.dumps(read(HERE/'controller_state.json'),ensure_ascii=False,indent=2));return
    if args.stop_new: save(HERE/'stop_after_current.flag',dict(requested_at=stamp()));return
    assert args.watch or args.step
    with (HERE/'controller.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require_saved()
        save(HERE/'controller_process.json',dict(pid=os.getpid(),started_at=stamp(),campaign_id=plan()['campaign_id']))
        while True:
            try:
                report = step()
                if not args.watch or report['status'] in ('complete','stopped','failed_stopped_new_starts'): break
            except (urllib.error.URLError,TimeoutError,ConnectionError) as exc:
                save(HERE/'controller_network_error.json',dict(observed_at=stamp(),type=type(exc).__name__))
                print('通信待ち:',type(exc).__name__,flush=True)
                if not args.watch or isinstance(exc,urllib.error.HTTPError) and exc.code in (401,403): raise
            time.sleep(45)


if __name__ == '__main__':
    try: main()
    except Exception as exc:
        reason = re.sub(r'https?://\S+','[URL]',str(exc).replace(token(),'[REDACTED]'))
        save(HERE/'controller_failure.json',dict(status='controller_stopped',observed_at=stamp(),exception_type=type(exc).__name__,
            reason=reason,new_starts_allowed=False,remote_jobs_not_cancelled=True))
        print('監視停止:',type(exc).__name__,reason,flush=True)
        raise SystemExit(1)
