"""追加初回2戦だけを全回収・独立監査し残438戦未起動を認定する。"""
from datetime import datetime
import os,subprocess
from common import HERE,ROOT,read,save,sha,stamp
import launch
from gates import normalize,resource_reservation
from build import inherited


def alive(pid):
    if not pid:return False
    try:os.kill(pid,0)
    except ProcessLookupError:return False
    cmd=subprocess.run(['ps','-p',str(pid),'-o','command='],capture_output=True,text=True).stdout
    return str(HERE) in cmd or 'kaggle_nb/response_watch.py' in cmd or 'caffeinate -dimsu -w' in cmd


def finish():
    spec=launch.frozen();state=read(HERE/'state.json');primary,_,previous=inherited()
    assert state['status']=='initial_extra_pair_verified_remaining_held' and state['verified_matches']==402
    assert state['new_verified_matches']==2 and state['unstarted_matches']==438
    assert not state['active_attempts'] and not state['errors'] and not state['performance_gate_evaluated']
    assert state['active_output_reservations']==0 and state['stage_deadlines']==spec['fixed_stage_deadlines']
    assert datetime.fromisoformat(state['finished_utc'])<=datetime.fromisoformat(state['stage_deadlines']['confirmation'])
    assert all(state['jobs'][name]==item for name,item in previous.items())
    job=next(j for j in spec['jobs'] if j['phase']=='extra');assert job['id']=='extra_001'
    for other in spec['jobs']:
        if other['phase']=='extra' and other['id']!=job['id']:assert not state['jobs'][other['id']]['attempts']
    item=state['jobs'][job['id']];a=HERE/item['accepted_attempt'];receipt=read(a/'job01/recovery_report.json')
    assert sha(a/'job01/recovery_report.json')==item['accepted_report_sha256']
    assert receipt['verified_matches']==receipt['performance_samples_added']==2
    rows=normalize(a,job);assert len(rows)==2 and {r['variant'] for r in rows}=={'C0','R0'}
    assert {r['seed'] for r in rows}=={26110140} and {r['opponent'] for r in rows}=={'A25'} and {r['color'] for r in rows}=={'Red'}
    files=raw_bytes=retained=0;attempts=[];pids=[state['pid'],state.get('caffeinate_pid')]
    for name in item['attempts']:
        folder=HERE/name;w=read(folder/'watch_state.json');assert w['status'] in ('complete','failed') and not w['active_session']
        assert launch.current(folder)['status'] in launch.TERMINAL
        archive=folder/'job01/recovered';inv=read(archive/'inventory.json');assert set(inv)=={str(f.relative_to(archive)) for f in archive.rglob('*') if f.is_file() and f!=archive/'inventory.json'}
        for relative,pin in inv.items():
            f=(archive/relative).resolve();assert f.is_relative_to(archive.resolve()) and f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256']
        size=sum(v['bytes'] for v in inv.values());files+=len(inv);raw_bytes+=size;retained+=size+(archive/'inventory.json').stat().st_size
        pids.extend(w.get(k) for k in ('pid','sse_pid','response_watch_pid'))
        attempts.append(dict(path=name,slug=read(folder/'job01/execution.json')['slug'],status=w['status'],raw_files=len(inv),raw_bytes=size,inventory_sha256=sha(archive/'inventory.json')))
    assert not [pid for pid in pids if alive(pid)],'task monitor still alive'
    native,=(a/'job01/recovered/files').iterdir();block=read(native/'run/block_001.json')
    assert block['same_cpu'] and block['initial_state_rng_equal'] and not block['cpp_rng_internal_state_captured']
    assert not list(native.rglob('*.zip')) and receipt['c0_reference_verified']
    timing=[t for g in receipt['timing'] for t in g['teams'].values()];peak=max(read(native/'run/matches'/r['card_id']/'metrics.json')['peak_rss_bytes'] for r in rows)/1024**3
    actual=primary['actual_retained_raw_plus_existing_zips_bytes']+retained;assert actual<=spec['resource']['cap_bytes']
    save(HERE/'first_pair_rows.json',rows)
    completion=dict(status='extra_first_pair_api_all_raw_and_independent_audit_passed',completed_utc=stamp(),
        inherited_primary_cards=400,verified_extra_cards=2,verified_total_cards=402,unstarted_extra_cards=438,
        performance_gate_evaluated=False,extra_gate_evaluated=False,R0_adopted=False,accepted_attempt=item['accepted_attempt'],
        attempts=attempts,reuploads=len(attempts)-1,canonical_match_errors=0,raw_files=files,raw_bytes=raw_bytes,
        retained_with_inventories_bytes=retained,actual_retained_raw_plus_existing_zips_bytes=actual,
        all_remaining_resource_reservation=resource_reservation(spec,state['jobs']),
        same_cpu_initial_physics_public_rng_verified=True,cpp_rng_internal_state_captured=False,
        c0_reference_verified=True,duplicate_output_zips=0,max_official_action_seconds=max(t['official_max_seconds'] for t in timing),
        max_factory_plus_first_seconds=max(t['cold_first_seconds'] for t in timing),max_peak_rss_gib=peak,
        elapsed_seconds_including_preflight=(datetime.fromisoformat(state['finished_utc'])-datetime.fromisoformat(state['resumed_utc'])).total_seconds(),
        monitor_pids_all_exited=True,running_or_recovery_pending=0,active_output_reservations=0,
        all_attempts_final_get_terminal_v1=True,stage_deadlines_preserved=state['stage_deadlines'],
        local_model_ray_runs=0,new_gpu_runs=0,final_submission_zip_offline_verified=False,competition_submission=False,
        campaign_sha256=sha(HERE/'campaign.json'),inherited_primary_completion_sha256=spec['inherited_completion_sha256'],
        inherited_primary_gate_sha256=spec['inherited_primary_gate_sha256'],recovery_report_sha256=sha(a/'job01/recovery_report.json'),
        rows_sha256=sha(HERE/'first_pair_rows.json'),state_sha256=sha(HERE/'state.json'),verification_sha256=sha(HERE/'verification.json'))
    save(HERE/'completion.json',completion)
    print('Extra first pair independently verified:',files,'originals;',raw_bytes,'bytes; remaining 438 unstarted')


if __name__=='__main__':finish()
