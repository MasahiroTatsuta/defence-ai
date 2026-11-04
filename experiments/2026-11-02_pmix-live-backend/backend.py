"""既存SSE・response_watch・Kaggle全回収へ接続する省エネ監視backend。"""
import json,os,subprocess,sys,time,urllib.parse,urllib.error
from datetime import datetime,timezone,timedelta
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,stamp,sha
from transport import API,get,token,fetch_files
import dispatcher
sys.path.insert(0,str(ROOT))
from kaggle_nb.gpu_reservation import ReservationError
sys.path.insert(0,str(ROOT/'kaggle_nb'))
import response_watch
from partial_recovery import preserve
sys.path.insert(0,str(ROOT/'experiments/2026-11-02_pmix-notebook-runner'))
from recover_all import fetch
sys.path.insert(0,str(ROOT/'experiments/2026-11-02_pmix-pipeline'))
from archive_audit import audit

class Backend:
    BudgetOrSlotUnavailable=ReservationError
    def __init__(self,*,include_detached=False):self.followers={};self.notified=set();self.include_detached=include_detached
    def list_attempts(self):
        rows=[]
        from restart_policy import delegated_names
        detached=set() if self.include_detached else delegated_names(HERE)
        for p in sorted((HERE/'runs').glob('*/job01/execution.json')):
            if p.parents[1].name in detached:continue
            attempt=p.parents[1];lock=p.parent/'post_once.lock'
            if not lock.exists():continue
            e=read(p);w=read(attempt/'watch_state.json') if (attempt/'watch_state.json').exists() else {}
            started=response_watch.parse(lock.read_text());elapsed=max(0,(datetime.now(timezone.utc)-started).total_seconds())
            deferred=read(attempt/'retry_deferred.json') if (attempt/'retry_deferred.json').exists() else {}
            delay=max(0,(response_watch.parse(deferred['not_before_utc'])-datetime.now(timezone.utc)).total_seconds()) if deferred.get('not_before_utc') else 0
            rows.append(dict(id=str(attempt),slug=e['slug'],version=e['version'],post_monotonic=time.monotonic()-elapsed,
                remote_status=w.get('remote_status'),all_api_recovered=w.get('all_api_recovered',False),
                retry_not_before_monotonic=time.monotonic()+delay if delay else 0,
                retry_dispatched=(attempt/'retry_action.json').exists() and read(attempt/'retry_action.json').get('status')=='same_workload_reposted',
                retry_blocked=(attempt/'retry_action.json').exists() and read(attempt/'retry_action.json').get('status')=='budget_or_slot_prevents_retry'))
        return rows
    def _follow(self,a):
        p=Path(a['id']);old=self.followers.get(a['id'])
        if old is not None and old.poll() is None:return
        watch=read(p/'watch_state.json') if (p/'watch_state.json').exists() else {}
        pid=watch.get('sse_pid')
        if type(pid) is int and pid>0:
            try:
                command=subprocess.check_output(['ps','-p',str(pid),'-o','command='],text=True,timeout=5)
                if str(HERE/'follow.py') in command and OWNER+'/'+a['slug'] in command and str(p/'live') in command:
                    if (p/'live/state.json').exists():return
            except (OSError,subprocess.SubprocessError):pass
        live=p/'live'
        if live.exists():
            saved=p/('live_previous_'+str(time.time_ns()));live.rename(saved);live.mkdir()
            state=saved/'state.json'
            if state.exists():save(live/'progress_continuity.json',read(state))
        else:live.mkdir()
        proc=subprocess.Popen([sys.executable,'-B',str(HERE/'follow.py'),'--kernel',OWNER+'/'+a['slug'],'--version',str(a['version']),'--out',str(live),'--terminal-state',str(p/'watch_state.json')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        self.followers[a['id']]=proc
        watch=read(p/'watch_state.json') if (p/'watch_state.json').exists() else {}
        watch['sse_pid']=proc.pid;save(p/'watch_state.json',watch)
        until=time.monotonic()+10
        while not (live/'state.json').exists():
            if proc.poll() is not None or time.monotonic()>=until:raise RuntimeError('SSE progress state unavailable')
            time.sleep(.05)
    def poll(self,a):
        p=Path(a['id'])
        try:status=get(API+'/kernels/status?'+urllib.parse.urlencode({'userName':OWNER,'kernelSlug':a['slug']}),token())['status']
        except urllib.error.HTTPError as exc:
            if exc.code!=404:raise
            # POST受付不明の404は終端扱いせず、無応答タイマーを継続する。
            status='not_found'
        path=p/'watch_state.json';state=read(path) if path.exists() else {};state.update(remote_status=status,status='watching',active_session=True,checked_utc=stamp());save(path,state)
        if status in ('complete','error','cancelAcknowledged'):return {'remote_status':status}
        if status!='not_found':self._follow(a)
        result=response_watch.check(p)
        if result['status']=='terminal':return {'remote_status':status}
        return {'remote_status':status,'last_saved_progress_monotonic':time.monotonic()-result['silence_seconds']}
    def preserve_snapshot_and_post_lock(self,a):
        p=Path(a['id'])/'response_watch'
        if not (p/'retry_request.json').exists() or not (p/'snapshot_inventory.json').exists():raise ValueError('response watcher snapshot not present')
        inv=read(p/'snapshot_inventory.json')
        if not {'job01/post_once.lock','job01/execution.json'}<=set(inv):raise ValueError('POST lock/execution snapshot missing')
        for name,pin in inv.items():
            rel=Path(name)
            if rel.is_absolute() or '..' in rel.parts:raise ValueError('invalid snapshot path')
            path=p/'snapshot'/rel
            if not path.is_file() or path.stat().st_size!=pin['bytes'] or sha(path)!=pin['sha256']:raise ValueError('retry snapshot changed')
        for name in ('job01/post_once.lock','job01/execution.json'):
            if sha(Path(a['id'])/name)!=inv[name]['sha256']:raise ValueError('original lock/execution changed')
    def reserve_and_repost_same_conditions(self,a):
        attempt=Path(a['id']);execution=read(attempt/'job01/execution.json')
        if execution['kind']=='sources_input':
            import source_input_dispatcher
            try:new=source_input_dispatcher.repost(attempt)
            except (ConnectionError,urllib.error.URLError):
                save(attempt/'retry_deferred.json',{'not_before_utc':(datetime.now(timezone.utc)+timedelta(seconds=300)).isoformat(),'reason':'slot_verification_unavailable'})
                raise
        elif execution['kind']=='sources':
            import source_dispatcher
            try:new=source_dispatcher.repost(attempt)
            except (ConnectionError,urllib.error.URLError):
                save(attempt/'retry_deferred.json',{'not_before_utc':(datetime.now(timezone.utc)+timedelta(seconds=300)).isoformat(),'reason':'slot_verification_unavailable'})
                raise
        else:new=dispatcher.repost(attempt)
        save(Path(a['id'])/'retry_action.json',{'status':'same_workload_reposted','new_attempt':str(new),'at':stamp()})
    def record_retry_blocked(self,a,reason):save(Path(a['id'])/'retry_action.json',{'status':'budget_or_slot_prevents_retry','reason':reason,'at':stamp()})
    def recover_all(self,a,status):
        p=Path(a['id']);e=read(p/'job01/execution.json');archive=p/'job01/recovered'
        partial_bytes=preserve(archive)
        if partial_bytes>=e['all_raw_cap_bytes']:raise ValueError('partial downloads exhausted raw output cap')
        snap=fetch(OWNER,a['slug'],archive,e['all_raw_cap_bytes']-partial_bytes,get=get,list_files=fetch_files)
        snap['preserved_partial_bytes']=partial_bytes
        if snap['remote_status']!=status:raise ValueError('terminal status changed during recovery')
        state=read(p/'watch_state.json');state.update(status='complete',remote_status=status,all_api_recovered=True,active_session=False,finished_utc=stamp())
        if status=='complete':
            try:
                if e['kind'] in ('sources','sources_input'):
                    sys.path.insert(0,str(ROOT/'experiments/2026-11-02_pmix-gpu2-release'))
                    from source_gate import verify
                    from api_attest import fetch as attest
                    name='source_input_reference.json' if e['kind']=='sources_input' else 'source_reference.json'
                    source_ref=read(ROOT/'experiments/2026-11-02_pmix-gpu2-release'/name)
                    state['archive_audit']=verify(p/'job01/recovered',read(p/'audit_spec.json'),source_ref,attest)
                    # 同一内容の旧版/再試行をそれぞれ保持し、全終端後に代表を決める。
                    save(p/'source_gate.json',state['archive_audit'])
                else:state['archive_audit']=audit(p/'job01/recovered',read(p/'audit_spec.json'))
            except Exception as exc:state['audit_error']=type(exc).__name__+': '+str(exc)
        else:state['audit_error']='remote kernel terminated '+status
        save(p/'watch_state.json',state);save(p/'recovery_summary.json',snap)
    def notify_once(self,result):
        rows=self.list_attempts();errors=[]
        for a in rows:
            p=Path(a['id'])/'watch_state.json'
            if p.exists() and read(p).get('audit_error'):errors.append(read(p)['audit_error'])
        message=dict(result,errors=errors,main_release=False)
        key=json.dumps(message,sort_keys=True,ensure_ascii=False)
        if key not in self.notified:self.notified.add(key);print(key,flush=True)
    def close(self):
        for proc in self.followers.values():
            if proc.poll() is None:proc.terminate();proc.wait(timeout=15)
