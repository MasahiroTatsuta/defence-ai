"""4診断の全回収・中立性・実ZIP・監視終了を最終確定する。"""
import os
from datetime import datetime
from pathlib import Path
from common import HERE, ROOT, read, save, sha, stamp


def alive(pid):
    if not pid:return False
    try:os.kill(pid,0);return True
    except ProcessLookupError:return False


def main():
    import launch
    from audit import inventory
    state=read(HERE/'state.json');spec=read(HERE/'campaign.json');package=read(HERE/'package.json')
    assert state['status']=='complete' and state['verified_matches']==4 and not state['active_attempts'] and not state['errors']
    pids=[state['pid'],state.get('caffeinate_pid')];attempts=[];checks={};raw_files=raw_bytes=retained=0;metrics=[]
    compressed=[]
    for job in spec['jobs']:
        item=state['jobs'][job['id']];attempt=HERE/item['accepted_attempt']
        report=read(attempt/'job01/recovery_report.json')
        assert sha(attempt/'job01/recovery_report.json')==item['accepted_report_sha256']
        assert report['status']=='api_and_all_files_verified' and report['all_uncompressed_streams_exact']
        check=read(report['independent_audit_file']);assert sha(report['independent_audit_file'])==report['independent_audit_sha256']
        checks[job['id']]=check;root=Path(report['run_root']);compressed.append(read(root/'compression_receipt.json'))
        for card in job['cards']:metrics.append(read(root/card['card_id']/'metrics.json'))
        for name in item['attempts']:
            a=HERE/name;w=read(a/'watch_state.json');assert w['status'] in ('complete','failed')
            pids.extend(w.get(k) for k in ('pid','sse_pid','response_watch_pid'))
            inv=inventory(a/'job01/recovered');size=sum(v['bytes'] for v in inv.values())
            raw_files+=len(inv);raw_bytes+=size;retained+=size+(a/'job01/recovered/inventory.json').stat().st_size
            status=launch.current(a);assert status['status'] in launch.TERMINAL
            attempts.append(dict(attempt=name,job_id=job['id'],kernel_ref=read(a/'job01/recovered/metadata.json')['ref'],
                                 terminal_status=status['status'],raw_files=len(inv),raw_bytes=size,canonical=name==item['accepted_attempt'],
                                 inventory_sha256=sha(a/'job01/recovered/inventory.json')))
    assert not any(alive(p) for p in pids)
    neutral=checks['neutrality'];assert neutral['status']=='passed' and neutral['nn_behavior_tolerance']==0 and neutral['returned_rewards_exact']
    assert neutral['actual_deterministic_policy_verified'] and checks['comparison_first']['config_differences']==[]
    assert sha(ROOT/package['path'])==sha(package['desktop_path'])==package['zip_sha256']
    assert sha(ROOT/'submissions/learnerr0_e30_20261024_ready.zip')==package['source_zip_sha256']
    cold=max(v['cold_first_seconds'] for c in checks.values() for m in c['checked'] for v in m['cold']['teams'].values())
    official=max(t for m in metrics for times in m['team_action_seconds'].values() for t in times)
    rss=max(m['peak_rss_bytes'] for m in metrics)/1024**3
    assert max(cold,official)<3 and rss<7.5
    budget=spec['budget'];actual=budget['baseline_retained_bytes']+budget['new_zip_bytes']+retained
    assert actual<budget['cap_bytes']
    result=dict(status='D1_initial_four_cpu_and_recording_neutrality_verified',completed_utc=stamp(),verified_matches=4,
                canonical_match_errors=0,comparison=checks['comparison_first'],neutrality=neutral,package=package,
                same_cpu_initial_physical_and_public_rng_verified=True,actual_policy_modes_verified=True,
                all_manager_factory_configs_unchanged=True,raw_files=raw_files,raw_bytes=raw_bytes,attempts=attempts,
                retained_with_inventories_bytes=retained,retained_including_prior_and_candidate_bytes=actual,
                cap_bytes=budget['cap_bytes'],performance_520_forecast_reserved_not_released_bytes=budget['future_reserved_bytes'],
                remaining_full_opponent_resource_diagnostics_not_yet_budgeted=True,
                compression_before_bytes=sum(x['before_bytes'] for x in compressed),compression_after_bytes=sum(x['after_bytes'] for x in compressed),
                all_uncompressed_bytes_rows_sha_exact=True,old_originals_modified=False,
                max_factory_plus_first_seconds=cold,max_official_action_seconds=official,max_peak_rss_gib=rss,
                monitor_pids=pids,all_monitor_pids_exited=True,running_or_recovery_pending=0,active_output_reservations=0,
                controller_elapsed_seconds=(datetime.fromisoformat(state['finished_utc'])-datetime.fromisoformat(state['started_utc'])).total_seconds(),
                fixed_deadline_utc=spec['stage_deadline_utc'],state_sha256=sha(HERE/'state.json'),campaign_sha256=sha(HERE/'campaign.json'),
                reuploads=sum(len(j['attempts'])-1 for j in state['jobs'].values()),failed_attempts=sum(x['terminal_status']!='complete' for x in attempts),
                diagnostic_one_seed_red_only=True,performance_samples_added=0,performance_improvement_claimed=False,candidate_adopted=False,
                candidate_final_zip_validation_done=False,current_ready_zip_unchanged=True,competition_submission=False,
                new_training_runs=0,new_gpu_runs=0,local_ml_ray_runs=0,cpp_rng_internal_state_captured=False)
    save(HERE/'completion.json',result)
    print({k:result[k] for k in ('status','verified_matches','raw_files','raw_bytes','max_factory_plus_first_seconds','max_peak_rss_gib')})


if __name__=='__main__':main()
