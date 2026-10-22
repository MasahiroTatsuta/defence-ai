"""残6戦と継承2戦の全原票・独立検査・終端を結び、完了票を作る。"""
import os
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp


def alive(pid):
    if not pid:return False
    try:os.kill(pid,0);return True
    except ProcessLookupError:return False


def main():
    import launch
    from audit import inventory
    from recover import codes
    state=read(HERE/'state.json');spec=read(HERE/'campaign.json')
    assert state['status']=='complete' and state['verified_matches']==6 and not state['active_attempts'] and not state['errors']
    old=ROOT/'experiments/2026-10-22_r0-detail-first';first=read(old/'completion.json')
    assert sha(old/'completion.json')==spec['first_pair_inheritance']['completion_sha256']
    assert first['status']=='first_pair_api_all_raw_and_exact_neutrality_verified' and first['verified_matches']==2
    for attempt in first['attempts']:
        archive=old/attempt['attempt']/'job01/recovered';inventory(archive)
        assert sha(archive/'inventory.json')==attempt['inventory_sha256']
    item=state['jobs']['remaining'];canonical=HERE/item['accepted_attempt']
    receipt=canonical/'job01/recovery_report.json';report=read(receipt)
    assert sha(receipt)==item['accepted_report_sha256'] and report['observer_neutral'] and report['verified_matches']==6 and report['verified_pairs']==3
    assert sha(report['independent_audit_file'])==report['independent_audit_sha256']
    aggregate=read(report['independent_audit_file']);assert aggregate['status']=='passed' and aggregate['nn_behavior_tolerance']==0 and len(aggregate['reports'])==3
    pairs=[]
    for saved in aggregate['reports']:
        assert sha(saved['file'])==saved['sha256'];value=read(saved['file'])
        assert value['status']=='passed' and value['nn_behavior_tolerance']==0 and value['same_cpu'] and value['returned_rewards_exact']
        pairs.append(value)
    pids=[state['pid'],state.get('caffeinate_pid')];attempts=[];files=size=retained=0
    for name in item['attempts']:
        path=HERE/name;watch=read(path/'watch_state.json');assert watch['status'] in ('complete','failed')
        pids += [watch.get(k) for k in ('pid','sse_pid','response_watch_pid')]
        archive=path/'job01/recovered';inv=inventory(archive)
        metadata=read(archive/'metadata.json');launch.metadata_matches(metadata,read(path/'spec.json'),read(path/'release.json'))
        assert codes(read(archive/'notebook.ipynb'))==codes(read(path/'notebook.ipynb'))
        final=launch.current(path);assert final['status'] in launch.TERMINAL and (path/'job01/post_once.lock').is_file()
        raw_size=sum(pin['bytes'] for pin in inv.values());files+=len(inv);size+=raw_size;retained+=raw_size+(archive/'inventory.json').stat().st_size
        attempts.append(dict(attempt=name,kernel_ref=metadata['ref'],version=1,terminal_status=final['status'],raw_files=len(inv),raw_bytes=raw_size,inventory_sha256=sha(archive/'inventory.json'),canonical=name==item['accepted_attempt']))
    assert not any(alive(pid) for pid in pids),'monitor/controller still alive'
    root=Path(report['run_root']);plan=read(root/'plan.json');metrics=[read(root/card['card_id']/'metrics.json') for card in plan['cards'][2:]]
    official=max(t for m in metrics for times in m['team_action_seconds'].values() for t in times)
    cold=max(team['cold_first_seconds'] for pair in pairs for gate in pair['cold_timing'] for team in gate['teams'].values())
    rss=max(m['peak_rss_bytes'] for m in metrics)/1024**3
    assert official<3 and cold<3 and rss<7.5
    total=spec['budget']['baseline_retained_bytes']+retained;assert total<=spec['budget']['cap_bytes']
    all_pairs=[dict(block_id='mission_01_H4_Red_26110146',diagnostic=first['diagnostic'],original_case_comparison=first['original_case_comparison'],exact_stream_rows=first['exact_stream_rows'])]+[dict(block_id=p['block_id'],diagnostic=p['diagnostic'],original_case_comparison=p['original_case_comparison'],exact_stream_rows=p['exact_stream_rows']) for p in pairs]
    assert [p['block_id'] for p in all_pairs]==[card['block_id'] for card in plan['cards'][::2]]
    completion=dict(status='all_eight_diagnostic_matches_api_raw_and_exact_neutrality_verified',completed_utc=stamp(),
        inherited_matches=2,new_verified_matches=6,verified_matches=8,verified_pairs=4,canonical_match_errors=0,
        canonical_kernel_ref=report['kernel_ref'],version=1,new_raw_files=files,new_raw_bytes=size,
        combined_first_and_remaining_raw_files=first['raw_files']+files,combined_first_and_remaining_raw_bytes=first['raw_bytes']+size,
        new_retained_with_inventories_bytes=retained,all_retained_plus_existing_zips_bytes=total,output_cap_bytes=spec['budget']['cap_bytes'],
        first_pair_completion_sha256=sha(old/'completion.json'),first_pair_completion_path=str((old/'completion.json').relative_to(ROOT)),
        first_pair_reexecuted=False,nn_behavior_tolerance=0,pairs=all_pairs,attempts=attempts,
        max_official_action_seconds=max(official,first['max_official_action_seconds']),
        max_factory_plus_first_seconds=max(cold,first['max_factory_plus_first_seconds']),max_peak_rss_gib=max(rss,first['max_peak_rss_gib']),
        remaining_stage_reuploads=len(attempts)-1,remaining_stage_failed_attempts=sum(a['terminal_status']!='complete' for a in attempts),
        monitor_pids=pids,monitor_pids_all_exited=True,running_or_recovery_pending=0,active_output_reservations=0,
        fixed_deadline_utc=spec['stage_deadline_utc'],prior_completed_stage_deadline_utc=spec['prior_first_stage_deadline_utc'],
        selected_zip_sha256=plan['selected_zip_sha256'],state_sha256=sha(HERE/'state.json'),campaign_sha256=sha(HERE/'campaign.json'),
        recovery_report_sha256=sha(receipt),independent_neutrality_sha256=report['independent_audit_sha256'],
        recovery_report_path=str(receipt.relative_to(ROOT)),performance_samples_added=0,new_training_runs=0,new_gpu_runs=0,
        competition_submission=False,agent_or_weights_changed=False,local_ml_ray_runs=0,cpp_rng_internal_state_captured=False)
    save(HERE/'completion.json',completion)
    print({k:completion[k] for k in ('status','verified_matches','new_raw_files','new_raw_bytes','max_factory_plus_first_seconds','max_peak_rss_gib')})


if __name__=='__main__':main()
