"""初回4戦の全回収・実ZIP・中立性・圧縮・監視終了を結ぶ完了票。"""
import gzip
import json
import os
from datetime import datetime
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp


def alive(pid):
    if not pid:return False
    try:os.kill(pid,0);return True
    except ProcessLookupError:return False


def rows(path):
    with gzip.open(path,'rt') as source:
        for line in source:yield json.loads(line)


def main():
    import launch
    from audit import inventory
    from recover import codes
    state=read(HERE/'state.json');spec=read(HERE/'campaign.json');package=read(HERE/'package.json')
    assert state['status']=='complete' and state['verified_matches']==4 and not state['active_attempts'] and not state['errors']
    pids=[state['pid'],state.get('caffeinate_pid')];files=size=retained=0;attempts=[];canonical={};metrics=[];compressed=[]
    for job in spec['jobs']:
        item=state['jobs'][job['id']];a=HERE/item['accepted_attempt'];report_file=a/'job01/recovery_report.json';report=read(report_file)
        assert sha(report_file)==item['accepted_report_sha256'] and report['verified_matches']==2 and report['all_uncompressed_streams_exact']
        assert sha(report['independent_audit_file'])==report['independent_audit_sha256'];check=read(report['independent_audit_file']);assert check['status']=='passed'
        canonical[job['id']]=dict(attempt=a,report=report,check=check)
        root=Path(report['run_root']);compressed.append(read(root/'compression_receipt.json'))
        for card in job['cards']:metrics.append(read(root/card['card_id']/'metrics.json'))
        for name in item['attempts']:
            path=HERE/name;watch=read(path/'watch_state.json');assert watch['status'] in ('complete','failed')
            pids += [watch.get(k) for k in ('pid','sse_pid','response_watch_pid')]
            archive=path/'job01/recovered';inv=inventory(archive)
            metadata=read(archive/'metadata.json');launch.metadata_matches(metadata,read(path/'spec.json'),read(path/'release.json'))
            assert codes(read(archive/'notebook.ipynb'))==codes(read(path/'notebook.ipynb'))
            terminal=launch.current(path);assert terminal['status'] in launch.TERMINAL and (path/'job01/post_once.lock').is_file()
            raw_size=sum(v['bytes'] for v in inv.values());files+=len(inv);size+=raw_size;retained+=raw_size+(archive/'inventory.json').stat().st_size
            attempts.append(dict(job_id=job['id'],attempt=name,kernel_ref=metadata['ref'],version=1,terminal_status=terminal['status'],raw_files=len(inv),raw_bytes=raw_size,inventory_sha256=sha(archive/'inventory.json'),canonical=name==item['accepted_attempt']))
    assert not any(alive(pid) for pid in pids),'monitor still alive'
    first=canonical['comparison_first'];neutral=canonical['neutrality'];assert first['report']['same_cpu_comparison_verified'] and neutral['report']['observer_neutral']
    assert neutral['check']['nn_behavior_tolerance']==0 and neutral['check']['returned_rewards_exact']
    release=read(neutral['attempt']/'release.json');assert release['gates']['1']['kernel_ref']==first['report']['kernel_ref'] and release['gates']['1']['receipt_sha256']==first['report']['receipt_sha256']
    source=ROOT/package['path'];desktop=Path(package['desktop_path']);assert sha(source)==sha(desktop)==package['zip_sha256']
    ready=read(ROOT/'experiments/2026-10-22_r0-detail-rest/zip_readiness.json')['package']
    ready_source=ROOT/'submissions/learnerr0_e30_20261023_ready.zip'
    assert sha(ready_source)==sha(Path.home()/'Desktop'/ready_source.name)==ready['zip_sha256']
    official=max(t for m in metrics for times in m['team_action_seconds'].values() for t in times)
    cold=max(v['cold_first_seconds'] for c in canonical.values() for m in c['check']['checked'] for v in m['cold']['teams'].values())
    rss=max(m['peak_rss_bytes'] for m in metrics)/1024**3
    assert official<3 and cold<3 and rss<7.5
    # range subgate、実指令、実Shotを区別して発現を報告する。
    root=Path(neutral['report']['run_root']);card=spec['jobs'][1]['cards'][1];detail=root/card['card_id']
    requests={};selected=gate_passes=0
    for row in rows(detail/'decisions.jsonl.gz'):
        if row['kind']!='mission_decision' or int(row['original_action'][0]['shotThreshold'])!=5:continue
        selected+=1
        if row['gates'].get('range_ok') is True and .5<row['gates']['r_norm']<=1.0:
            gate_passes+=1
            if row['native_fire_flag']:requests[row['time'],row['asset']]=row
    actual=[link for link in neutral['check']['diagnostic']['shot_command_links'] if (link['command_time'],link['shooter']) in requests]
    total=spec['budget']['baseline_retained_bytes']+spec['budget']['new_zip_bytes']+retained
    assert total<=spec['budget']['cap_bytes']
    future_total=total+spec['budget']['future_reserved_bytes']+spec['budget']['retry_reserved_bytes']
    assert future_total<=spec['budget']['cap_bytes']
    controller_elapsed=(datetime.fromisoformat(state['finished_utc'])-datetime.fromisoformat(state['started_utc'])).total_seconds()
    receipt=dict(status='initial_four_cpu_and_lossless_recording_verified',completed_utc=stamp(),verified_matches=4,canonical_match_errors=0,
        diagnostic_matches_of_planned_fourteen=4,remaining_ten_started=False,performance_520_started=False,performance_samples_added=0,
        package=package,actual_candidate_zip_native_local_desktop_equal=True,same_cpu_initial_physical_and_rng_verified=True,
        same_policy_normal_detail_exact=True,nn_behavior_tolerance=0,actual_materialized_config_and_37_logits_512_hidden_verified=True,
        comparison=first['check'],neutrality=neutral['check'],
        selected_last_index=selected,expanded_range_subgate_passes=gate_passes,expanded_range_fire_requests=len(requests),expanded_range_actual_shots=len(actual),
        expanded_range_commands=[dict(time=t,shooter=a,r_norm=r['gates']['r_norm'],target_id=r['native_target_id']) for (t,a),r in sorted(requests.items())],
        expanded_range_actual_shot_links=actual,
        effect_command_activation_verified=bool(requests),effect_actual_shot_verified=bool(actual),
        native_effect_flag_scope='native effect_activation_verified records range subgate; final command and actual Shot counts are separate',
        compression_before_bytes=sum(v['before_bytes'] for v in compressed),compression_after_bytes=sum(v['after_bytes'] for v in compressed),
        compressed_stream_count=sum(len(v['rows']) for v in compressed),all_uncompressed_bytes_and_rows_exact=True,compression_tolerance=0,old_recovered_originals_modified=False,
        raw_files=files,raw_bytes=size,retained_with_inventories_bytes=retained,all_retained_plus_existing_and_new_candidate_zips_bytes=total,output_cap_bytes=spec['budget']['cap_bytes'],
        retained_plus_all_future_and_retry_reserved_bytes=future_total,all_future_reservations_fit=True,
        future_520_forecast_still_old_condition_maxima_times_1p5=True,all_opponents_and_colors_resources_measured_for_Rcap=False,
        max_official_action_seconds=official,max_factory_plus_first_seconds=cold,max_peak_rss_gib=rss,
        measured_elapsed_seconds=[dict(card_id=m['card']['card_id'],validation_finished_time=next(iter(read(Path(canonical[m['card']['job_id']]['report']['run_root'])/m['card']['card_id']/'0/validation_results.json')['details'].values()))['finishedTime'],scope='validator elapsed; parent process end-to-end per-match time not separately recorded') for m in metrics],
        attempts=attempts,reuploads=sum(len(state['jobs'][j['id']]['attempts'])-1 for j in spec['jobs']),failed_attempts=sum(a['terminal_status']!='complete' for a in attempts),
        monitor_pids=pids,monitor_pids_all_exited=True,running_or_recovery_pending=0,active_output_reservations=0,
        fixed_deadline_utc=spec['stage_deadline_utc'],state_sha256=sha(HERE/'state.json'),campaign_sha256=sha(HERE/'campaign.json'),
        controller_started_utc=state['started_utc'],controller_finished_utc=state['finished_utc'],controller_elapsed_seconds=controller_elapsed,
        current_ready_zip_unchanged=True,ready_zip_sha256=ready['zip_sha256'],
        candidate_adopted=False,final_seven_zip_matches_done_for_Rcap=False,red_only_one_seed_diagnostic=True,performance_improvement_claimed=False,
        competition_submission=False,new_training_runs=0,new_gpu_runs=0,local_ml_ray_runs=0,cpp_rng_internal_state_captured=False,
        known_environment_metadata_dependency_conflicts_preserved=2)
    save(HERE/'completion.json',receipt)
    print({k:receipt[k] for k in ('status','verified_matches','raw_files','raw_bytes','max_factory_plus_first_seconds','max_peak_rss_gib','expanded_range_fire_requests','expanded_range_actual_shots')})


if __name__=='__main__':main()
