"""全監視終了後、API・原票・固定2カードを独立再照合して完了票を書く。"""
import os
from common import HERE,ROOT,read,save,sha,stamp
import launch
from gates import normalize


def alive(pid):
    if not pid:return False
    try:os.kill(pid,0);return True
    except ProcessLookupError:return False


def finish():
    spec=launch.frozen();state=read(HERE/'state.json')
    assert state['status']=='initial_pair_verified_remaining_held' and state['verified_matches']==2
    assert not state['active_attempts'] and not state['errors'] and not state['performance_gate_evaluated']
    assert state['unstarted_matches']==838 and state['active_output_reservations']==0
    for job in spec['jobs'][1:]:assert not state['jobs'][job['id']]['attempts']
    job=spec['jobs'][0];item=state['jobs'][job['id']]
    attempt=HERE/item['accepted_attempt'];receipt=read(attempt/'job01/recovery_report.json')
    assert sha(attempt/'job01/recovery_report.json')==item['accepted_report_sha256']
    assert receipt['verified_matches']==2 and receipt['performance_samples_added']==2
    rows=normalize(attempt,job)
    assert len(rows)==2 and {r['variant'] for r in rows}=={'C0','R0'}
    assert {r['seed'] for r in rows}=={26110140} and {r['opponent'] for r in rows}=={'H4'}
    assert {r['color'] for r in rows}=={'Red'}
    files=raw_bytes=retained=0;attempts=[];pids=[state['pid'],state.get('caffeinate_pid')]
    for name in item['attempts']:
        a=HERE/name;watch=read(a/'watch_state.json')
        assert watch['status'] in ('complete','failed') and not watch['active_session']
        assert launch.current(a)['status'] in launch.TERMINAL
        archive=a/'job01/recovered';inventory=read(archive/'inventory.json')
        for relative,pin in inventory.items():
            path=(archive/relative).resolve()
            assert path.is_relative_to(archive.resolve())
            assert sha(path)==pin['sha256'] and path.stat().st_size==pin['bytes']
        size=sum(v['bytes'] for v in inventory.values())
        files+=len(inventory);raw_bytes+=size;retained+=size+(archive/'inventory.json').stat().st_size
        pids.extend(watch.get(k) for k in ('pid','sse_pid','response_watch_pid'))
        attempts.append(dict(path=name,slug=read(a/'job01/execution.json')['slug'],status=watch['status'],
            raw_files=len(inventory),raw_bytes=size,inventory_sha256=sha(archive/'inventory.json')))
    assert not [p for p in pids if alive(p)], 'wait for all monitor exits before completion'
    archive=attempt/'job01/recovered';native,=(archive/'files').iterdir()
    block=read(native/'run/block_001.json')
    assert block['same_cpu'] and block['initial_state_rng_equal'] and not block['cpp_rng_internal_state_captured']
    assert not list(native.rglob('*.zip')) and receipt['c0_reference_verified']
    timing=[t for group in receipt['timing'] for t in group['teams'].values()]
    peak=max(read(native/'run/matches'/r['card_id']/'metrics.json')['peak_rss_bytes'] for r in rows)/1024**3
    from datetime import datetime
    elapsed=(datetime.fromisoformat(state['finished_utc'])-datetime.fromisoformat(state['started_utc'])).total_seconds()
    save(HERE/'first_pair_rows.json',rows)
    completion=dict(status='first_pair_api_all_raw_and_independent_audit_passed',completed_utc=stamp(),
        verified_confirmation_cards=2,unstarted_cards=838,performance_gate_evaluated=False,R0_adopted=False,
        accepted_attempt=item['accepted_attempt'],attempts=attempts,reuploads=len(attempts)-1,
        raw_files=files,raw_bytes=raw_bytes,retained_with_inventories_bytes=retained,
        baseline_raw_and_existing_zips_bytes=spec['resource']['baseline_bytes']+spec['resource']['artifact_zip_bytes'],
        same_cpu_initial_physics_public_rng_verified=True,cpp_rng_internal_state_captured=False,
        c0_reference_verified=True,duplicate_output_zips=0,
        max_official_action_seconds=max(t['official_max_seconds'] for t in timing),
        max_factory_plus_first_seconds=max(t['cold_first_seconds'] for t in timing),max_peak_rss_gib=peak,
        elapsed_seconds_including_preflight=elapsed,monitor_pids_all_exited=True,running_or_recovery_pending=0,
        all_attempts_final_get_terminal_v1=True,local_model_ray_runs=0,new_gpu_runs=0,
        final_submission_zip_offline_verified=False,competition_submission=False,
        campaign_sha256=sha(HERE/'campaign.json'),design_manifest_sha256=spec['design_manifest_sha256'],
        recovery_report_sha256=sha(attempt/'job01/recovery_report.json'),rows_sha256=sha(HERE/'first_pair_rows.json'),
        state_sha256=sha(HERE/'state.json'),verification_sha256=sha(HERE/'verification.json'))
    save(HERE/'completion.json',completion)
    print('first pair independently verified:',files,'originals;',raw_bytes,'bytes; remaining 838 unstarted')


if __name__=='__main__':finish()
