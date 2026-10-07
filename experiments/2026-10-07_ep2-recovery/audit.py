"""Python3.10 full raw audits; never promotes failed195 or changes campaign."""
import csv
import math
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
CAMPAIGN=ROOT/'experiments/2026-10-07_ep2-execution'
sys.path.insert(0,str(CAMPAIGN))
from campaign_common import plan,read,save,sha,FROZEN,RESUME,expected_agent
from remote import verify_archive
from verify_campaign import verify_job,aggregate
from ep2_verify import check_match,diagnostic_pair
from check_result import check_result


def main():
    assert sys.version_info[:2]==(3,10),'all experiment checks use Python3.10'
    p=plan();spec=read(RESUME/'manifest.json');proof={};matches=[];jobs=[];reports=[]
    def pin(f,h=None):
        value=sha(f)
        if h is not None:assert value==h,str(f)
        proof[str(f.relative_to(ROOT))]=dict(bytes=f.stat().st_size,sha256=value)
    for f in ('campaign.json','execution.json','verification.json','controller_state.json','aggregate.json','watcher_start.json','stop_after_current.flag'):pin(CAMPAIGN/f)
    for name,h in read(CAMPAIGN/'verification.json')['implementation_sha256'].items():pin(CAMPAIGN/name,h)
    for name,h in p['core_helper_sha256'].items():pin(FROZEN/'helpers'/name,h)
    expected=expected_agent(spec)
    for job in p['jobs'][:3]:
        base=CAMPAIGN/job['name'];archive=base/'recovered';inventory=read(archive/'inventory.json')
        for name,v in inventory.items():
            f=archive/name[4:] if name.startswith('api/') else archive/'files'/name
            assert f.stat().st_size==v['bytes'];pin(f,v['sha256'])
        pin(archive/'inventory.json');pin(base/'launch/launch_report.json');pin(base/'launch/post_once.lock')
        launch=read(base/'launch/launch_report.json');assert launch['job']==job
        run=archive/'files'/read(HERE/'live_verification.json')['jobs'][job['job']-1]['run_id']
        state=read(run/'summary.json')
        assert state['comparison']==read(run/'comparison_spec.json')==spec
        assert read(run/'ep2_execution.json')==read(CAMPAIGN/'execution.json')
        assert state['execution_id']==p['execution_id'] and state['job']==job['job'] and state['phase']==1
        assert state['planned_matches']==2 and state['run_id']==run.name
        assert state['zip_sha256']==spec['base_spec']['zip_sha256']
        for n,h in {**p['core_helper_sha256'],**p['extra_helper_sha256']}.items():pin(run/'helpers'/n,h)
        for n,h in spec['base_spec']['base_files'].items():pin(run/'payload'/n,h)
        pin(run/spec['base_spec']['zip_name'],spec['base_spec']['zip_sha256'])
        assert read(run/'environment.json')==state['environment']==read(FROZEN/'environment.json')
        assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
        for w in spec['weight_manifest']['candidates'].values():
            f=run/'weights_input'/w['file'];assert f.stat().st_size==w['bytes'];pin(f,w['sha256'])
        for n,h in expected.items():pin(run/'payload/eval/SubmissionAgent'/n,h)
        if job['job']<3:
            report=verify_job(job);assert report==read(base/'recovery_report.json')
            pin(base/'recovery_report.json');reports.append(report)
        else:
            assert state['status']=='failed' and state['failure_stage']=='checking_match' and state['error_matches']==1
            assert state['reason']=='independent strict-closing geometry/rank differs'
            assert len(state['matches'])==1 and state['active_match']=='01_26100611_Blue_BenchMark_EP2_readonly'
            failure=read(base/'failure_report.json');assert failure['status']=='failed_recovered' and not failure['next_jobs_allowed']
            pin(base/'failure_report.json')
        paths=[];checked_matches=[]
        for index,card in enumerate(job['schedule']):
            name=f"{index:02d}_{card['seed']}_{card['color']}_{card['opponent']}_{card['variant']}";dest=run/'matches'/name;paths.append(dest)
            assert read(dest/'agent_manifest.json')==expected
            assert (dest/'active_checkpoint.json').read_text()==spec['checkpoint_text']['L50']
            result=dict(check_result(dest,card['color']),**card)
            checked=check_match(dest,result)
            if index<len(state['matches']):
                old=state['matches'][index]
                assert all(old[k]==v for k,v in dict(result,**checked).items())
                assert {str(f.relative_to(dest)):sha(f) for f in dest.rglob('*') if f.is_file()}==old['files_sha256']
            raw=read(dest/'0/validation_results.json');detail=raw['details']['0']
            assert raw['status']=='success' and not detail['error'] and not detail['red_error_message'] and not detail['blue_error_message']
            metrics=read(dest/'metrics.json');assert metrics['cpu_affinity']==[0,1,2,3] and not metrics['action_failures']
            action=metrics['team_action_seconds'][card['color']];adapter=metrics['candidate_step_adapter_seconds']
            assert len(action)==len(adapter) and all(math.isfinite(x+y) and 0<=x+y<3 for x,y in zip(action,adapter))
            assert metrics['cold_model_verified'] and metrics['includes_first_model_load'] and metrics['peak_rss_bytes']<7.5*1024**3
            record=dict(job=job['job'],slug=job['slug'],version=1,**{k:card[k] for k in ('seed','color','opponent','variant')},
                score=result['score'],outcome=result['outcome'],simulator_errors=0,
                NN_calls=checked['nn']['checked_forward_calls'],proposed_changes=checked['ep2']['proposed_changes'],
                effective_changes=checked['decision']['changed_actions'],action_max_seconds=max(x+y for x,y in zip(action,adapter)),
                peak_rss_bytes=metrics['peak_rss_bytes'],directory=str(dest.relative_to(ROOT)),
                formal_accepted_diagnostic=job['job']<3,Python310_raw_check='passed')
            matches.append(record);checked_matches.append(checked)
        condition=job['schedule'][0]['condition_spec'];anchor_spec=p['anchors'][str(job['schedule'][0]['condition'])];anchor=ROOT/anchor_spec['path']
        for name,h in anchor_spec['files_sha256'].items():pin(anchor/name,h)
        paired=diagnostic_pair(*paths,condition,anchor,1)
        if job['job']<3:assert state['pair_checks']==[dict(seed=job['schedule'][0]['seed'],color=job['schedule'][0]['color'],opponent=job['schedule'][0]['opponent'],**paired)]
        jobs.append(dict(job=job['job'],slug=job['slug'],formal_accepted=job['job']<3,pair=paired,matches=checked_matches))
        print('独立Python3.10全原票/NN/同CPU対:',job['slug'],'成功。元195 errorの受入は変更しない。',flush=True)
    accepted=aggregate(reports,p);assert accepted==read(CAMPAIGN/'aggregate.json') and accepted['diagnostic_matches_verified']==4
    with (HERE/'matches.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(matches[0]),lineterminator='\n');writer.writeheader();writer.writerows(matches)
    save(HERE/'raw_verification.json',dict(status='passed',campaign_id=p['campaign_id'],Python=sys.version.split()[0],
        formally_accepted_diagnostics=4,raw_completed_matches=6,raw_simulator_errors=0,failed_Notebooks=1,
        failed_check_stage_errors=1,failed195_promoted=False,performance_samples_added=0,
        NN_calls=sum(m['NN_calls'] for m in matches),action_max_seconds=max(m['action_max_seconds'] for m in matches),
        RSS_max_bytes=max(m['peak_rss_bytes'] for m in matches),jobs=jobs,matches=matches,files=proof,
        source_sha256=sha(Path(__file__)),no_local_ASRC_Ray_torch_pickle=True))


if __name__=='__main__':main()
