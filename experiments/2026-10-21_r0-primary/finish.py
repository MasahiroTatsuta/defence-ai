"""主400原票・全試行・最終GET・seed集計を独立再照合。ML/native起動なし。"""
from datetime import datetime
import math
import os
from pathlib import Path
import statistics
import subprocess
import time
from common import HERE,ROOT,read,save,sha,stamp
import launch


def monitor_alive(pid):
    if not pid:return False
    try:os.kill(pid,0)
    except ProcessLookupError:return False
    # 長時間後のPID再利用を、他アプリの監視継続と誤認しない。
    result=subprocess.run(['ps','-p',str(pid),'-o','command='],text=True,capture_output=True)
    cmd=result.stdout
    return str(HERE) in cmd or 'kaggle_nb/follow_logs.py' in cmd or 'kaggle_nb/response_watch.py' in cmd or 'caffeinate -dimsu -w' in cmd


def estimate(values):
    return dict(n=len(values),mean=statistics.mean(values),se=statistics.stdev(values)/math.sqrt(len(values)))


def finish():
    spec=launch.frozen();state=read(HERE/'state.json');gate=read(HERE/'gates/primary.json')
    assert state['status'] in ('primary_complete_extra_held','not_passed')
    assert state['verified_matches']==400 and not state['active_attempts'] and not state['errors']
    assert state['unstarted_matches']==440 and state['active_output_reservations']==0
    assert state['primary_gate_sha256']==sha(HERE/'gates/primary.json')
    assert state['stage_deadlines']==spec['fixed_stage_deadlines']
    assert datetime.fromisoformat(state['finished_utc'])<=datetime.fromisoformat(state['stage_deadlines']['confirmation'])
    selected=[j for j in spec['jobs'] if j['phase']=='primary']
    assert len(selected)==35 and len(spec['authorized_job_ids'])==35
    for j in spec['jobs']:
        if j['phase']=='extra':assert not state['jobs'][j['id']]['attempts']
    scores={};outcomes={};rows=[];canonical=[];attempts=[];timing=[];rss=[]
    originals=raw_bytes=retained=0;pids=[state['pid'],state.get('caffeinate_pid')]
    for job in selected:
        item=state['jobs'][job['id']];a=HERE/item['accepted_attempt'];archive=a/'job01/recovered'
        receipt=read(a/'job01/recovery_report.json')
        assert sha(a/'job01/recovery_report.json')==item['accepted_report_sha256']
        assert receipt['status']=='api_and_all_files_verified' and receipt['c0_reference_verified'] and receipt['no_duplicate_zip']
        assert receipt['verified_matches']==sum(map(len,job['blocks']))
        assert sha(archive/'inventory.json')==receipt['archive_inventory_sha256']
        native,=(archive/'files').iterdir()
        assert not list(native.rglob('*.zip'))
        for index,group in enumerate(job['blocks'],1):
            block=read(native/'run'/f'block_{index:03d}.json')
            assert block['cards']==group and block['same_cpu'] and block['initial_state_rng_equal']
            assert not block['cpp_rng_internal_state_captured']
            for c in group:
                folder=native/'run/matches'/c['card_id'];metric=read(folder/'metrics.json')
                result=read(folder/'0/validation_results.json');detail,=result['details'].values()
                assert metric['card']==c and metric['completed'] and metric['failure'] is None and result['status']=='success'
                assert detail['error'] is False and not metric['model_warmup']
                focal=spec['cpu_binding']['packages'][c['variant']]['members']
                assert metric['projection_sha256']['PoolFocal']==focal
                key=(c['seed'],c['opponent'],c['color'],c['variant'])
                value=detail['scores'][c['color']]
                assert key not in scores and isinstance(value,(float,int)) and math.isfinite(value) and 0<=value<=1
                scores[key]=value;outcomes[key]=(result['win'],result['loss'],result['draw'])
                rows.append(dict(c,score=value,error=None,verified=True))
                rss.append(metric['peak_rss_bytes']/1024**3)
        timing.extend(t for r in receipt['timing'] for t in r['teams'].values())
        canonical.append(dict(job_id=job['id'],attempt=str(a),kernel_ref=receipt['kernel_ref'],version=1,
            verified_matches=receipt['verified_matches'],receipt_sha256=sha(a/'job01/recovery_report.json'),
            inventory_sha256=sha(archive/'inventory.json')))
        for name in item['attempts']:
            folder=HERE/name;w=read(folder/'watch_state.json');assert w['status'] in ('complete','failed') and not w['active_session']
            assert launch.current(folder)['status'] in launch.TERMINAL
            time.sleep(1.1)
            p=folder/'job01/recovered/inventory.json';inv=read(p);base=p.parent
            assert set(inv)=={str(f.relative_to(base)) for f in base.rglob('*') if f.is_file() and f!=p}
            for relative,pin in inv.items():
                f=(base/relative).resolve();assert f.is_relative_to(base.resolve())
                assert f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256']
            size=sum(v['bytes'] for v in inv.values());originals+=len(inv);raw_bytes+=size;retained+=size+p.stat().st_size
            pids.extend(w.get(k) for k in ('pid','sse_pid','response_watch_pid'))
            attempts.append(dict(path=name,status=w['status'],raw_files=len(inv),raw_bytes=size,inventory_sha256=sha(p)))
    seeds=list(range(26110140,26110190));ops=('H4','C0');colors=('Red','Blue')
    expected={(s,o,c,a) for s in seeds for o in ops for c in colors for a in ('C0','R0')}
    assert set(scores)==expected and len(rows)==400
    estimates={}
    for label,oset,cset in [('mixture',ops,colors)]+[(o,(o,),colors) for o in ops]+[(o+'/'+c,(o,),(c,)) for o in ops for c in colors]:
        d=[statistics.mean(scores[s,o,c,'R0']-scores[s,o,c,'C0'] for o in oset for c in cset) for s in seeds]
        actual=estimate(d);reported=gate['estimates'][label]
        assert actual['n']==reported['n'] and all(abs(actual[k]-reported[k])<1e-14 for k in ('mean','se'))
        estimates[label]=actual
    from gates import comparison
    calculated=comparison().evaluate(rows,[c for j in spec['jobs'] for g in j['blocks'] for c in g],'primary')
    assert calculated['status']==gate['status'] and calculated['checks']==gate['checks']
    stats={}
    for arm in ('C0','R0'):
        by_seed=[statistics.mean(scores[s,o,c,arm] for o in ops for c in colors) for s in seeds]
        stats[arm]=dict(estimate(by_seed),matches=200,win=sum(v[0] for k,v in outcomes.items() if k[-1]==arm),
            loss=sum(v[1] for k,v in outcomes.items() if k[-1]==arm),draw=sum(v[2] for k,v in outcomes.items() if k[-1]==arm),
            opponents={o:statistics.mean(v for k,v in scores.items() if k[1]==o and k[-1]==arm) for o in ops})
    assert not [p for p in pids if monitor_alive(p)], 'task monitor remains alive'
    total=spec['resource']['baseline_bytes']+spec['resource']['artifact_zip_bytes']+retained
    assert total<=spec['resource']['cap_bytes']
    save(HERE/'independent_rows.json',rows)
    save(HERE/'completion.json',dict(status='primary_400_api_all_raw_and_independent_audit_passed',completed_utc=stamp(),
        inherited_matches=2,new_verified_matches=398,verified_matches=400,unstarted_extra_matches=440,
        canonical_jobs=35,new_jobs=34,reuploads=len(attempts)-35,failed_attempts=sum(a['status']=='failed' for a in attempts),
        canonical_match_errors=0,raw_files=originals,raw_bytes=raw_bytes,retained_with_inventories_bytes=retained,
        actual_retained_raw_plus_existing_zips_bytes=total,output_cap_bytes=spec['resource']['cap_bytes'],
        primary_gate_status=gate['status'],failed_checks=gate['failed_checks'],statistics=stats,paired_seed_estimates=estimates,
        same_cpu_initial_physics_public_rng_verified_pairs=200,cpp_rng_internal_state_captured=False,
        max_official_action_seconds=max(t['official_max_seconds'] for t in timing),
        max_factory_plus_first_seconds=max(t['cold_first_seconds'] for t in timing),max_peak_rss_gib=max(rss),
        elapsed_since_first_study_preparation_seconds=(datetime.fromisoformat(state['finished_utc'])-datetime.fromisoformat(state['started_utc'])).total_seconds(),
        elapsed_since_resume_seconds=(datetime.fromisoformat(state['finished_utc'])-datetime.fromisoformat(state['resumed_utc'])).total_seconds(),
        stage_deadlines_preserved=state['stage_deadlines'],all_attempts_final_get_terminal_v1=True,
        monitor_pids_all_exited=True,running_or_recovery_pending=0,active_output_reservations=0,
        R0_adopted=False,heldout_and_benchmark_started=False,final_submission_zip_offline_verified=False,
        competition_submission=False,local_model_ray_runs=0,new_gpu_runs=0,
        campaign_sha256=sha(HERE/'campaign.json'),gate_sha256=sha(HERE/'gates/primary.json'),
        state_sha256=sha(HERE/'state.json'),independent_rows_sha256=sha(HERE/'independent_rows.json'),
        verification_sha256=sha(HERE/'verification.json'),canonical=canonical,attempts=attempts))
    print('independent audit:',len(rows),'matches;',originals,'originals;',gate['status'],'; extra 440 unstarted')


if __name__=='__main__':finish()
