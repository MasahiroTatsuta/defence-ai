"""全回収済みθ/事前カードと全将来予算を段階別の変更不能な実行票に固定。"""
import ast,copy,hashlib,json,shutil,subprocess,sys
from datetime import datetime,timezone,timedelta
from pathlib import Path
from common import HERE,ROOT,read,save,sha

MIB=1024**2

def freeze(phase,publication,resource_gate=None,*,target_override=None):
    if phase not in ('resource','exploration','confirmation'):raise ValueError('fixed phase')
    target=Path(target_override) if target_override else ROOT/'experiments'/('2026-11-04_pmix-cpu-'+phase)
    if target.exists():raise FileExistsError('never overwrite phase clocks or sources')
    pub=read(publication);manifest=read(pub['manifest_file']);assert sha(pub['manifest_file'])==pub['manifest_sha256'] and pub['status']=='all_api_outputs_verified'
    protocol=read(HERE/'protocol.json');alljobs=read(HERE/'jobs.json');allcards=read(HERE/'cards.json')
    assert sha(HERE/'cards.json')==protocol['cards_sha256'] and sha(HERE/'jobs.json')==protocol['jobs_sha256']
    gate=read(resource_gate) if resource_gate else None
    if phase!='resource':assert gate and gate['status']=='passed' and gate['diagnostic_scores_used_for_gate'] is False
    bounds=gate['bounds'] if gate else read(ROOT/'experiments/2026-10-24_rcap-performance-exploration/case_resource_bounds.json')
    fixed=gate['fixed_per_job_bound_bytes'] if gate else 8*MIB
    def amount(j):return 96*MIB if j['phase']=='resource' else sum(bounds[c['opponent']+':'+c['color']]['case_bound_bytes'] for c in j['cards'])+fixed
    prior_failed=0
    for earlier in ('resource','exploration','confirmation'):
        prior=ROOT/'experiments'/('2026-11-04_pmix-cpu-'+earlier)
        if not (prior/'state.json').exists():continue
        prior_state=read(prior/'state.json');assert not prior_state['active_attempts']
        for item in prior_state['jobs'].values():
            for name in item['attempts']:
                if name!=item.get('accepted_attempt'):
                    arc=prior/name/'job01/recovered';assert (arc/'inventory.json').exists();prior_failed+=sum(p.stat().st_size for p in (prior/name).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    assert prior_failed<128*MIB
    jobs=[];cards=[c for c in allcards if c['phase']==phase]
    for j in alljobs:
        if j['phase']!=phase:continue
        j=copy.deepcopy(j);lease=amount(j);j.update(job=len(jobs)+1,run_prefix='pmix_'+j['id']+'_',all_raw_lease_bytes=lease,output_lease_bytes=lease-3*MIB,native_auxiliary_reserved_bytes=4*MIB,failure_extra_bytes=(128*MIB-prior_failed)//5,failure_native_cap_bytes=lease+(128*MIB-prior_failed)//5-3*MIB)
        if j['stage']=='guard':j['requires']=list(dict.fromkeys(j['requires']+[x['id'] for x in alljobs if x['phase']==phase and x['stage']=='main']))
        jobs.append(j)
    full=read(pub['full_budget_file']);assert full['status']=='all_gpu_recovered_full_future_reserved' and full['total_reserved_bytes']<=16*1024**3
    # Replace CPU forecasts while retaining every other component and previous CPU originals.
    comps=copy.deepcopy(full['components'])
    for ph,key in [('exploration','cpu_exploration_three_arms'),('confirmation','cpu_independent_confirmation_three_arms')]:comps[key]=max(comps[key],sum(amount(j) for j in alljobs if j['phase']==ph))
    if phase=='resource':normal=sum(j['all_raw_lease_bytes'] for j in jobs);assert normal<=comps['native_measurement_and_resource_diagnostics'];future=comps['cpu_exploration_three_arms']+comps['cpu_independent_confirmation_three_arms'];baseline=sum(comps.values())-future-comps['cpu_failure_and_nonresponse_retry_pool']-normal
    else:
        normal=sum(j['all_raw_lease_bytes'] for j in jobs);key='cpu_exploration_three_arms' if phase=='exploration' else 'cpu_independent_confirmation_three_arms';future=comps['cpu_independent_confirmation_three_arms'] if phase=='exploration' else 0;baseline=sum(comps.values())-comps[key]-future-comps['cpu_failure_and_nonresponse_retry_pool']
        # At confirmation, already recovered exploration originals are retained by their full forecast component.
    assert baseline+future+normal+128*MIB<=16*1024**3
    now=datetime.now(timezone.utc)
    from clocks import deadline
    clock=dict(started_utc=now.isoformat(),deadline_utc=deadline(phase,now).isoformat(),phase=phase)
    target.mkdir()
    caches=[p for p in (ROOT/'experiments').glob('2026-10-29_o1-*/terminal_cache.json') if p.is_file()]
    cache=ROOT/'experiments/2026-11-02_pmix-live-backend/terminal_cache.json'
    if cache.exists():shutil.copyfile(cache,target/'terminal_cache.json')
    for n in ['common.py','recover.py','transport.py','platform_api.py','watch.py','follow.py','launch.py','audit.py','campaign.py','resources.py','build.py','metadata_budget.py','partial_recovery.py'] :shutil.copyfile(HERE/n,target/n)
    shutil.copytree(HERE/'implementation',target/'implementation',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    imp=target/'implementation';plan=read(HERE/'legacy_plan.json')
    plan.update(cards=cards,variants={a:manifest['arms'][a]['members_sha256'] for a in ('R0','Ctrain','Pmix')},agent_configs={a:copy.deepcopy(plan['agent_configs']['F']) for a in ('F','R0','Ctrain','Pmix')},candidate_manifest_sha256=pub['manifest_sha256'],zip_sha256_by_arm={a:manifest['arms'][a]['zip_sha256'] for a in manifest['arms']},phase=phase,planned_matches=len(cards),stage_clock=clock,total_output_cap_bytes=16*1024**3,minimum_reservations=dict(baseline=baseline,candidate_copies=0,future=future,retry=128*MIB),performance_samples_added=0,inherited_verified_matches=0)
    save(imp/'plan.json',plan)
    files=[p for p in imp.rglob('*') if p.is_file() and p.name!='build_manifest.json' and '__pycache__' not in p.parts]
    im=dict(files={str(p.relative_to(imp)):sha(p) for p in files},runtime_files=sorted(p.name for p in (imp/'build/runtime').iterdir() if p.is_file()))
    save(imp/'build_manifest.json',im)
    old=read(ROOT/'experiments/2026-10-24_rcap-performance-exploration/campaign.json')
    keys=('bundle_environment','bundle_files','bundle_manifest_sha256','distribution','docker_image','dataset_input','dataset_input_version','zip_name','zip_sha256','agent_files','l50_zip_name','l50_zip_sha256','l50_zip_bytes','l50_files','cpu_binding','first_recovery_gate','archived_input_proofs')
    spec={k:old[k] for k in keys};spec['archived_input_proofs']={k:v for k,v in spec['archived_input_proofs'].items() if k in old['kernel_inputs']}
    spec['archived_input_proofs'][pub['kernel_ref']]=[dict(file_name='pmix_candidates/candidate_input_manifest.json',sha256=pub['manifest_sha256'])]
    spec.update(campaign_id='pmix_'+phase+'_20261104',phase=phase,jobs=jobs,authorized_job_ids=[j['id'] for j in jobs],planned_matches=len(cards),normal_parallel=3,pilot_parallel=3,self_live_max=3,implementation_files={n:sha(imp/n) for n in list(im['files'])+['build_manifest.json']},implementation_build_sha256=sha(imp/'build_manifest.json'),plan_sha256=sha(imp/'plan.json'),helpers_sha256=plan['inherited_helpers'],candidate=dict(zip_sha256=manifest['arms']['Pmix']['zip_sha256']),stage_deadline_utc=clock['deadline_utc'],original_stage_started_utc=clock['started_utc'],kernel_inputs=old['kernel_inputs']+[pub['kernel_ref']],budget=dict(prior_failed_attempt_bytes=prior_failed,baseline_retained_bytes=baseline,future_reserved_bytes=future,retry_reserved_bytes=128*MIB,cap_bytes=16*1024**3,min_free_bytes=12*1024**3),user_authorization='overnight main training through selected ZIP; frozen Pmix three-arm gates; no competition posting',inherited_input_gates={},auto_adopt=False,performance_samples_added=0,competition_submission=False,new_training_runs=0)
    save(target/'campaign.json',spec);save(target/'stage_clock.json',clock);save(target/'protocol.json',protocol);save(target/'publication.json',pub)
    save(target/'build_manifest.json',dict(campaign_sha256=sha(target/'campaign.json'),sources_sha256={f.name:sha(f) for f in target.glob('*.py')},implementation_files=spec['implementation_files'],data_sha256={n:sha(target/n) for n in ['stage_clock.json','protocol.json','publication.json']},external_sources_sha256={'experiments/2026-10-22_r0-detail-first/build.py':sha(ROOT/'experiments/2026-10-22_r0-detail-first/build.py')}))
    return target

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('phase');p.add_argument('publication');p.add_argument('--resource-gate');a=p.parse_args();print(freeze(a.phase,a.publication,a.resource_gate))
