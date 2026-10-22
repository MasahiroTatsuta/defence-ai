"""終了・全原本・独立検査・監視終了を確認して初回2戦の完了票を作る。"""
import os
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp


def alive(pid):
    if not pid:return False
    try:os.kill(pid,0);return True
    except ProcessLookupError:return False


def main():
    from audit import inventory
    from recover import codes
    import launch
    state=read(HERE/'state.json');spec=read(HERE/'campaign.json')
    assert state['status']=='complete' and state['verified_matches']==2 and not state['active_attempts'] and not state['errors']
    item=state['jobs']['first_pair'];canonical=HERE/item['accepted_attempt']
    proof=canonical/'job01/recovery_report.json';report=read(proof)
    assert sha(proof)==item['accepted_report_sha256'] and report['observer_neutral'] and report['verified_pairs']==1
    neutral=read(report['independent_audit_file']);assert sha(report['independent_audit_file'])==report['independent_audit_sha256']
    assert neutral['status']=='passed' and neutral['nn_behavior_tolerance']==0
    monitors=[state['pid'],state.get('caffeinate_pid')];raw_files=raw_bytes=retained=0;attempts=[];failed_full=0
    for name in item['attempts']:
        path=HERE/name;watch=read(path/'watch_state.json');assert watch['status'] in ('failed','complete')
        monitors += [watch.get(k) for k in ('pid','sse_pid','response_watch_pid')]
        archive=path/'job01/recovered';inv=inventory(archive)
        meta=read(archive/'metadata.json');attempt_spec=read(path/'spec.json')
        launch.metadata_matches(meta,attempt_spec,read(path/'release.json'))
        assert codes(read(archive/'notebook.ipynb'))==codes(read(path/'notebook.ipynb'))
        final=launch.current(path);assert final['status'] in launch.TERMINAL
        assert (path/'job01/post_once.lock').is_file()
        size=sum(v['bytes'] for v in inv.values());raw_files+=len(inv);raw_bytes+=size;retained+=size+(archive/'inventory.json').stat().st_size
        if name!=item['accepted_attempt']:
            failed_full+=len(list((archive/'files').rglob('validation_results.json')))
        attempts.append(dict(attempt=name,kernel_ref=meta['ref'],version=1,terminal_status=final['status'],raw_files=len(inv),raw_bytes=size,inventory_sha256=sha(archive/'inventory.json'),canonical=name==item['accepted_attempt']))
    assert not any(alive(pid) for pid in monitors),'monitor/controller still alive'
    root=Path(report['run_root']);plan=read(root/'plan.json')
    metrics=[read(root/c['card_id']/'metrics.json') for c in plan['cards'][:2]]
    official=max(t for m in metrics for times in m['team_action_seconds'].values() for t in times)
    cold=max(team['cold_first_seconds'] for gate in neutral['cold_timing'] for team in gate['teams'].values())
    rss=max(m['peak_rss_bytes'] for m in metrics)/1024**3
    assert official<3 and cold<3 and rss<7.5
    # 実行中に別途回収した公開原票も保持容量へ含める。
    public=ROOT/'experiments/2026-10-22_public-r0-candidate-recovery'
    public_sources=read(public/'summary.json')['sources']
    for source in public_sources:
        assert sha(public/source['saved'])==source['sha256']
    new_public_bytes=sum((public/source['saved']).stat().st_size for source in public_sources)
    total=spec['budget']['baseline_retained_bytes']+retained+new_public_bytes
    assert total<=spec['budget']['cap_bytes']
    completion=dict(status='first_pair_api_all_raw_and_exact_neutrality_verified',completed_utc=stamp(),
        canonical_kernel_ref=report['kernel_ref'],version=1,verified_matches=2,verified_pairs=1,
        verified_of_planned_eight=2,remaining_six_started=False,seed=26110146,opponent='H4',color='Red',
        raw_files=raw_files,raw_bytes=raw_bytes,retained_with_inventories_bytes=retained,
        concurrently_recovered_public_raw_bytes=new_public_bytes,
        all_retained_plus_existing_zips_bytes=total,output_cap_bytes=spec['budget']['cap_bytes'],
        failed_recording_attempts=sum(a['terminal_status']!='complete' for a in attempts),
        failed_attempt_validation_completions_not_reused=failed_full,reuploads=len(attempts)-1,
        canonical_match_errors=0,nn_behavior_tolerance=0,exact_stream_rows=neutral['exact_stream_rows'],
        diagnostic=neutral['diagnostic'],original_case_comparison=neutral['original_case_comparison'],
        max_official_action_seconds=official,max_factory_plus_first_seconds=cold,max_peak_rss_gib=rss,
        monitor_pids=monitors,monitor_pids_all_exited=True,running_or_recovery_pending=0,active_output_reservations=0,
        elapsed_since_first_controller_seconds=(__import__('datetime').datetime.fromisoformat(state['finished_utc'])-__import__('datetime').datetime.fromisoformat(state['started_utc'])).total_seconds(),
        fixed_deadline_utc=spec['stage_deadline_utc'],attempts=attempts,
        selected_zip_sha256=plan['selected_zip_sha256'],
        state_sha256=sha(HERE/'state.json'),campaign_sha256=sha(HERE/'campaign.json'),
        recovery_report_sha256=sha(proof),independent_neutrality_sha256=report['independent_audit_sha256'],
        recovery_report_path=str(proof.relative_to(ROOT)),
        cpp_rng_internal_state_captured=False,performance_samples_added=0,new_training_runs=0,
        competition_submission=False,agent_or_weights_changed=False,local_ml_ray_runs=0)
    save(HERE/'completion.json',completion)
    print({k:completion[k] for k in ('status','raw_files','raw_bytes','max_official_action_seconds','max_factory_plus_first_seconds','max_peak_rss_gib','reuploads')})


if __name__=='__main__':main()
