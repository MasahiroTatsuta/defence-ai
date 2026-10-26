"""探索の実行済み全原票を確定。未開始段階を成功へ加算しない。"""
import os,sys
from datetime import datetime
from pathlib import Path
from common import HERE,read,save,sha,stamp
from resources import artifact_bytes


def alive(pid):
    if not pid:return False
    try:os.kill(pid,0);return True
    except ProcessLookupError:return False


def main():
    import launch
    from audit import inventory
    from recover import codes
    state=read(HERE/'state.json');spec=read(HERE/'campaign.json');assert state['status'] in ('exploration_passed','confirmation_passed','stopped_at_gate') and not state['active_attempts'] and not state['errors']
    pids=[state.get('pid'),state.get('caffeinate_pid')];rows=[];attempts=[];files=size=0;timings=[];rss=[];before=after=streams=0
    for failure in (HERE/'controller_failures').glob('*/state.json'):
        prior=read(failure);pids += [prior.get('pid'),prior.get('caffeinate_pid')]
    accepted=[]
    for job in spec['jobs']:
        item=state['jobs'][job['id']]
        if item.get('accepted_attempt'):
            a=HERE/item['accepted_attempt'];f=a/'job01/recovery_report.json';r=read(f)
            assert sha(f)==item['accepted_report_sha256'] and r['verified_matches']==len(job['cards']) and r['all_uncompressed_streams_exact']
            assert sha(r['independent_audit_file'])==r['independent_audit_sha256'] and sha(r['verified_rows_file'])==r['verified_rows_sha256']
            check=read(r['independent_audit_file']);assert check['status']=='passed' and check['verified_matches']==len(job['cards'])
            rows += read(r['verified_rows_file']);accepted.append(dict(job_id=job['id'],attempt=item['accepted_attempt'],verified_matches=r['verified_matches'],report_sha256=sha(f)))
            root=Path(r['run_root']);compression=read(root/'compression_receipt.json');before+=compression['before_bytes'];after+=compression['after_bytes'];streams+=len(compression['rows'])
            for pair in check['pairs']:
                assert pair['status']=='passed' and pair['initial_physical_exact'] and pair['initial_public_rng_exact'] and pair['source_policy_factor_only']
                for case in pair['checked']:
                    timings += [v['cold_first_seconds'] for v in case['cold']['teams'].values()]
                    rss.append(read(root/case['card']['card_id']/'metrics.json')['peak_rss_bytes']/2**30)
        for name in item['attempts']:
            a=HERE/name;w=read(a/'watch_state.json');assert w['status'] in ('complete','failed')
            pids += [w.get(k) for k in ('pid','sse_pid','response_watch_pid')]
            arc=a/'job01/recovered';inv=inventory(arc);raw=sum(v['bytes'] for v in inv.values());files+=len(inv);size+=raw
            launch.metadata_matches(read(arc/'metadata.json'),read(a/'spec.json'),read(a/'release.json'))
            assert codes(read(arc/'notebook.ipynb'))==codes(read(a/'notebook.ipynb')) and (a/'job01/post_once.lock').exists()
            attempts.append(dict(job_id=job['id'],attempt=name,kernel_ref=read(arc/'metadata.json')['ref'],terminal_status=read(arc/'status.json')['status'],raw_files=len(inv),raw_bytes=raw,inventory_sha256=sha(arc/'inventory.json'),canonical=name==item.get('accepted_attempt')))
    assert not any(alive(pid) for pid in pids)
    assert len(rows)==len({r['card_id'] for r in rows})==state['verified_matches']
    sys.path.insert(0,str(HERE/'implementation'));from evaluate import evaluate
    cards=read(HERE/'implementation/plan.json')['cards'];reports=[]
    for stage in ('main','guard'):
        expected=[c for c in cards if c['stage']==stage];selected=[r for r in rows if r['stage']==stage]
        if len(selected)==len(expected):
            value=evaluate(selected,cards,'R',spec['phase'],stage);assert value==read(HERE/(stage+'_gate.json'));reports.append(value)
    if state['status']==spec['phase']+'_passed':assert len(rows)==spec['planned_matches'] and len(reports)==2 and all(v['status']=='passed' for v in reports)
    if state.get('stop_reason')=='fixed_main_gate_not_passed':assert sum(r['stage']=='main' for r in rows)==(80 if spec['phase']=='exploration' else 200) and read(HERE/'main_gate.json')['status']=='not_passed'
    save(HERE/'verified_rows_all.json',rows)
    # Rootのsource作業木を除く現存出力と、これから作る完了票の余白。
    root_outputs=sum(p.stat().st_size for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.relative_to(HERE).parts[0]!='implementation' and not (p.parent==HERE and p.suffix=='.py'))
    total=spec['budget']['baseline_retained_bytes']+root_outputs+2*1024**2;assert total<=spec['budget']['cap_bytes']
    passed=state['status']==spec['phase']+'_passed'
    verdict=('exploration_all_gates_passed_confirmation_pending' if spec['phase']=='exploration' else 'confirmation_all_gates_passed_final_zip_pending') if passed else ('stopped_at_prespecified_gate_no_D1_adoption' if state.get('stop_reason','').startswith('fixed_') and 'gate_not_passed' in state.get('stop_reason','') else 'stopped_resource_or_deadline_no_performance_verdict')
    save(HERE/'completion.json',dict(status=verdict,completed_utc=stamp(),stop_reason=state.get('stop_reason'),
        phase=spec['phase'],planned_matches=spec['planned_matches'],verified_total_matches=len(rows),verified_performance_matches=sum(r['stage'] in ('main','guard') for r in rows),verified_resource_diagnostic_matches=sum(r['stage']=='resource' for r in rows),unstarted_matches=spec['planned_matches']-len(rows),canonical_match_errors=0,confirmation_360_started=spec['phase']=='confirmation',
        reports=reports,rows_sha256=sha(HERE/'verified_rows_all.json'),canonical=accepted,attempts=attempts,raw_files=files,raw_bytes=size,
        all_retained_with_current_protocol_and_receipt_allowance_bytes=total,cap_bytes=spec['budget']['cap_bytes'],
        all_uncompressed_bytes_rows_sha_exact=True,compressed_stream_count=streams,compression_before_bytes=before,compression_after_bytes=after,
        max_factory_plus_first_seconds=max(timings) if timings else None,max_peak_rss_gib=max(rss) if rss else None,
        monitor_pids=pids,all_monitor_pids_exited=True,running_or_recovery_pending=0,active_output_reservations=0,
        controller_elapsed_seconds=(datetime.fromisoformat(state['finished_utc'])-datetime.fromisoformat(state['started_utc'])).total_seconds(),
        stage_deadline_utc=spec['stage_deadline_utc'],state_sha256=sha(HERE/'state.json'),reuploads=sum(max(0,len(j['attempts'])-1) for j in state['jobs'].values()),
        failed_posted_attempts=sum(a['terminal_status']!='complete' for a in attempts),host_controller_failures=len(list((HERE/'controller_failures').glob('*/reason.json'))),
        candidate_adopted=False,final_D1_zip_seven_done=False,local_ml_ray_runs=0,new_training_runs=0,new_gpu_runs=0,competition_submission=False))
    print(dict(status=read(HERE/'completion.json')['status'],verified_matches=len(rows),raw_files=files,max_cold=max(timings) if timings else None))


if __name__=='__main__':main()
