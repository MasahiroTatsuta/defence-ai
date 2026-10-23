"""新10戦＋継承4戦を全原票・実設定・資源・監視終了へ結ぶ。"""
import os
from datetime import datetime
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
    state=read(HERE/'state.json');spec=read(HERE/'campaign.json');inherited=read(HERE/'inherited_gate.json')
    old=ROOT/'experiments/2026-10-23_rcap-first-cpu';prior=read(old/'completion.json')
    assert inherited['completion_sha256']==sha(old/'completion.json') and inherited['status']=='passed'
    assert state['status']=='complete' and state['verified_matches']==10 and not state['active_attempts'] and not state['errors']
    pids=[state['pid'],state.get('caffeinate_pid')];cases=[];comparisons=[];attempts=[];raw_files=raw_bytes=retained=0
    for marker in (HERE/'runs').glob('*/preflight_only_preserved.json'):
        assert not (marker.parent/'job01/post_once.lock').exists()
        abandoned=read(marker)['old_state'];pids += [abandoned.get('pid'),abandoned.get('caffeinate_pid')]
    before=after=streams=0
    for job in spec['jobs']:
        item=state['jobs'][job['id']];a=HERE/item['accepted_attempt'];f=a/'job01/recovery_report.json';report=read(f)
        assert sha(f)==item['accepted_report_sha256'] and report['verified_matches']==2 and report['same_cpu_comparison_verified'] and report['all_uncompressed_streams_exact']
        assert sha(report['independent_audit_file'])==report['independent_audit_sha256']
        check=read(report['independent_audit_file']);assert check['status']=='passed' and check['initial_physical_exact'] and check['initial_public_rng_exact']
        assert check['focal_color']==job['cards'][0]['color'] and check['performance_samples_added']==0
        root=Path(report['run_root']);receipt=read(root/'compression_receipt.json');before+=receipt['before_bytes'];after+=receipt['after_bytes'];streams+=len(receipt['rows'])
        assert read(root.parent/'inherited_api_gates.json')==spec['inherited_input_gates']
        comparisons.append(dict(job_id=job['id'],seed=job['cards'][0]['seed'],color=check['focal_color'],execution_order=[c['variant'] for c in job['cards']],
            focal_scores=check['focal_scores'],equal_common_prefix_rows=check['equal_common_prefix_rows'],first_common_difference=check['first_common_difference'],source_factor_only=check['source_policy_factor_only']))
        for card in job['cards']:
            dest=root/card['card_id'];metric=read(dest/'metrics.json');checked=next(c for c in check['checked'] if c['card']==card)
            data=read(dest/'0/validation_results.json');result,=data['details'].values();rows=[r for r in receipt['rows'] if r['file'].startswith(card['card_id']+'/')]
            assert not result['error'] and read(dest/'parent_wall.json')['post_match_only']
            cases.append(dict(card=card,case_files_bytes=sum(p.stat().st_size for p in dest.rglob('*') if p.is_file()),gzip1_bytes=sum(r['original_bytes'] for r in rows),
                gzip9_bytes=sum(r['gzip9_bytes'] for r in rows),uncompressed_bytes=sum(r['uncompressed']['bytes'] for r in rows),uncompressed_rows=sum(r['uncompressed']['rows'] for r in rows),
                parent_process_wall_seconds=read(dest/'parent_wall.json')['seconds'],validator_elapsed_seconds=result['finishedTime'],
                max_official_action_seconds=max(t for times in metric['team_action_seconds'].values() for t in times),
                max_factory_plus_first_seconds=max(v['cold_first_seconds'] for v in checked['cold']['teams'].values()),peak_rss_gib=metric['peak_rss_bytes']/2**30,nn_calls=checked['nn_calls']))
        for name in item['attempts']:
            attempt=HERE/name;watch=read(attempt/'watch_state.json');assert watch['status'] in ('complete','failed')
            pids += [watch.get(k) for k in ['pid','sse_pid','response_watch_pid']]
            arc=attempt/'job01/recovered';inv=inventory(arc);size=sum(v['bytes'] for v in inv.values());raw_files+=len(inv);raw_bytes+=size;retained+=size+(arc/'inventory.json').stat().st_size
            launch.metadata_matches(read(arc/'metadata.json'),read(attempt/'spec.json'),read(attempt/'release.json'))
            assert codes(read(arc/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb')) and (attempt/'job01/post_once.lock').exists()
            status=launch.current(attempt);assert status['status'] in launch.TERMINAL
            attempts.append(dict(job_id=job['id'],attempt=name,kernel_ref=read(arc/'metadata.json')['ref'],terminal=status['status'],raw_files=len(inv),raw_bytes=size,inventory_sha256=sha(arc/'inventory.json'),canonical=name==item['accepted_attempt']))
    assert not any(alive(pid) for pid in pids),'monitor not exited'
    assert len(cases)==len({v['card']['card_id'] for v in cases})==10
    assert {(v['seed'],v['color']) for v in comparisons}=={(26400000,'Blue'),(26400001,'Red'),(26400001,'Blue'),(26400002,'Red'),(26400002,'Blue')}
    total=spec['budget']['baseline_retained_bytes']+retained
    reserved=total+spec['budget']['future_reserved_bytes']+spec['budget']['retry_reserved_bytes']
    assert reserved<=spec['budget']['cap_bytes']
    package=read(HERE/'package.json');assert sha(ROOT/package['path'])==sha(package['desktop_path'])==package['zip_sha256']
    ready=ROOT/'submissions/learnerr0_e30_20261023_ready.zip';assert sha(ready)==sha(Path.home()/'Desktop'/ready.name)==prior['ready_zip_sha256']
    max_official=max([prior['max_official_action_seconds']]+[c['max_official_action_seconds'] for c in cases])
    max_cold=max([prior['max_factory_plus_first_seconds']]+[c['max_factory_plus_first_seconds'] for c in cases])
    max_rss=max([prior['max_peak_rss_gib']]+[c['peak_rss_gib'] for c in cases]);assert max_official<3 and max_cold<3 and max_rss<7.5
    elapsed=(datetime.fromisoformat(state['finished_utc'])-datetime.fromisoformat(state['started_utc'])).total_seconds()
    save(HERE/'completion.json',dict(status='all_fourteen_range_diagnostics_verified',completed_utc=stamp(),new_verified_matches=10,inherited_verified_matches=4,total_verified_matches=14,
        canonical_match_errors=0,performance_samples_added=0,performance_520_started=False,candidate_adopted=False,final_Rcap_zip_seven_done=False,
        same_cpu_pairs_verified=6,initial_same_policy_neutrality_pair_verified=True,neutrality_tolerance=0,inherited_gate_sha256=sha(HERE/'inherited_gate.json'),
        candidate_zip_sha256=package['zip_sha256'],candidate_local_desktop_equal=True,current_ready_unchanged=True,ready_zip_sha256=sha(ready),
        new_raw_files=raw_files,new_raw_bytes=raw_bytes,new_retained_with_inventories_bytes=retained,combined_diagnostic_raw_files=prior['raw_files']+raw_files,combined_diagnostic_raw_bytes=prior['raw_bytes']+raw_bytes,
        all_retained_bytes=total,all_retained_plus_unchanged_future_and_retry_bytes=reserved,cap_bytes=spec['budget']['cap_bytes'],
        new_compression_before_bytes=before,new_compression_after_bytes=after,new_compressed_stream_count=streams,all_uncompressed_bytes_rows_sha_exact=True,old_originals_modified=False,
        max_official_action_seconds=max_official,max_factory_plus_first_seconds=max_cold,max_peak_rss_gib=max_rss,
        cases=cases,comparisons=comparisons,attempts=attempts,reuploads=sum(len(v['attempts'])-1 for v in state['jobs'].values()),failed_posted_attempts=sum(v['terminal']!='complete' for v in attempts),
        preflight_only_preserved=[str(p.parent.relative_to(HERE)) for p in (HERE/'runs').glob('*/preflight_only_preserved.json')],
        controller_elapsed_seconds=elapsed,fixed_deadline_utc=spec['stage_deadline_utc'],state_sha256=sha(HERE/'state.json'),
        monitor_pids=pids,all_monitor_pids_exited=True,running_or_recovery_pending=0,active_reservations=0,
        B26_both_colors_three_seeds=True,other_opponents_Rcap_resources_measured=False,cpp_rng_captured=False,
        known_environment_metadata_conflicts_preserved=2,local_ml_ray_runs=0,new_gpu_runs=0,new_training_runs=0,competition_submission=False))
    print(dict(status='all_fourteen_range_diagnostics_verified',new_matches=10,total=14,raw_files=raw_files,raw_bytes=raw_bytes,max_cold_seconds=max_cold,max_rss_gib=max_rss))


if __name__=='__main__':main()
