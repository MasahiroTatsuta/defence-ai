"""固定R0の受理済み初回2戦を継承し主400戦で停止する段階実行。30秒低負荷監視、初回全回収後最大5枠で進行。"""
from datetime import datetime,timedelta,timezone
import fcntl
import os
from pathlib import Path
import subprocess
import sys
import time
from common import HERE,ROOT,read,save,sha,stamp
from gates import PHASES,phase_report,resource_reservation
import launch

PROCESSES={}


def apply_repairs(spec,state):
    path=HERE/'repair_approvals.json'
    if not path.exists():return
    from audit import inventory
    for approval in read(path):
        job_id=approval['job_id'];name=approval['attempt']
        assert job_id in spec['authorized_job_ids']
        item=state['jobs'][job_id]
        if name in item.get('resolved_failed_attempts',[]):continue
        assert name in item['attempts'] and not item.get('accepted_attempt')
        assert live_watch(name).get('status')=='failed'
        proof=HERE/approval['audit_path'];assert sha(proof)==approval['audit_sha256']
        report=read(proof);archive=HERE/name/'job01/recovered'
        assert report['attempt']==name and report['partial_success_samples_added']==0
        assert report['status']=='failure_originals_verified_not_performance_samples'
        assert report['inventory_sha256']==sha(archive/'inventory.json')
        inventory(archive,'inventory.json',{'inventory.json'})
        item.setdefault('resolved_failed_attempts',[]).append(name)
        item.setdefault('repair_audits',{})[name]=approval['audit_sha256']
        item['repair_retry_pending']=True
        print(stamp(),'repair_approved',job_id,name,flush=True)


def live_watch(attempt):
    path=HERE/attempt/'watch_state.json'
    return read(path) if path.exists() else {}


def ensure_watch(attempt):
    folder=HERE/attempt;state=live_watch(attempt)
    if state.get('status') in ('complete','failed'):return
    process=PROCESSES.get(attempt)
    if process is not None and process.poll() is None:return
    if state.get('pid'):
        try:os.kill(state['pid'],0);return
        except ProcessLookupError:pass
    if not (folder/'job01/post_once.lock').exists():return
    with (folder/'watch.log').open('a') as log:
        PROCESSES[attempt]=subprocess.Popen([sys.executable,'-B',str(HERE/'watch.py'),str(folder)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)


def collect(spec,state):
    active=[];errors=[]
    for job in spec['jobs']:
        item=state['jobs'][job['id']]
        for name in item['attempts']:
            ensure_watch(name);w=live_watch(name)
            if w.get('status') not in ('complete','failed'):active.append(name)
            elif w['status']=='failed' and name not in item.get('resolved_failed_attempts',[]):
                errors.append(dict(attempt=name,reason=w.get('reason','watch failed')))
        if not item.get('accepted_attempt'):
            # Predeclared canonical rule: earliest POST among fully verified successes;
            # an earlier live attempt must finish before choosing a later duplicate.
            for name in item['attempts']:
                w=live_watch(name)
                if w.get('status')=='failed':continue
                if w.get('status')=='complete':
                    item.update(accepted_attempt=name,accepted_raw_bytes=w['raw_bytes'],verified_matches=w['verified_matches'],
                        accepted_report_sha256=sha(HERE/name/'job01/recovery_report.json'))
                    print(stamp(),'recovered',job['id'],w['verified_matches'],flush=True)
                break
    state['verified_matches']=sum(v.get('verified_matches',0) for v in state['jobs'].values())
    state['active_attempts']=active;state['errors']=errors
    state['resource_reservation']=resource_reservation(spec,state['jobs'])
    if not state['resource_reservation']['fits']:errors.append(dict(reason='all-remaining five GiB reservation exceeded'))
    return active,errors


def start(spec,state,job,retry=False):
    item=state['jobs'][job['id']];number=len(item['attempts'])+1
    name=f"runs/{job['job']:03d}_{job['id']}_a{number:02d}";folder=HERE/name
    item['attempts'].append(name)
    save(HERE/'state.json',state)
    try:
        launch.preflight(job,state['jobs'],state['stage_deadlines']['confirmation'],folder)
    except BlockingIOError:
        item['attempts'].pop();save(HERE/'state.json',state);return False
    except BaseException:
        # Preflight artifacts stay on disk; a new allocation is never posted implicitly.
        item['attempts'].pop();save(HERE/'state.json',state);raise
    launch.commit_attempt(folder)
    try:launch.push(folder)
    except OSError as exc:
        if not (folder/'job01/post_once.lock').exists():raise
        save(folder/'post_connection_note.json',dict(reason=type(exc).__name__+': '+str(exc),at=stamp(),
            action='keep one-POST lock; inspect saved version/status; response timer remains from POST'))
    finally:
        if (folder/'job01/post_once.lock').exists():ensure_watch(name)
    print(stamp(),'posted',job['id'],read(folder/'job01/execution.json')['slug'],'retry' if retry else '',flush=True)
    return True


def initial(spec):
    resumed=stamp();r=spec['resource']
    for entry in r['prior_sources']:
        p=ROOT/entry['path'];assert sha(p)==entry['inventory_sha256']
        for name,pin in read(p).items():
            f=p.parent/name;assert f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256']
    from build import inherited
    _,oldstate,previous=inherited()
    from gates import normalize
    for job in spec['jobs']:
        if job['id'] in previous:
            assert len(normalize(Path(previous[job['id']]['accepted_attempt']),job))==previous[job['id']]['verified_matches']
            for name in previous[job['id']]['attempts']:
                if live_watch(name).get('status')=='failed':
                    archive=Path(name)/'job01/recovered'
                    from audit import inventory
                    inventory(archive,'inventory.json',{'inventory.json'})
    jobs={j['id']:dict(attempts=[]) for j in spec['jobs']};jobs.update(previous)
    return dict(status='running',resumed_utc=resumed,started_utc=spec['study_started_utc'],pid=os.getpid(),phase='extra',phase_index=1,
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        stage_deadlines=spec['fixed_stage_deadlines'],jobs=jobs,active_attempts=[],verified_matches=402,
        inherited_verified_matches=402,new_native_target=2,performance_target=840,authorized_matches=438,
        canonical_selection='earliest POST fully verified success; wait for earlier attempts',
        monitoring='30s controller, 60s GET, 45s SSE plus shared 429 Retry-After; model only meaningful changes')


def main():
    lock=(HERE/'campaign.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    spec=launch.frozen();path=HERE/'state.json';state=read(path) if path.exists() else initial(spec)
    assert state['stage_deadlines']==spec['fixed_stage_deadlines'], 'fixed study deadline changed'
    assert all(state['jobs'][name]==item for name,item in spec['inherited_jobs'].items()), 'inherited primary state changed'
    if state['status'] in ('complete','not_passed','stopped_resource_limit','complete'):return
    state.update(pid=os.getpid(),status='running');save(path,state)
    awake=subprocess.Popen(['caffeinate','-dimsu','-w',str(os.getpid())],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) if sys.platform=='darwin' else None
    if awake:state['caffeinate_pid']=awake.pid
    try:
        while True:
            apply_repairs(spec,state)
            active,errors=collect(spec,state)
            if errors:
                state['status']='attention_required';save(path,state)
                if not state.get('attention_printed'):
                    print(stamp(),'attention_required',errors,flush=True);state['attention_printed']=True
                time.sleep(30);continue
            if state.get('stop_reason'):
                if not active:
                    state.update(status='not_passed' if state['stop_reason']=='performance_gate_not_passed' else 'stopped_resource_limit',finished_utc=stamp())
                    save(path,state);return
                save(path,state);time.sleep(30);continue
            phase=state['phase'];stage='confirmation'
            if stage not in state['stage_deadlines']:
                state['stage_deadlines'][stage]=(datetime.now(timezone.utc)+timedelta(seconds=spec['resource']['time_caps_seconds'][stage])).isoformat()
            selected=[j for j in spec['jobs'] if j['phase']==phase and j['id'] in spec['authorized_job_ids']]
            if not selected:raise PermissionError('no jobs authorized in this phase')
            if all(state['jobs'][j['id']].get('accepted_attempt') for j in selected) and not active:
                assert state['verified_matches']==840
                report=phase_report(spec,state['jobs'],'extra')
                from gates import comparison
                decision=comparison().decision(read(HERE/'gates/primary.json'),report)
                print(stamp(),'extra_gate',report['status'],decision,flush=True)
                state.update(status='complete' if report['status']=='passed' else 'not_passed',finished_utc=stamp(),unstarted_matches=0,
                    new_verified_matches=438,performance_gate_evaluated=True,extra_performance_gate_evaluated=True,
                    inherited_primary_gate_status='passed',extra_gate_status=report['status'],extra_gate_sha256=sha(HERE/'gates/extra.json'),
                    performance_decision=decision,R0_adopted=False,active_output_reservations=0)
                save(path,state);return
            if datetime.now(timezone.utc)>=datetime.fromisoformat(state['stage_deadlines'][stage]):
                state['stop_reason']='stage_deadline_exceeded';save(path,state);continue
            # One same-condition re-upload per silent attempt, subject to all budgets/slots.
            for job in selected:
                item=state['jobs'][job['id']]
                if item.get('accepted_attempt') or not item['attempts']:continue
                latest=item['attempts'][-1];w=live_watch(latest)
                if item.get('repair_retry_pending') and w.get('status')=='failed' and len(active)<5:
                    assert latest in item['resolved_failed_attempts']
                    try:
                        if start(spec,state,job,True):item.pop('repair_retry_pending',None)
                    except BlockingIOError:pass
                    except OSError as exc:
                        note=type(exc).__name__+': '+str(exc)
                        if state.get('connection_note')!=note:print(stamp(),'repair_preflight_connection_wait',note,flush=True)
                        state['connection_note']=note
                    except Exception as exc:
                        state['stop_reason']='repair_resource_or_preflight_limit: '+type(exc).__name__+': '+str(exc)
                        print(stamp(),state['stop_reason'],flush=True)
                    break
                if w.get('retry_required') and w.get('status') not in ('complete','failed','recovering') and len(active)<5:
                    try:
                        execution=read(HERE/latest/'job01/execution.json')
                        fresh=launch.get(launch.API+'/kernels/status?'+launch.query(execution['slug']),launch.token())
                        save(HERE/latest/'retry_terminal_check.json',dict(at=stamp(),status=fresh))
                        if fresh['status'] in launch.TERMINAL:continue
                        if start(spec,state,job,True):break
                    except BlockingIOError:pass
                    except OSError as exc:
                        note=type(exc).__name__+': '+str(exc)
                        if state.get('connection_note')!=note:print(stamp(),'preflight_connection_wait',note,flush=True)
                        state['connection_note']=note
                    except Exception as exc:
                        state['stop_reason']='retry_resource_or_preflight_limit: '+type(exc).__name__+': '+str(exc)
                        print(stamp(),state['stop_reason'],flush=True)
                    break
            else:
                from gates import prerequisites
                first=prerequisites(spec,state['jobs'],phase)
                allowed=selected if state['jobs'][first]['accepted_attempt'] else []
                if len(active)<5:
                    job=next((j for j in allowed if not state['jobs'][j['id']]['attempts']),None)
                    if job:
                        try:start(spec,state,job)
                        except OSError as exc:
                            note=type(exc).__name__+': '+str(exc)
                            if state.get('connection_note')!=note:print(stamp(),'preflight_connection_wait',note,flush=True)
                            state['connection_note']=note
                        except Exception as exc:
                            state['stop_reason']='preflight_or_resource_limit: '+type(exc).__name__+': '+str(exc)
                            print(stamp(),state['stop_reason'],flush=True)
            save(path,state);time.sleep(30)
    finally:
        if awake and awake.poll() is None:awake.terminate();awake.wait(timeout=15)


if __name__=='__main__':main()
