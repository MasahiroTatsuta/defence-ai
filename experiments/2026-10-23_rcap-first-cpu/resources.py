"""検証済み初回4戦の実容量。少数実測で後続予測を引き下げない。"""
from common import HERE,read,save,sha


def main():
    completion=read(HERE/'completion.json');state=read(HERE/'state.json');spec=read(HERE/'campaign.json')
    assert completion['status']=='initial_four_cpu_and_lossless_recording_verified'
    cases=[];jobs=[]
    for job in spec['jobs']:
        report=read(HERE/state['jobs'][job['id']]['accepted_attempt']/'job01/recovery_report.json')
        from pathlib import Path
        root=Path(report['run_root']);receipt=read(root/'compression_receipt.json')
        jobs.append(dict(job_id=job['id'],raw_bytes=report['raw_bytes'],all_raw_with_inventory_bytes=state['jobs'][job['id']]['accepted_raw_bytes'],lease_bytes=job['all_raw_lease_bytes']))
        for card in job['cards']:
            case=root/card['card_id'];streams=[r for r in receipt['rows'] if r['file'].startswith(case.name+'/')]
            metric=read(case/'metrics.json');check=next(r for r in completion['comparison' if job['id']=='comparison_first' else 'neutrality']['checked'] if r['card']==card)
            elapsed,=read(case/'0/validation_results.json')['details'].values()
            cases.append(dict(card=card,case_files_bytes=sum(p.stat().st_size for p in case.rglob('*') if p.is_file()),
                gzip1_bytes=sum(r['original_bytes'] for r in streams),gzip9_bytes=sum(r['gzip9_bytes'] for r in streams),
                uncompressed_bytes=sum(r['uncompressed']['bytes'] for r in streams),uncompressed_rows=sum(r['uncompressed']['rows'] for r in streams),
                validator_elapsed_seconds=elapsed['finishedTime'],parent_process_wall_seconds=None,
                max_official_action_seconds=max(t for times in metric['team_action_seconds'].values() for t in times),
                max_factory_plus_first_seconds=max(t['cold_first_seconds'] for t in check['cold']['teams'].values()),
                peak_rss_gib=metric['peak_rss_bytes']/2**30,nn_calls=check['nn_calls']))
    left,right=cases[2:];delta=right['validator_elapsed_seconds']-left['validator_elapsed_seconds']
    assert all(j['all_raw_with_inventory_bytes']<=j['lease_bytes'] for j in jobs)
    assert completion['retained_plus_all_future_and_retry_reserved_bytes']<=spec['budget']['cap_bytes']
    save(HERE/'resources.json',dict(status='first_four_native_resources_verified_not_full_520_release',completion_sha256=sha(HERE/'completion.json'),jobs=jobs,cases=cases,
        gzip_stream_total_before_bytes=completion['compression_before_bytes'],gzip_stream_total_after_bytes=completion['compression_after_bytes'],
        gzip_stream_reduction_fraction=1-completion['compression_after_bytes']/completion['compression_before_bytes'],
        detailed_logging_validator_extra_seconds=delta,detailed_logging_validator_extra_fraction=delta/left['validator_elapsed_seconds'],
        behavior_exact_despite_elapsed_difference=True,all_retained_bytes=completion['all_retained_plus_existing_and_new_candidate_zips_bytes'],
        all_retained_plus_future_and_retry_bytes=completion['retained_plus_all_future_and_retry_reserved_bytes'],budget=spec['budget'],
        original_520_forecast_bytes_unchanged=spec['budget']['performance_future_forecast_bytes'],
        sampled_opponent='B26',sampled_color='Red',sampled_seeds=[26400000],
        unknown_other_opponent_color_and_future_trajectory_resources=True,remaining_ten_and_performance_started=False))
    print('4 cases and both all-raw leases verified; future forecast unchanged')


if __name__=='__main__':main()
