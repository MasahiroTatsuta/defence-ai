"""Image, fixed artifacts, legacy prefix and same original match/pair checks."""
import copy
from transport import *
from common import validate_execution,digest
from verify_results import verify_batch,import_legacy
from resumption_analysis import analyze

def plan():
    p=read(HERE/'campaign.json');assert digest({k:v for k,v in p.items() if k!='campaign_id'})==p['campaign_id']
    spec=read(RESUME/'manifest.json');validate_execution(spec)
    assert p['source_execution_plan_id']==spec['plan_id'] and p['source_spec_sha256']==sha(RESUME/'manifest.json')
    assert p['docker_image']==image() and p['maximum_parallel_jobs']==2 and p['new_matches']==148
    assert p['helper_sha256']==spec['helper_sha256'] and p['fixed_weight_sha256']==spec['fixed_weight_sha256']
    assert [i for j in p['jobs'] for i in j['original_indices']]==list(range(12,160))
    assert len(p['jobs'])==19 and sum(j['planned_matches'] for j in p['jobs'])==148
    for j in p['jobs']:
        assert sha(source(j))==j['notebook_sha256']
        assert j['lane']==(j['batch']-1)%2 and j['original_indices']==[c['original_index'] for c in spec['batches'][j['batch']-1]['schedule']]
        assert j['planned_matches']==len(j['original_indices']) and j['planned_matches']%2==0
    return p,spec

def smoke():
    job=read(HERE/'smoke_spec.json');run=verify_archive(job);spec=read(RESUME/'manifest.json')
    state=read(run/'summary.json')
    assert state['run_id']==run.name and state['comparison']==read(run/'comparison_spec.json')==spec
    assert state['status']=='image_environment_smoke_complete' and state['planned_matches']==0
    assert state['matches']==[] and state['error_matches']==0 and state['performance_samples_added']==0 and state['auto_adopt'] is False
    assert read(run/'environment.json')==state['environment']==read(FROZEN/'environment.json')
    for n,h in spec['helper_sha256'].items():assert sha(run/'helpers'/n)==h,n
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n)==h,n
    assert sha(run/spec['base_spec']['zip_name'])==spec['base_spec']['zip_sha256']
    assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
    for v in spec['weight_manifest']['candidates'].values():
        p=run/'weights_input'/v['file'];assert sha(p)==v['sha256'] and p.stat().st_size==v['bytes']
    assert read(run/'agent_manifest.json')==expected_agent(spec)
    for n,h in expected_agent(spec).items():assert sha(run/'payload/eval/SubmissionAgent'/n)==h,n
    return dict(status='image_environment_smoke_recovered',docker_image=image(),kernel=OWNER+'/'+job['slug'],
        version=job['version'],run_id=run.name,inventory_sha256=sha(directory(job)/'recovered/inventory.json'),
        core_helpers_verified=30,completed_matches=0,performance_samples_added=0,error_matches=0,
        python310_and_required_libraries_verified=True,offline_settings_verified=True)

def gate():
    actual=smoke();assert read(HERE/'smoke_verification.json')==actual
    spec=read(RESUME/'manifest.json');legacy=import_legacy(spec)
    assert read(RESUME/'legacy_import.json')==legacy
    return legacy

def performance(job):
    run=verify_archive(job);spec=read(RESUME/'manifest.json');state=verify_batch(run,spec)
    assert state['batch']==job['batch'] and state['planned_matches']==job['planned_matches']
    launch=read(directory(job)/'launch/launch_report.json');rows=[]
    for r in state['matches']:
        rows.append(dict(copy.deepcopy(r),provenance=dict(source_kind='resumption_batch',batch=job['batch'],
            kernel=OWNER+'/'+job['slug'],kernel_id=launch['kernel_id'],version=job['version'],run_id=run.name,
            source_plan_id=spec['plan_id'],summary_sha256=sha(run/'summary.json'),
            inventory_sha256=sha(directory(job)/'recovered/inventory.json'))))
    return dict(status='batch_complete_recovered',plan_id=spec['plan_id'],batch=job['batch'],run_id=run.name,
        completed_matches_verified=len(rows),error_matches=0,auto_adopt=False,matches=rows)

def aggregate():
    p,spec=plan();legacy=gate();reports=[]
    for job in p['jobs']:
        path=directory(job)/'recovery_report.json'
        if path.exists():
            report=performance(job);assert read(path)==report;reports.append(report)
    # Parallel results may be out of order. Only use a consecutive prefix for interim analysis.
    contiguous=[]
    for r in reports:
        if r['batch']!=len(contiguous)+1:break
        contiguous.append(r)
    result=analyze(legacy,contiguous,spec,recovered=True)
    result.update(campaign_id=p['campaign_id'],all_verified_batches=[r['batch'] for r in reports],
        all_raw_verified_matches=12+sum(r['completed_matches_verified'] for r in reports),
        environment_smoke_performance_samples=0,excluded_setup_failures=1)
    return result
