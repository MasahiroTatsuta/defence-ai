"""全840固定カード・全試行原票・最終API・seed統計の独立再照合。MLなし。"""
from datetime import datetime
import math,os,statistics,subprocess,time
from common import HERE,ROOT,read,save,sha,stamp
import launch
from build import inherited
from recover import codes


def monitor_alive(pid):
    if not pid:return False
    try:os.kill(pid,0)
    except ProcessLookupError:return False
    cmd=subprocess.run(['ps','-p',str(pid),'-o','command='],capture_output=True,text=True).stdout
    return str(HERE) in cmd or 'kaggle_nb/response_watch.py' in cmd or 'caffeinate -dimsu -w' in cmd


def final_readonly(attempt):
    execution=read(attempt/'job01/execution.json');spec=read(attempt/'spec.json');credential=launch.token();query=launch.query(execution['slug'])
    pulled=launch.get(launch.API+'/kernels/pull?'+query,credential);meta=pulled['metadata'];launch.metadata_matches(meta,spec)
    assert codes(__import__('json').loads(pulled['blob']['source']))==codes(read(attempt/'notebook.ipynb'))
    if (attempt/'job01/response.json').exists():assert meta['id']==read(attempt/'job01/response.json')['kernelId']
    status=launch.get(launch.API+'/kernels/status?'+query,credential);assert status['status'] in launch.TERMINAL
    dest=HERE/'final_status'/execution['slug'];save(dest/'metadata.json',meta);save(dest/'status.json',status)
    return status


def estimate(values):return dict(n=len(values),mean=statistics.mean(values),se=statistics.stdev(values)/math.sqrt(len(values)))


def finish():
    spec=launch.frozen();state=read(HERE/'state.json');old,_,previous=inherited();primary=read(HERE/'gates/primary.json');extra=read(HERE/'gates/extra.json')
    assert state['status'] in ('complete','not_passed') and state['verified_matches']==840 and state['new_verified_matches']==438
    assert not state['active_attempts'] and not state['errors'] and state['unstarted_matches']==0 and state['active_output_reservations']==0
    assert state['extra_gate_sha256']==sha(HERE/'gates/extra.json') and state['stage_deadlines']==spec['fixed_stage_deadlines']
    assert datetime.fromisoformat(state['finished_utc'])<=datetime.fromisoformat(state['stage_deadlines']['confirmation'])
    assert all(state['jobs'][name]==item for name,item in previous.items())
    assert len(spec['jobs'])==73 and len(spec['authorized_job_ids'])==37
    scores={};outcomes={};rows=[];canonical=[];attempts=[];timing=[];rss=[];originals=raw_bytes=retained=0;pids=[state['pid'],state.get('caffeinate_pid')]
    new_attempt_count=0
    for job in spec['jobs']:
        item=state['jobs'][job['id']];a=HERE/item['accepted_attempt'];archive=a/'job01/recovered';receipt=read(a/'job01/recovery_report.json')
        assert sha(a/'job01/recovery_report.json')==item['accepted_report_sha256']
        assert receipt['status']=='api_and_all_files_verified' and receipt['c0_reference_verified'] and receipt['no_duplicate_zip']
        assert receipt['verified_matches']==sum(map(len,job['blocks'])) and receipt['archive_inventory_sha256']==sha(archive/'inventory.json')
        native,=(archive/'files').iterdir();assert not list(native.rglob('*.zip'))
        for index,group in enumerate(job['blocks'],1):
            block=read(native/'run'/f'block_{index:03d}.json')
            assert block['cards']==group and block['same_cpu'] and block['initial_state_rng_equal'] and not block['cpp_rng_internal_state_captured']
            for card in group:
                folder=native/'run/matches'/card['card_id'];metric=read(folder/'metrics.json');result=read(folder/'0/validation_results.json');detail,=result['details'].values()
                assert metric['card']==card and metric['completed'] and metric['failure'] is None and result['status']=='success' and detail['error'] is False and not metric['model_warmup']
                assert metric['projection_sha256']['PoolFocal']==spec['cpu_binding']['packages'][card['variant']]['members']
                key=(card['phase'],card['seed'],card['opponent'],card['color'],card['variant']);value=detail['scores'][card['color']]
                assert key not in scores and isinstance(value,(int,float)) and math.isfinite(value) and 0<=value<=1
                scores[key]=value;outcomes[key]=(result['win'],result['loss'],result['draw']);rows.append(dict(card,score=value,error=None,verified=True));rss.append(metric['peak_rss_bytes']/1024**3)
        timing.extend(t for r in receipt['timing'] for t in r['teams'].values())
        canonical.append(dict(job_id=job['id'],attempt=str(a),kernel_ref=receipt['kernel_ref'],version=1,verified_matches=receipt['verified_matches'],receipt_sha256=sha(a/'job01/recovery_report.json'),inventory_sha256=sha(archive/'inventory.json')))
        for name in item['attempts']:
            folder=HERE/name;watch=read(folder/'watch_state.json');assert watch['status'] in ('complete','failed') and not watch['active_session'];final_readonly(folder)
            p=folder/'job01/recovered/inventory.json';inv=read(p);base=p.parent;assert set(inv)=={str(f.relative_to(base)) for f in base.rglob('*') if f.is_file() and f!=p}
            for relative,pin in inv.items():
                f=(base/relative).resolve();assert f.is_relative_to(base.resolve()) and f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256']
            size=sum(v['bytes'] for v in inv.values());originals+=len(inv);raw_bytes+=size;retained+=size+p.stat().st_size
            pids.extend(watch.get(k) for k in ('pid','sse_pid','response_watch_pid'))
            is_new=job['id'] in spec['authorized_job_ids'];new_attempt_count+=is_new
            attempts.append(dict(path=str(folder),new_in_this_run=is_new,status=watch['status'],raw_files=len(inv),raw_bytes=size,inventory_sha256=sha(p)))
    expected={(c['phase'],c['seed'],c['opponent'],c['color'],c['variant']) for j in spec['jobs'] for g in j['blocks'] for c in g}
    assert set(scores)==expected and len(rows)==840
    reports={};estimates={}
    for phase,gate,ops in [('primary',primary,('H4','C0')),('extra',extra,('A25','B26','BenchMark'))]:
        mixture=ops if phase=='primary' else ops[:2];labels=[('mixture',mixture,('Red','Blue'))]+[(o,(o,),('Red','Blue')) for o in ops]+[(o+'/'+c,(o,),(c,)) for o in ops for c in ('Red','Blue')]
        estimates[phase]={}
        for label,opset,colors in labels:
            seeds=range(26110140,26110150 if opset==('BenchMark',) else 26110190)
            diffs=[statistics.mean(scores[phase,s,o,c,'R0']-scores[phase,s,o,c,'C0'] for o in opset for c in colors) for s in seeds]
            actual=estimate(diffs);reported=gate['estimates'][label]
            assert actual['n']==reported['n'] and all(abs(actual[k]-reported[k])<1e-14 for k in ('mean','se'));estimates[phase][label]=actual
        selected=[r for r in rows if r['phase']==phase]
        calculated=__import__('gates').comparison().evaluate(selected,[c for j in spec['jobs'] for g in j['blocks'] for c in g],phase)
        assert calculated['status']==gate['status'] and calculated['checks']==gate['checks'];reports[phase]=calculated
    stats={}
    for label,phase,ops in [('primary','primary',('H4','C0')),('extra_mixture','extra',('A25','B26')),('BenchMark','extra',('BenchMark',))]:
        stats[label]={};seeds=range(26110140,26110150 if label=='BenchMark' else 26110190)
        for arm in ('C0','R0'):
            selected=[k for k in scores if k[0]==phase and k[2] in ops and k[-1]==arm]
            means=[statistics.mean(scores[phase,s,o,c,arm] for o in ops for c in ('Red','Blue')) for s in seeds]
            stats[label][arm]=dict(estimate(means),matches=len(selected),win=sum(outcomes[k][0] for k in selected),loss=sum(outcomes[k][1] for k in selected),draw=sum(outcomes[k][2] for k in selected),opponents={o:statistics.mean(scores[k] for k in selected if k[2]==o) for o in ops})
    assert not [p for p in pids if monitor_alive(p)],'task monitor still alive'
    actual_total=spec['resource']['baseline_bytes']+spec['resource']['artifact_zip_bytes']+retained;assert actual_total<=spec['resource']['cap_bytes']
    decision=__import__('gates').comparison().decision(primary,extra);assert decision==state['performance_decision']
    save(HERE/'independent_rows.json',rows)
    save(HERE/'completion.json',dict(status='full_840_api_all_raw_and_independent_audit_passed',completed_utc=stamp(),
        inherited_verified_matches=402,new_verified_matches=438,verified_matches=840,verified_extra_matches=440,unstarted_matches=0,
        canonical_jobs=73,new_jobs=37,new_reuploads=new_attempt_count-37,total_reuploads=len(attempts)-73,failed_attempts=sum(a['status']=='failed' for a in attempts),canonical_match_errors=0,
        raw_files=originals,raw_bytes=raw_bytes,retained_with_inventories_bytes=retained,actual_retained_raw_plus_existing_zips_bytes=actual_total,output_cap_bytes=spec['resource']['cap_bytes'],
        primary_gate_status=primary['status'],extra_gate_status=extra['status'],extra_failed_checks=extra['failed_checks'],performance_decision=decision,performance_confirmed_candidate=decision=='performance_confirmed_final_zip_pending',
        statistics=stats,paired_seed_estimates=estimates,same_cpu_initial_physics_public_rng_verified_pairs=420,cpp_rng_internal_state_captured=False,
        max_official_action_seconds=max(t['official_max_seconds'] for t in timing),max_factory_plus_first_seconds=max(t['cold_first_seconds'] for t in timing),max_peak_rss_gib=max(rss),
        elapsed_since_study_preparation_seconds=(datetime.fromisoformat(state['finished_utc'])-datetime.fromisoformat(state['started_utc'])).total_seconds(),elapsed_since_resume_seconds=(datetime.fromisoformat(state['finished_utc'])-datetime.fromisoformat(state['resumed_utc'])).total_seconds(),
        stage_deadlines_preserved=state['stage_deadlines'],all_attempts_final_get_terminal_v1=True,monitor_pids_all_exited=True,running_or_recovery_pending=0,active_output_reservations=0,
        R0_adopted=False,final_submission_zip_offline_verified=False,competition_submission=False,local_model_ray_runs=0,new_gpu_runs=0,
        campaign_sha256=sha(HERE/'campaign.json'),state_sha256=sha(HERE/'state.json'),primary_gate_sha256=sha(HERE/'gates/primary.json'),extra_gate_sha256=sha(HERE/'gates/extra.json'),independent_rows_sha256=sha(HERE/'independent_rows.json'),verification_sha256=sha(HERE/'verification.json'),inherited_completion_sha256=spec['inherited_completion_sha256'],canonical=canonical,attempts=attempts))
    print('Independent full audit:',len(rows),'matches;',originals,'originals;',decision)


if __name__=='__main__':finish()
