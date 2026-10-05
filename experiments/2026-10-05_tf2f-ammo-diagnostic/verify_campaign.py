"""Independently verify pinned sources, full matches, and all replay input bytes."""
import math
import sys
from campaign_common import *
from remote import verify_archive,directory,OWNER
sys.path.append(str(FROZEN/'helpers'))
from check_result import check_result
from ammo_verify import check_full_capture,match_anchor,verify_condition


def verify_job(job):
    p,spec=plan(),read(RESUME/'manifest.json')
    run=verify_archive(job);state=read(run/'summary.json')
    assert read(run/'comparison_spec.json')==state['comparison']==spec
    assert read(run/'ammo_execution.json')==read(HERE/'execution.json')
    assert state['execution_id']==p['execution_id'] and state['job']==job['job'] and state['phase']==job['phase']
    assert state['run_id']==run.name and state['status']=='batch_complete_pending_recovery'
    assert state['error_matches']==0 and state['active_match'] is None
    assert state['planned_matches']==len(state['matches'])==job['planned_matches']
    assert not state['auto_adopt'] and state['performance_samples_added']==0
    assert state['zip_sha256']==spec['base_spec']['zip_sha256']
    for n,h in {**p['core_helper_sha256'],**p['extra_helper_sha256']}.items():assert sha(run/'helpers'/n)==h,n
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n)==h,n
    assert sha(run/spec['base_spec']['zip_name'])==spec['base_spec']['zip_sha256']
    assert read(run/'environment.json')==state['environment']==read(FROZEN/'environment.json')
    assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
    for value in spec['weight_manifest']['candidates'].values():
        f=run/'weights_input'/value['file'];assert sha(f)==value['sha256'] and f.stat().st_size==value['bytes']
    expected=expected_agent(spec)
    for n,h in expected.items():assert sha(run/'payload/eval/SubmissionAgent'/n)==h,n
    config=read(run/'payload/eval/SubmissionAgent/model_config.json')
    for index,(row,card) in enumerate(zip(state['matches'],job['schedule'])):
        assert all(row[k]==v for k,v in card.items())
        assert row['job']==job['job'] and row['execution_id']==p['execution_id']
        assert row['candidate']=='L50' and row['weight_sha256']==p['fixed_weight_sha256']
        assert math.isfinite(row['score']) and 0<=row['score']<=1 and 0<row['elapsed_seconds']<=1800
        assert row['directory']==f"matches/{index:02d}_{row['seed']}_{row['color']}_{row['opponent']}_{row['variant']}"
        dest=run/row['directory'];check_cpu(dest)
        assert read(dest/'agent_manifest.json')==expected
        assert (dest/'active_checkpoint.json').read_text()==spec['checkpoint_text']['L50']
        assert {str(f.relative_to(dest)):sha(f) for f in dest.rglob('*') if f.is_file()}==row['files_sha256']
        checked=dict(check_result(dest,row['color']),**check_full_capture(dest,row,p['conditions'][row['case']],config))
        assert all(row[k]==v for k,v in checked.items())
        anchor=p['anchors'][str(row['case'])][row['variant']];path=ROOT/anchor['path']
        for n,h in anchor['files_sha256'].items():assert sha(path/n)==h,n
        assert match_anchor(dest,path)==row['anchor_check']
    if job['kind']=='replay':
        assert [r['condition_index'] for r in state['replay_results']]==job['condition_indices']
        assert len(state['replay_results'])*4==job['planned_inferences']
        for row in state['replay_results']:
            index=row['condition_index'];dest=run/row['directory']
            assert row['directory']==f'replays/condition{index:02d}'
            assert {str(f.relative_to(dest)):sha(f) for f in dest.rglob('*') if f.is_file()}==row['files_sha256']
            sources={}
            for mode,source in row['sources'].items():
                number=1 if index==0 else 3 if index==1 else 4
                assert source['source_job']==number
                captured=verify_archive(p['jobs'][number-1])
                capture_state=read(captured/'summary.json')
                match=next(m for m in capture_state['matches'] if m['case']==index and m['variant']==mode)
                assert source['source_run']==captured.name and source['source_match']==match['directory']
                match_dest=captured/match['directory']
                for n,h in match['files_sha256'].items():assert sha(match_dest/n)==h,n
                entry=read(match_dest/'feedback_capture_manifest.json')['snapshots'][0]
                assert entry==source['entry']
                sources[mode]=(entry,read(match_dest/entry['full_input_file']))
            assert set(sources)=={'A','TF2F'}
            checked=verify_condition(dest,sources,p['conditions'][index],config)
            assert checked==row['check']
            for label in ('A_original','TF2F_original','TF2F_repeat','TF2F_restored'):check_cpu(dest/label)
    else: assert not state['replay_results']
    launch=read(directory(job)/'launch/launch_report.json')
    return dict(status='job_complete_raw_verified',job=job['job'],phase=job['phase'],kind=job['kind'],run_id=run.name,
        campaign_id=p['campaign_id'],completed_matches_verified=len(state['matches']),error_matches=0,
        replay_snapshots_verified=job['planned_inferences'],inventory_sha256=sha(directory(job)/'recovered/inventory.json'),
        kernel=OWNER+'/'+job['slug'],version=job['version'],kernel_id=launch['kernel_id'],auto_adopt=False,
        matches=state['matches'],replay_results=state['replay_results'])


def check_cpu(dest):
    cpu=read(Path(dest)/'cpu_model_environment.json')
    assert cpu['torch_threads']==1 and cpu['deterministic_algorithms']
    assert cpu['cpu_capability'] in ('DEFAULT','AVX2','AVX512','NO AVX')
    assert cpu['cpuinfo'] and cpu['torch_config']


def aggregate(reports,p):
    assert len({r['job'] for r in reports})==len(reports)
    assert all(r['status']=='job_complete_raw_verified' and r['campaign_id']==p['campaign_id'] and r['error_matches']==0 for r in reports)
    diagnostic=sum(r['completed_matches_verified'] for r in reports)
    replays=[row for r in reports for row in r['replay_results']]
    calls=sum(r['replay_snapshots_verified'] for r in reports)
    complete={r['job'] for r in reports}=={1,2,3,4,5}
    if complete:assert diagnostic==6 and calls==12 and len(replays)==3
    return dict(status='complete_raw_verified' if complete else 'incomplete',diagnostic_matches_verified=diagnostic,
        performance_matches_verified=0,performance_samples_added=0,replay_snapshots_verified=calls,
        primary='no_candidate_selected',auto_adopt=False,selection_candidates=[],replay_results=replays,
        limitations=['posthoc_conditions','one_scalar_one_step_only','no_counterfactual_score','not_a_policy_candidate'])
