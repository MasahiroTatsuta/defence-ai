"""省エネの全工程制御。30秒監視、状態変化/新エラー/完了だけを通知する。"""
import fcntl,os,subprocess,sys,time
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp
import publication

OWNED={};LAST={}

def event(key,value):
    if LAST.get(key)==value:return
    LAST[key]=value;print(stamp(),key,value,flush=True)

def command(script,args=(),name=None):
    log=HERE/((name or script.removesuffix('.py'))+'.process.log')
    with log.open('a') as out:r=subprocess.run([sys.executable,'-B',str(HERE/script),*[str(a) for a in args]],cwd=ROOT,stdout=out,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError(script+' failed; '+str(log))

def commit(root,message):
    paths=[str(p.relative_to(ROOT)) for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.zip','.pth','.pt') and p.name not in ('terminal_cache.json',)]
    subprocess.run(['git','add','--',*paths],cwd=ROOT,check=True)
    subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m',message,'--',*paths],cwd=ROOT,check=True)

def publication_watch(folder):
    key=str(folder);w=folder/'watch_state.json';e=read(folder/'job01/execution.json')
    if key in OWNED:return
    previous=read(w) if w.exists() else {}
    def alive(pid):
        if not pid:return False
        r=subprocess.run(['ps','-o','stat=','-p',str(pid)],capture_output=True,text=True)
        return r.returncode==0 and bool(r.stdout.strip()) and not r.stdout.strip().startswith('Z')
    processes=[];state=dict(previous,status='watching',remote_status=previous.get('remote_status','queued'),started_utc=e['started_utc'],active_session=True)
    live=folder/'live'
    if not alive(previous.get('sse_pid')):
        continuity={}
        if live.exists():
            if (live/'state.json').exists():continuity=read(live/'state.json')
            saved=folder/('live_previous_'+str(time.time_ns()));live.rename(saved)
            continuity['preserved_source']=str(saved/'state.json')
        live.mkdir()
        if continuity:save(live/'progress_continuity.json',continuity)
        p=subprocess.Popen([sys.executable,'-B',str(HERE/'follow.py'),'--kernel','masahirotatsuta/'+e['slug'],'--version','1','--out',str(live),'--terminal-state',str(w)],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        processes.append(p);state['sse_pid']=p.pid
    if not alive(previous.get('response_watch_pid')):
        q=subprocess.Popen([sys.executable,'-B',str(ROOT/'kaggle_nb/response_watch.py'),'--experiment',str(folder),'--watch'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        processes.append(q);state['response_watch_pid']=q.pid
    OWNED[key]=processes;save(w,state)

def publish():
    folders=sorted(HERE.glob('publication*'),key=lambda p:p.name)
    folders=[p for p in folders if p.is_dir() and (p/'job01/post_once.lock').exists()]
    if not folders:folders=[publication.post(HERE/'main_proof.json',HERE/'full_future_budget.json')]
    accepted=None;retried=set()
    while True:
        active=[];failed=[]
        for folder in folders:
            if (folder/'completion.json').exists():accepted=accepted or folder;continue
            if (folder/'failure.json').exists():failed.append(folder);continue
            publication_watch(folder)
            try:
                result=publication.inspect(folder)
                state=read(folder/'watch_state.json');remote=read(folder/'job01/latest-status.json')['status'];state['remote_status']=remote
                event(folder.name,remote)
                if result:
                    state.update(status='complete' if result['status']=='all_api_outputs_verified' else 'failed',active_session=False)
                    for process in OWNED[str(folder)]:
                        if process.poll() is None:process.terminate()
                        process.wait(timeout=15)
                    if result['status']=='all_api_outputs_verified':accepted=accepted or folder
                    else:failed.append(folder)
                else:active.append(folder)
                save(folder/'watch_state.json',state)
            except (OSError,TimeoutError) as exc:
                event(folder.name+' connection',type(exc).__name__+': '+str(exc));active.append(folder)
        if accepted and not active:return accepted/'completion.json'
        if failed and not active and not accepted:raise RuntimeError('candidate publication failed; all raw recovered')
        for folder in list(active):
            if folder in retried or accepted or not (folder/'response_watch/retry_request.json').exists():continue
            # All original candidate transfers, including old versions, share the fixed128MiB pool.
            used=sum(sum(v['bytes'] for v in read(p/'job01/recovered/inventory.json').values()) if (p/'job01/recovered/inventory.json').exists() else 32*1024**2 for p in folders)
            if used+32*1024**2>128*1024**2:event('publication retry','fixed candidate Input capacity prevents retry');retried.add(folder);continue
            remote=publication.get(publication.API+'/kernels/status?'+publication.query(read(folder/'job01/execution.json')['slug']),publication.token())['status']
            if remote in ('complete','error','cancelAcknowledged'):continue
            new=publication.post(HERE/'main_proof.json',HERE/'full_future_budget.json',attempt_number=len(folders)+1);folders.append(new);retried.add(folder)
            save(folder/'retry_action.json',dict(status='same_condition_reposted',new_attempt=str(new),at=stamp()))
        time.sleep(30)

def phase(phase_name,pub,gate=None):
    folder=ROOT/'experiments'/('2026-10-29_o1-raw-cpu-'+phase_name)
    if not folder.exists():
        args=[phase_name,pub]+(['--resource-gate',gate] if gate else []);command('freeze_stage.py',args,name='freeze_'+phase_name)
        command('verify_stage.py',[folder],name='verify_'+phase_name);commit(folder,'Freeze O1_raw '+phase_name+' CPU cards, sources and full-future budget')
    if not (folder/'completion.json').exists():
        log=folder/'controller.log'
        with log.open('a') as out:p=subprocess.Popen([sys.executable,'-B',str(folder/'campaign.py')],cwd=ROOT,stdout=out,stderr=subprocess.STDOUT)
        while p.poll() is None:
            if (folder/'state.json').exists():
                state=read(folder/'state.json');event(phase_name+' verified',state['verified_matches'])
                if state['status']=='attention_required':event(phase_name+' ERROR',state.get('errors'))
            time.sleep(30)
        if p.returncode:raise RuntimeError(phase_name+' controller failed; '+str(log))
        command('finish_stage.py',[folder],name='finish_'+phase_name)
    done=read(folder/'completion.json');event(phase_name,done['status']);return done

def main():
    lock=(HERE/'supervise.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    state=dict(status='waiting_main',pid=os.getpid(),active_session=True,started_utc=stamp(),monitoring='scripts plus active Codex session; event-only model observations')
    save(HERE/'supervisor_state.json',state)
    awake=subprocess.Popen(['caffeinate','-dimsu','-w',str(os.getpid())]) if sys.platform=='darwin' else None
    try:
        mainroot=ROOT/'experiments/2026-10-29_o1-raw-main'
        while True:
            current=read(mainroot/'controller_state.json');event('main',current['status'])
            if not current['active_session']:
                if current['status']!='raw_main_all_api_outputs_verified':raise RuntimeError('main training requires investigation; '+current['status'])
                break
            time.sleep(30)
        if not (mainroot/'completion.json').exists():
            with (HERE/'main_finish.process.log').open('a') as log:
                r=subprocess.run([sys.executable,'-B',str(mainroot/'finish.py')],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
            if r.returncode:raise RuntimeError('raw main independent audit failed')
        if read(mainroot/'completion.json')['status']!='raw_main_all_originals_verified':raise RuntimeError('raw main failed; all originals retained')
        if not (HERE/'main_proof.json').exists():command('close_main.py')
        state['status']='publishing_candidates';save(HERE/'supervisor_state.json',state);pub=publish()
        state['status']='resource_30';save(HERE/'supervisor_state.json',state);done=phase('resource',pub)
        if done['status']!='all_phase_gates_passed':return fallback('計測用30戦の完了条件を満たさず')
        if not (HERE/'resource_gate.json').exists():command('resource_gate.py',[ROOT/'experiments/2026-10-29_o1-raw-cpu-resource',pub])
        gate=HERE/'resource_gate.json'
        if read(gate)['status']!='passed':return fallback('全780戦と最終検査の固定容量・時間予算を満たさず')
        for ph in ('exploration','confirmation'):
            state['status']=ph;save(HERE/'supervisor_state.json',state);done=phase(ph,pub,gate)
            if done['status']!='all_phase_gates_passed':return fallback(ph+'の事前統計ゲート不合格')
        state['status']='actual_zip_seven';save(HERE/'supervisor_state.json',state)
        final=ROOT/'experiments/2026-10-29_o1-raw-final-zip'
        if not final.exists():command('freeze_final.py',[pub,gate]);commit(final,'Freeze adopted O1_raw candidate actual-ZIP seven CPU/offline cards')
        if not (final/'completion.json').exists():
            with (final/'controller.log').open('a') as out:r=subprocess.run([sys.executable,'-B',str(final/'campaign.py')],cwd=ROOT,stdout=out,stderr=subprocess.STDOUT)
            if r.returncode:raise RuntimeError('final actual ZIP controller failed')
            if read(final/'state.json')['status']!='complete':return fallback('最終実ZIPの7戦検査を完了できず')
            with (final/'finish.log').open('a') as out:r=subprocess.run([sys.executable,'-B',str(final/'finish.py')],cwd=ROOT,stdout=out,stderr=subprocess.STDOUT)
            if r.returncode:raise RuntimeError('final actual ZIP independent audit failed')
        from export_selected import export
        export('O1_raw','探索・独立追試の両比較と保護条件、最終実ZIP7戦に合格');finish_state('selected_O1_zip_ready')
    except BaseException as exc:
        state.update(status='attention_required',reason=type(exc).__name__+': '+str(exc),active_session=False,at=stamp());save(HERE/'supervisor_state.json',state);event('ERROR',state['reason']);raise
    finally:
        if awake and awake.poll() is None:awake.terminate();awake.wait(timeout=15)

def finish_state(status):
    state=read(HERE/'supervisor_state.json');state.update(status=status,active_session=False,completed_utc=stamp());save(HERE/'supervisor_state.json',state);event('COMPLETE',status)
def fallback(reason):
    save(HERE/'selection.json',dict(selected='R0',reason=reason,O1_adopted=False,at=stamp()))
    from export_selected import export
    export('R0',reason);finish_state('selected_R0_zip_ready')

if __name__=='__main__':main()
