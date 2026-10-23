"""先行1戦の全回収後に残6戦。30秒監視と300秒同条件再POST。"""
import fcntl,os,subprocess,sys,time
from datetime import datetime,timezone
from common import HERE,ROOT,read,save,sha,stamp
import launch

PROCESSES={}


def watch(name):
    f=HERE/name/'watch_state.json';return read(f) if f.exists() else {}


def ensure_watch(name):
    w=watch(name)
    if w.get('status') in ('complete','failed'):return
    if w.get('pid'):
        try:os.kill(w['pid'],0);return
        except ProcessLookupError:pass
    if not (HERE/name/'job01/post_once.lock').exists():return
    with (HERE/name/'watch.log').open('a') as log:
        PROCESSES[name]=subprocess.Popen([sys.executable,'-B',str(HERE/'watch.py'),str(HERE/name)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)


def collect(spec,state):
    active=[];errors=[]
    for job in spec['jobs']:
        item=state['jobs'][job['id']]
        for name in item['attempts']:
            ensure_watch(name);w=watch(name)
            if w.get('status') not in ('complete','failed'):active.append(name)
            elif w['status']=='failed' and name not in item.get('resolved_failed_attempts',[]):errors.append(dict(attempt=name,reason=w.get('reason')))
        if not item.get('accepted_attempt'):
            for name in item['attempts']:
                w=watch(name)
                if w.get('status')=='failed':continue
                if w.get('status')=='complete':
                    item.update(accepted_attempt=name,accepted_raw_bytes=w['raw_bytes'],verified_matches=w['verified_matches'],accepted_report_sha256=sha(HERE/name/'job01/recovery_report.json'))
                    print(stamp(),'recovered',job['id'],w['verified_matches'],flush=True)
                break
    state.update(active_attempts=active,errors=errors,verified_matches=sum(j.get('verified_matches',0) for j in state['jobs'].values()),resource_reservation=launch.resource(spec,state))
    return active,errors


def next_attempt_name(job,item):
    number=len(item['attempts'])+1
    while True:
        name=f"runs/{job['job']:03d}_{job['id']}_a{number:02d}"
        if not (HERE/name).exists():return name
        number+=1


def start(spec,state,job,retry=False):
    item=state['jobs'][job['id']];name=next_attempt_name(job,item);folder=HERE/name
    item['attempts'].append(name);save(HERE/'state.json',state)
    try:launch.preflight(job,state,folder)
    except BaseException:
        item['attempts'].pop();save(HERE/'state.json',state);raise
    launch.commit_attempt(folder)
    try:launch.push(folder)
    except OSError as exc:
        if not (folder/'job01/post_once.lock').exists():raise
        save(folder/'post_connection_note.json',dict(at=stamp(),reason=type(exc).__name__+': '+str(exc),action='one POST lock retained; inspect saved version'))
    finally:
        if (folder/'job01/post_once.lock').exists():ensure_watch(name)
    print(stamp(),'posted',job['id'],read(folder/'job01/execution.json')['slug'],'retry' if retry else '',flush=True)


def apply_repairs(spec,state):
    f=HERE/'repair_approvals.json'
    if not f.exists():return
    from audit import inventory
    for r in read(f):
        assert r['job_id'] in spec['authorized_job_ids'];item=state['jobs'][r['job_id']];name=r['attempt']
        if name in item.get('resolved_failed_attempts',[]):continue
        assert name in item['attempts'] and watch(name)['status']=='failed' and not item.get('accepted_attempt')
        proof=HERE/r['audit_path'];assert sha(proof)==r['audit_sha256'];p=read(proof)
        assert p['attempt']==name and p['partial_success_samples_added']==0
        assert p['inventory_sha256']==sha(HERE/name/'job01/recovered/inventory.json')
        inventory(HERE/name/'job01/recovered')
        item.setdefault('resolved_failed_attempts',[]).append(name);item['repair_retry_pending']=True


def main():
    lock=(HERE/'campaign.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    spec=launch.frozen();path=HERE/'state.json'
    state=read(path) if path.exists() else dict(status='running',started_utc=stamp(),jobs={j['id']:dict(attempts=[]) for j in spec['jobs']},active_attempts=[],errors=[],verified_matches=0,stage_deadline_utc=spec['stage_deadline_utc'])
    assert state['stage_deadline_utc']==spec['stage_deadline_utc'];state.update(pid=os.getpid(),status='running');save(path,state)
    awake=subprocess.Popen(['caffeinate','-dimsu','-w',str(os.getpid())]) if sys.platform=='darwin' else None
    if awake:state['caffeinate_pid']=awake.pid
    try:
        while True:
            apply_repairs(spec,state);active,errors=collect(spec,state)
            if errors:
                state['status']='attention_required';save(path,state)
                if state.get('last_errors')!=errors:print(stamp(),'attention_required',errors,flush=True);state['last_errors']=errors
                time.sleep(30);continue
            if state['verified_matches']==10 and not active:
                state.update(status='complete',finished_utc=stamp(),active_output_reservations=0,performance_samples_added=0)
                save(path,state);print(stamp(),'remaining_10_recovered',flush=True);return
            if datetime.now(timezone.utc)>=datetime.fromisoformat(spec['stage_deadline_utc']):state['stop_reason']='fixed_deadline_exceeded'
            if not state['resource_reservation']['fits']:state['stop_reason']='five_GiB_reservation_exceeded'
            if state.get('stop_reason'):
                save(path,state)
                if not active:state['status']='stopped_resource_limit';save(path,state);return
                time.sleep(30);continue
            selected=None;retry=False
            for job in spec['jobs']:
                item=state['jobs'][job['id']]
                if item.get('accepted_attempt'):continue
                if item['attempts']:
                    last=item['attempts'][-1];w=watch(last)
                    if (w.get('retry_required') or item.get('repair_retry_pending')) and len(active)<spec['self_live_max']:
                        e=read(HERE/last/'job01/execution.json');fresh=launch.get(launch.API+'/kernels/status?'+launch.query(e['slug']),launch.token())
                        save(HERE/last/'retry_terminal_check.json',fresh)
                        if fresh['status'] not in launch.TERMINAL or item.get('repair_retry_pending'):selected=job;retry=True;break
                elif len(active)<spec['normal_parallel'] and all(state['jobs'][spec['jobs'][n-1]['id']].get('accepted_attempt') for n in job['requires']):selected=job;break
            if selected:
                try:
                    start(spec,state,selected,retry);state['jobs'][selected['id']].pop('repair_retry_pending',None)
                except BlockingIOError:pass
                except OSError as exc:
                    note=type(exc).__name__+': '+str(exc)
                    if state.get('connection_note')!=note:print(stamp(),'connection_wait',note,flush=True)
                    state['connection_note']=note
            save(path,state);time.sleep(30)
    finally:
        if awake and awake.poll() is None:awake.terminate();awake.wait(timeout=15)


if __name__=='__main__':main()
