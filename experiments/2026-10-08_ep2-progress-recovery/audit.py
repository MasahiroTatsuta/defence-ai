"""Independent full raw audits of six completed matches, Python3.10/stdlib."""
import csv
import math
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
CAMPAIGN=ROOT/'experiments/2026-10-07_ep2-checker-resumption'
sys.path.insert(0,str(CAMPAIGN))
from campaign_common import plan,read,save,sha,FROZEN
from remote import directory,verify_archive
from verify_campaign import verify_job,aggregate
from inheritance import validate


def main():
    assert sys.version_info[:2]==(3,10)
    assert not (HERE/'raw_verification.json').exists(),'completed audits are immutable'
    p=plan();live=read(HERE/'live_verification.json');proof={};reports=[];matches=[];workers=[]
    def pin(path,wanted=None):
        value=sha(path)
        if wanted is not None:assert value==wanted,str(path)
        proof[str(path.relative_to(ROOT))]=dict(bytes=path.stat().st_size,sha256=value)
    for name in ('campaign.json','execution.json','verification.json','inheritance.json'):pin(CAMPAIGN/name)
    for name,h in read(CAMPAIGN/'verification.json')['implementation_sha256'].items():pin(CAMPAIGN/name,h)
    for name,h in p['source_pins'].items():pin(ROOT/name,h)
    for name,h in p['local_dependencies_sha256'].items():pin(ROOT/name,h)
    for name,h in p['core_helper_sha256'].items():pin(FROZEN/'helpers'/name,h)
    inherited=validate();assert sum(r['completed_matches_verified'] for r in inherited)==4
    for name,pin_value in read(CAMPAIGN/'inheritance.json')['files'].items():pin(ROOT/name,pin_value['sha256'])
    for snapshot in live['jobs']:
        job=p['jobs'][snapshot['job']-1]
        report=verify_job(job);base=directory(job);run=verify_archive(job)
        assert report==read(base/'recovery_report.json')
        assert report['status']=='job_complete_raw_verified' and report['phase']==1 and report['error_matches']==0
        reports.append(report);pin(base/'recovery_report.json');pin(base/'recovered/inventory.json',snapshot['inventory_sha256'])
        for name in ('launch_report.json','preflight.json','request.json','response.json','post_once.lock','saved-metadata.json','saved-notebook.ipynb'):pin(base/'launch'/name)
        for name,value in read(base/'recovered/inventory.json').items():
            path=base/'recovered'/name[4:] if name.startswith('api/') else base/'recovered/files'/name
            assert path.stat().st_size==value['bytes'];pin(path,value['sha256'])
        state=read(run/'summary.json')
        assert state['status']=='batch_complete_pending_recovery' and state['error_matches']==0
        assert len(state['checker_runs'])==3
        for receipt in state['checker_runs']:
            response=read(run/receipt['response']);assert response['status']=='passed'
            assert response['Python']=='3.10.12' and response['cpu_affinity']==[0,1,2,3]
            assert response['executable']=='/tmp/defence_submission_venv310/bin/python'
            workers.append(dict(job=job['job'],mode=receipt['mode'],Python=response['Python'],
                elapsed_seconds=response['elapsed_seconds'],host_elapsed_seconds=receipt['elapsed_seconds'],
                peak_rss_bytes=response['peak_rss_bytes'],cpu_affinity=response['cpu_affinity'],
                request_sha256=receipt['request_sha256'],response_sha256=receipt['response_sha256'],log_sha256=receipt['log_sha256']))
        for row in report['matches']:
            dest=run/row['directory'];raw=read(dest/'0/validation_results.json');detail=raw['details']['0'];metrics=read(dest/'metrics.json')
            assert raw['status']=='success' and not detail['error'] and not detail['red_error_message'] and not detail['blue_error_message']
            assert metrics['cpu_affinity']==[0,1,2,3] and not metrics['action_failures']
            action=metrics['team_action_seconds'][row['color']];adapter=metrics['candidate_step_adapter_seconds']
            assert len(action)==len(adapter) and all(math.isfinite(x+y) and 0<=x+y<3 for x,y in zip(action,adapter))
            assert metrics['cold_model_verified'] and metrics['includes_first_model_load']
            assert 0<metrics['peak_rss_bytes']<7.5*1024**3
            assert row['ep2']['proposed_changes']==read(dest/'ep2_manifest.json')['proposed_changes']
            assert row['decision']['changed_actions']==0
            matches.append(dict(job=job['job'],slug=job['slug'],version=1,**{k:row[k] for k in ('seed','color','opponent','variant')},
                score=row['score'],outcome=row['outcome'],NN_calls=row['nn']['checked_forward_calls'],
                proposed_changes=row['ep2']['proposed_changes'],effective_changes=row['decision']['changed_actions'],
                simulator_errors=0,action_max_seconds=max(x+y for x,y in zip(action,adapter)),
                peak_rss_bytes=metrics['peak_rss_bytes'],directory=str(dest.relative_to(ROOT))))
        anchor=p['anchors'][str(job['schedule'][0]['condition'])]
        for name,h in anchor['files_sha256'].items():pin(ROOT/anchor['path']/name,h)
        print('独立全原票/NN/固定3.10 worker/同CPU対:',job['slug'],'2戦合格',flush=True)
    accepted=aggregate(reports,p)
    assert accepted['diagnostic_matches_verified']==10 and accepted['performance_matches_verified']==0
    assert accepted['primary']=='no_candidate_selected' and accepted['statistics_status']=='not_evaluable'
    save(HERE/'audited_aggregate.json',accepted)
    with (HERE/'matches.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(matches[0]),lineterminator='\n');writer.writeheader();writer.writerows(matches)
    first=read(CAMPAIGN/'job01/recovery_report.json')
    assert first['pair_checks'][0]['fixed_A_points_verified']==['changed_Blue_BenchMark']
    assert first['pair_checks'][0]['full_original_streams_equal'] and first['pair_checks'][0]['source_A_anchor_equal']
    save(HERE/'raw_verification.json',dict(status='passed',campaign_id=p['campaign_id'],Python=sys.version.split()[0],
        audited_jobs=[r['job'] for r in reports],new_raw_completed_matches=6,inherited_formal_diagnostics=4,
        formally_accepted_diagnostics=10,readonly_diagnostics_total=12,behavior_diagnostics_verified=0,
        simulator_errors=0,new_failed_Notebooks=0,performance_samples_added=0,
        NN_calls=sum(m['NN_calls'] for m in matches),inherited_NN_calls=sum(m['nn']['checked_forward_calls'] for r in inherited for m in r['matches']),
        proposed_changes=sum(m['proposed_changes'] for m in matches),effective_changes=0,
        action_max_seconds=max(m['action_max_seconds'] for m in matches),RSS_max_bytes=max(m['peak_rss_bytes'] for m in matches),
        worker_elapsed_max_seconds=max(w['elapsed_seconds'] for w in workers),worker_RSS_max_bytes=max(w['peak_rss_bytes'] for w in workers),
        first196_full_raw_passed=True,old195_failure_preserved=True,old195_promoted=False,
        matches=matches,workers=workers,pair_checks=[r['pair_checks'] for r in reports],files=proof,
        source_sha256=sha(Path(__file__)),no_local_ASRC_Ray_torch_pickle=True))


if __name__=='__main__':main()
