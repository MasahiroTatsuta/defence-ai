"""First pair -> all12 diagnostics -> fresh160 comparisons, independent gates."""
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
    if stopped: return []
    busy = {j['lane'] for j in active}
    ready = []
    for job in p['jobs']:
        if job['job'] in attempted or job['lane'] in busy or not set(job['requires']) <= completed: continue
        ready.append(job)
        busy.add(job['lane'])
        if len(ready)+len(active) == 2: break
    return ready


def step(allow_starts=True):
    p,tok = plan(),token()
    completed,attempted,active,failed,reports = set(),set(),[],[],{}
    for job in p['jobs']:
        dest = directory(job)
        if (dest/'failure_report.json').exists():
            failed.append(job['job']);attempted.add(job['job']);continue
        if (dest/'recovery_report.json').exists():
            report = read(dest/'recovery_report.json')
            assert report['status'] == 'job_complete_raw_verified' and report['campaign_id'] == p['campaign_id']
            completed.add(job['job']);attempted.add(job['job']);reports[job['job']] = report;continue
        if not (dest/'launch/launch_report.json').exists():
            assert not (dest/'launch/post_once.lock').exists(), 'unknown POST; never retransmit'
            continue
        attempted.add(job['job'])
        status,_ = current(job,tok)
        if status['status'] not in ('complete','error','cancelAcknowledged'):
            active.append(job);continue
        run = archive(job,tok)
        try:
            assert status['status'] == 'complete', 'Kaggle '+status['status']
            report = verify_job(job)
            save(dest/'recovery_report.json',report)
            reports[job['job']] = report
            completed.add(job['job'])
            print('回収・原票検査合格:',job['name'],report['completed_matches_verified'],'試合',flush=True)
        except (AssertionError,RuntimeError,ValueError,KeyError) as exc:
            state = read(run/'summary.json') if (run/'summary.json').exists() else {}
            reason = re.sub(r'https?://\S+','[URL]',str(exc).replace(tok,'[REDACTED]'))
            save(dest/'failure_report.json',dict(status='failed_recovered',job=job,reason=reason,
                exception_type=type(exc).__name__,observed_at=stamp(),run_status=state.get('status'),
                completed_prefix_observed=len(state.get('matches',[])),error_matches=state.get('error_matches'),
                next_jobs_allowed=False,performance_samples_added=0,inventory_sha256=sha(dest/'recovered/inventory.json')))
            failed.append(job['job'])
    stopped = bool(failed) or (HERE/'stop_after_current.flag').exists()
    started = []
    if allow_starts:
        for job in ready_jobs(p,completed,active,attempted,stopped):
            require_saved()
            for prerequisite in job['requires']:
                assert verify_job(p['jobs'][prerequisite-1]) == reports[prerequisite]
            if job['phase'] == 2:
                assert sum(reports[i]['completed_matches_verified'] for i in (1,2,3)) == 12
            push(job,preflight(job,tok),tok)
            active.append(job);started.append(job['job']);attempted.add(job['job'])
    summary = aggregate(list(reports.values()),p)
    save(HERE/'aggregate.json',summary)
    status = ('complete' if completed == set(range(1,24)) else 'failed_waiting_for_active_recovery' if failed and active
        else 'failed_stopped_new_starts' if failed else 'stopped_waiting_for_active_recovery' if stopped and active
        else 'stopped' if stopped else 'running')
    report = dict(status=status,campaign_id=p['campaign_id'],observed_at=stamp(),controller_pid=os.getpid(),
        completed_jobs=sorted(completed),active_jobs=[j['job'] for j in active],failed_jobs=failed,
        started_this_cycle=started,pending_jobs=[j['job'] for j in p['jobs'] if j['job'] not in completed|attempted],
        raw_verified_matches=summary['diagnostic_matches_verified'],replay_snapshots_verified=summary['replay_snapshots_verified'],
        performance_matches_verified=summary['performance_matches_verified'],auto_adopt=False)
    save(HERE/'controller_state.json',report)
    print('状態:',status,'診断:',report['raw_verified_matches'],'/12','比較:',report['performance_matches_verified'],'/160','実行中:',report['active_jobs'],flush=True)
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
