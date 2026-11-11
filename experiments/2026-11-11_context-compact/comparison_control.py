"""CPU resource20 -> fixed exploration -> gated confirmation -> actualZIP7."""
from datetime import datetime,timezone
import fcntl,json,os,shutil,signal,subprocess,sys,time
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from transport import API,get,token
from platform_api import query
from recover import fetch
from bootstrap_control import failure_details,wants_retry,TERMINAL
from comparison_transport import post,verify,RUNS
from comparison_statistics import evaluate,reforecast


def follower(attempt):
    path=attempt/'live/state.json'
    if path.exists():
        old=read(path);pid=old.get('pid')
        if pid:
            command=subprocess.run(['ps','-p',str(pid),'-o','command='],capture_output=True,text=True).stdout
            if str(HERE/'follow.py') in command:return pid
        # Keep old stream and resume from a new directory with explicit continuity.
        number=1
        while (attempt/f'live_archive_{number}').exists():number+=1
        old_dir=attempt/f'live_archive_{number}';(attempt/'live').rename(old_dir)
        (attempt/'live').mkdir();save(attempt/'live/progress_continuity.json',old)
    e=read(attempt/'job01/execution.json')
    with (attempt/'follow.log').open('ab') as log:
        p=subprocess.Popen([sys.executable,'-B',str(HERE/'follow.py'),'--kernel',OWNER+'/'+e['slug'],'--version','1','--out',str(attempt/'live')],stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
    return p.pid


def stop_follower(pid):
    command=subprocess.run(['ps','-p',str(pid),'-o','command='],capture_output=True,text=True).stdout
    if str(HERE/'follow.py') in command:
        try:os.kill(pid,signal.SIGTERM)
        except ProcessLookupError:pass


def phase(name):
    jobs=[j for j in read(HERE/'comparison_plan.json')['jobs'] if j['phase']==name]
    attempts=sorted(p for p in RUNS.glob(name+'_*') if (p/'job01/post_once.lock').exists())
    watching={};accepted={};failed=False
    def accept(report,attempt):
        pin=HERE/'comparison_accepted'/(report['job_id']+'.json')
        if not pin.exists():
            save(pin,dict(attempt=str(attempt),inventory_sha256=report['inventory_sha256'],at=stamp(),
                          rule='first verified success observed in submission-order polling; no score selection'))
        bound=read(pin)
        if bound['attempt']==str(attempt):
            assert bound['inventory_sha256']==report['inventory_sha256']
            accepted[report['job_id']]=report
    while True:
        pending=[];retries=[]
        for a in attempts:
            done=a/'recovery_done.json'
            if done.exists():
                r=read(done)
                if r['status']=='all_raw_independently_verified':accept(r,a)
                else:failed=True
                continue
            if a not in watching:watching[a]=follower(a)
            e=read(a/'job01/execution.json')
            try:r=get(API+'/kernels/status?'+query(e['slug']),token());save(a/'status.json',r)
            except OSError:r=dict(status='unknown')
            if r['status'] in TERMINAL:
                try:
                    fetch(e['slug'],a/'job01/recovered')
                    try:report=verify(a)
                    except Exception as exc:report=dict(failure_details(exc),status='failed_all_raw_recovered');failed=True
                    save(done,report);stop_follower(watching[a])
                    if report['status']=='all_raw_independently_verified':accept(report,a)
                except Exception as exc:save(a/'recovery_error.json',failure_details(exc));pending.append(a)
            else:
                pending.append(a)
                if wants_retry(a,r) and not (a/'retry_action.json').exists():retries.append(a)
        if not failed and len(pending)<3:
            target=None
            if retries:
                a=retries[0];j=read(a/'job.json')
                if j['id'] not in accepted:target=(next(x for x in jobs if x['id']==j['id']),j['serial']+1,a)
            if target is None:
                launched={read(a/'job.json')['id'] for a in attempts}
                ready=[j for j in jobs if j['id'] not in launched and all(d in accepted for d in j['requires'])]
                if ready:target=(ready[0],1,None)
            if target:
                job,serial,old=target
                try:
                    a=post(job,serial);attempts.append(a);pending.append(a);watching[a]=follower(a)
                    if old:save(old/'retry_action.json',dict(status='same_conditions_reposted',new_attempt=str(a),at=stamp()))
                except BlockingIOError:pass
                except Exception as exc:save(HERE/'live/comparison_post_error.json',failure_details(exc));failed=True
        save(HERE/'live/comparison_state.json',dict(status='review_required' if failed else 'monitoring',phase=name,pid=os.getpid(),at=stamp(),
              completed_jobs=sorted(accepted),pending=[str(a) for a in pending],attempts=len(attempts)))
        if not pending:
            if failed:raise RuntimeError('CPU phase failed; all started attempts recovered; originals retained')
            if len(accepted)==len(jobs):
                reports=[accepted[j['id']] for j in jobs];rows=[r for x in reports for r in x['verified_rows']]
                assert len(rows)==sum(len(j['cards']) for j in jobs) and len({r['card_id'] for r in rows})==len(rows)
                save(HERE/(name+'_rows.json'),rows)
                save(HERE/(name+'_completion.json'),dict(status='all_phase_raw_recovered_verified',phase=name,at=stamp(),matches=len(rows),jobs=reports))
                return reports,rows
        time.sleep(30)


def export_selected():
    selection=read(HERE/'selection.json');candidate=read(HERE/'candidate_binding.json')
    if selection['selected']=='SwitchResidual':source=Path(candidate['path']);name='switchresidual_v120_20261111_ready.zip'
    else:source=ROOT/'submissions/learnerr0_e30_20261105_ready.zip';name='learnerr0_v120_20261111_ready.zip'
    expected=candidate['zip_sha256'] if selection['selected']=='SwitchResidual' else read(__import__('build_bootstrap').PARENT/'source_manifest.json')['spec']['bindings']['weights']['R0']['zip_sha256']
    assert sha(source)==expected
    targets=[ROOT/'submissions'/name,Path.home()/'Desktop'/name]
    for target in targets:
        assert not target.exists() or sha(target)==expected
    used=read(HERE/'supplemental_budget.json')['parent_training_and_prior_ZIP_raw_debit_bytes']+sum(p.stat().st_size for base in (HERE/'gpu_runs',HERE/'gpu_failures',HERE/'candidate') for p in base.rglob('*') if p.is_file())
    assert used+2*source.stat().st_size<=read(HERE/'budget.json')['new_components_bytes']['training_all_raw']
    for target in targets:
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():shutil.copy2(source,target)
        assert sha(target)==expected
    save(HERE/'final_artifact.json',dict(status='selected_actual_ZIP7_passed_exported',at=stamp(),selected=selection['selected'],zip_sha256=expected,
         bytes=source.stat().st_size,paths=[str(t) for t in targets],performance_improvement_confirmed=selection['selected']=='SwitchResidual',competition_submission=False))
    with (ROOT/'submissions/log.md').open('a') as log:log.write(f"\n2026-11-11 状況依存残差研究: {selection['selected']}を選択。v1.2.0実ZIP7戦合格、{name}、SHA {expected}。競技投稿は未実施。\n")


def main():
    verified_tls()
    if not os.environ.get('SSL_CERT_FILE'):os.environ['SSL_CERT_FILE']=str(ROOT/'.venv/lib/python3.10/site-packages/certifi/cacert.pem')
    safety=read(HERE/'comparison_safety.json');assert safety['status']=='passed_before_first_POST'
    for n,h in safety['files_sha256'].items():assert sha(HERE/n)==h,n
    from bind_candidate import bind
    if not (HERE/'candidate_binding.json').exists():bind()
    release=HERE/'comparison_release.json'
    if not release.exists():
        files=[*HERE.glob('comparison_*.py'),HERE/'build_comparison.py',HERE/'canonical_package.py',HERE/'bind_candidate.py',HERE/'feature_contract.py',HERE/'diagnostic_report.py',HERE/'finalize_research.py',*HERE.glob('native_helpers/*.py')]
        files += [HERE/n for n in ('candidate_binding.json','comparison_plan.json','protocol.json','budget.json','clock.json','seed_binding.json','supplemental_budget.json','origin.json','lossless_resource_reencoding.json')]
        save(release,dict(at=stamp(),files_sha256={str(p.relative_to(HERE)):sha(p) for p in files}))
    RUNS.mkdir(exist_ok=True)
    awake=subprocess.Popen(['caffeinate','-i','-w',str(os.getpid())]) if sys.platform=='darwin' else None
    try:
        reports,_=phase('resource');forecast=reforecast(reports);chosen='R0'
        if forecast['performance_launch_ready']:
            _,rows=phase('exploration');gate=evaluate(rows,'exploration');save(HERE/'exploration_gate.json',gate)
            if gate['passed']:
                save(HERE/'confirmation_candidate_lock.json',dict(candidate_sha256=read(HERE/'candidate_binding.json')['zip_sha256'],exploration_gate_sha256=sha(HERE/'exploration_gate.json'),at=stamp()))
                _,rows=phase('confirmation');confirmation=evaluate(rows,'confirmation');save(HERE/'confirmation_gate.json',confirmation)
                if confirmation['passed']:chosen='SwitchResidual'
        save(HERE/'selection.json',dict(selected=chosen,at=stamp(),candidate_sha256=read(HERE/'candidate_binding.json')['zip_sha256'],frozen_before_actual_ZIP=True))
        phase('selected_ZIP');export_selected()
        from finalize_research import finish
        finish()
        save(HERE/'research_completion.json',dict(status='all_new_study_versions_recovered_final_ZIP_review_and_GitHub_updated',at=stamp(),selected=chosen,competition_submission=False,prior_unknown_494_495_excluded=True))
    except BaseException as exc:
        save(HERE/'live/comparison_error.json',failure_details(exc));raise
    finally:
        if awake:awake.terminate()

if __name__=='__main__':
    with (HERE/'comparison.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);main()
