"""7戦の実ZIP・保存版・全原本・CPU制限を独立再照合。提出はしない。"""
import json,os,subprocess,zipfile
from datetime import datetime
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp
import launch
from audit import verify,inventory


def finish():
    spec=launch.frozen();state=read(HERE/'state.json');assert state['status']=='complete' and state['verified_matches']==7
    assert not state['errors'] and not state['active_attempts'] and state['active_output_reservations']==0
    assert datetime.fromisoformat(state['finished_utc'])<=datetime.fromisoformat(spec['stage_deadline_utc'])
    package=spec['packages']['R0'];assert sha(ROOT/package['path'])==sha(package['desktop_path'])==package['zip_sha256']
    canonical=[];attempts=[];cards=[];max_action=0.;max_rss=0.;cold=forward=raw_files=raw_bytes=retained=0
    pids=[state['pid'],state.get('caffeinate_pid')]
    for job in spec['jobs']:
        item=state['jobs'][job['id']];accepted=HERE/item['accepted_attempt'];report=verify(accepted)
        assert report==read(accepted/'job01/recovery_report.json') and sha(accepted/'job01/recovery_report.json')==item['accepted_report_sha256']
        root,=(accepted/'job01/recovered/files').iterdir();artifact=root/'submission'/package['name']
        assert artifact.read_bytes()==(ROOT/package['path']).read_bytes()
        with zipfile.ZipFile(artifact) as z:assert z.testzip() is None
        for card in job['schedule']:
            dest=root/'matches'/card['card_id'];m=read(dest/'metrics.json');result=read(dest/'0/validation_results.json');detail,=result['details'].values()
            assert m['completed'] and m['failure'] is None and m['card']==card and detail['error'] is False and result['status']=='success'
            assert not m['model_warmup'] and m['includes_first_model_load'] and len(m['cpu_affinity'])==4 and m['torch_threads']==1
            times=[v for group in m['first_factory_inclusive_seconds'].values() for v in group];assert times and all(0<=v<3.0 for v in times)
            max_action=max(max_action,max(times));max_rss=max(max_rss,m['peak_rss_bytes']/1024**3);assert m['peak_rss_bytes']/1024**3<7.5
            for rec in m['policy_records'].values():
                for policy in rec['policies']:cold+=policy['cold_loads']
                forward+=rec.get('forward_calls',0)
            cards.append(card)
        canonical.append(dict(job_id=job['id'],attempt=item['accepted_attempt'],verified_matches=len(job['schedule']),report_sha256=sha(accepted/'job01/recovery_report.json')))
        for name in item['attempts']:
            a=HERE/name;w=read(a/'watch_state.json');assert w['status'] in ('complete','failed') and not w['active_session']
            status=launch.current(a);assert status['status'] in launch.TERMINAL
            inv=inventory(a/'job01/recovered');size=sum(v['bytes'] for v in inv.values());raw_files+=len(inv);raw_bytes+=size;retained+=size+(a/'job01/recovered/inventory.json').stat().st_size
            pids.extend(w.get(k) for k in ('pid','sse_pid','response_watch_pid'))
            for f in a.glob('live_previous_*/state.json'):pids.append(read(f).get('pid'))
            attempts.append(dict(path=name,status=w['status'],kernel_ref='masahirotatsuta/'+read(a/'job01/execution.json')['slug'],raw_files=len(inv),raw_bytes=size,inventory_sha256=sha(a/'job01/recovered/inventory.json')))
    assert len(cards)==7 and len({c['card_id'] for c in cards})==7
    for pid in pids:
        if not pid:continue
        cmd=subprocess.run(['ps','-p',str(pid),'-o','command='],capture_output=True,text=True).stdout
        assert not any(word in cmd for word in ('watch.py','follow.py','campaign.py','caffeinate -dimsu -w')),(pid,cmd)
    total=spec['budget']['baseline_retained_bytes']+package['zip_bytes']+retained;assert total<=spec['budget']['cap_bytes']
    save(HERE/'completion.json',dict(status='submission_zip_offline_verified',completed_utc=stamp(),verified_matches=7,canonical_match_errors=0,
        package=package,canonical=canonical,attempts=attempts,reuploads=len(attempts)-2,failed_attempts=sum(a['status']=='failed' for a in attempts),
        raw_files=raw_files,raw_bytes=raw_bytes,retained_with_inventories_bytes=retained,all_retained_plus_existing_zips_bytes=total,cap_bytes=spec['budget']['cap_bytes'],
        max_factory_inclusive_action_seconds=max_action,max_peak_rss_gib=max_rss,cold_model_loads=cold,nn_forward_calls=forward,
        saved_cpu_private_offline_metadata_verified=True,actual_zip_bytes_equal_local_desktop_and_after_matches=True,all_required_functions_actual_policy_verified=True,
        monitor_pids_all_exited=True,running_or_recovery_pending=0,active_output_reservations=0,performance_samples_added=0,
        prior_performance_confirmation_sha256=spec['performance_proof_sha256'],performance_confirmed_candidate=True,
        formal_adoption_or_public_selection_changed=False,competition_submission=False,other_training_seed_generalization_verified=False,
        local_model_ray_runs=0,new_gpu_runs=0,stage_deadline_utc=spec['stage_deadline_utc'],
        elapsed_seconds=(datetime.fromisoformat(state['finished_utc'])-datetime.fromisoformat(state['started_utc'])).total_seconds(),
        campaign_sha256=sha(HERE/'campaign.json'),state_sha256=sha(HERE/'state.json'),verification_sha256=sha(HERE/'verification.json')))
    print('Independent actual ZIP offline audit passed:7 matches;',raw_files,'raw files; action',max_action,'RSS',max_rss)


if __name__=='__main__':finish()
