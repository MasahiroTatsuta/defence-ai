"""事前固定R探索160と保護pilot16、全55jobの将来容量を固定。"""
import ast,copy,math,subprocess,sys
from datetime import datetime,timezone,timedelta
from pathlib import Path
from common import HERE,ROOT,read,save,sha

OLD=ROOT/'experiments/2026-10-24_rcap-rest-cpu'
DESIGN=ROOT/'experiments/2026-10-23_range-position-design'


def budgets(groups,bounds,fixed):
    return sum(bounds[c['opponent']+':'+c['color']]['case_bound_bytes'] for g in groups for c in g)+fixed


def main():
    assert not (HERE/'state.json').exists()
    done=read(OLD/'completion.json');resource=read(OLD/'resource_gate_final.json');old=read(OLD/'campaign.json')
    assert done['total_verified_matches']==14 and done['all_monitor_pids_exited'] and resource['fits_capacity'] and resource['fits_stage_time_forecasts']
    assert read(OLD/'overnight_authorization.json')['scope'].startswith('continue existing fixed R route')
    from audit import inventory
    for attempt in done['attempts']:
        archive=OLD/attempt['attempt']/'job01/recovered';inventory(archive);assert sha(archive/'inventory.json')==attempt['inventory_sha256']
    original_jobs=[j for j in read(DESIGN/'jobs.json') if j['route']=='R']
    explore=[j for j in original_jobs if j['phase']=='exploration'];guard=[j for j in explore if j['stage']=='guard']
    groups=[g for j in guard for g in j['groups']];first_seed=min(c['seed'] for g in groups for c in g)
    pilots=[g for g in groups if g[0]['seed']==first_seed];assert len(pilots)==8
    pilot_pairs={g[0]['pair_id'] for g in pilots};schedule=[]
    for i,g in enumerate(pilots,1):schedule.append(dict(id='pilot_%02d'%i,groups=[g],kind='pilot',requires=[] if i==1 else ['pilot_01']))
    pilot_ids=[j['id'] for j in schedule];main=[j for j in explore if j['stage']=='main']
    for i,j in enumerate(main):schedule.append(dict(id=j['id'],groups=j['groups'],kind='main',requires=pilot_ids if i==0 else [main[0]['id']]))
    main_ids=[j['id'] for j in main]
    for j in guard:
        remaining=[g for g in j['groups'] if g[0]['pair_id'] not in pilot_pairs]
        if remaining:schedule.append(dict(id=j['id'],groups=remaining,kind='guard',requires=main_ids))
    assert len(schedule)==23  # 元guardは相手ごとの順序。pilot除外後も7 jobが非空。
    bound=resource['case_bounds'];fixed=resource['fixed_per_job_bound_bytes'];cards=[];jobs=[]
    for index,j in enumerate(schedule,1):
        group=[]
        for g in j['groups']:
            for c in g:group.append(dict(c,measurement='baseline',block_id=c['pair_id'],job_id=j['id']))
        cards+=group;lease=max(16*1024**2 if j['kind']=='pilot' else 0,budgets(j['groups'],bound,fixed))
        jobs.append(dict(job=index,id=j['id'],kind=j['kind'],requires=j['requires'],cards=group,run_prefix='rcap_perf_'+j['id']+'_',
            all_raw_lease_bytes=lease,output_lease_bytes=lease-3*1024**2,native_auxiliary_reserved_bytes=4*1024**2,
            failure_extra_bytes=(128*1024**2)//5,failure_native_cap_bytes=lease+(128*1024**2)//5-3*1024**2))
    assert len(cards)==len({c['card_id'] for c in cards})==160
    expected={c['card_id'] for j in explore for g in j['groups'] for c in g};assert {c['card_id'] for c in cards}==expected
    confirm=sum(s['forecast_bytes'] for s in resource['stages'] if s['phase']=='confirmation')
    if not (HERE/'stage_clock.json').exists():
        now=datetime.now(timezone.utc);save(HERE/'stage_clock.json',dict(started_utc=now.isoformat(),deadline_utc=(now+timedelta(hours=24)).isoformat(),phase='exploration',old_clocks_modified=False))
    clock=read(HERE/'stage_clock.json');plan=read(OLD/'implementation/plan.json')
    baseline=resource['retained_with_protocol_and_allowance_bytes']+2*1024**2
    plan.update(cards=cards,phase='exploration',planned_matches=160,remaining_of_14=0,stage_clock=clock,
        minimum_reservations=dict(baseline=baseline,candidate_copies=0,future=confirm+128*1024**2,retry=128*1024**2))
    save(HERE/'implementation/plan.json',plan)
    save(HERE/'implementation/source_lineage.json',dict(source_commit='eb65bdf1',source_build_sha256=sha(OLD/'implementation/build_manifest.json'),
        no_policy_weight_reward_or_neural_changes=True,changes='opponent-dependent source/probe and NN health checks; exact fixed performance cards; multi-pair output/aggregate compressed failure cap; gzip9 source header',
        evaluate_sha256=sha(DESIGN/'evaluate.py'),design_manifest_sha256=sha(DESIGN/'manifest.json')))
    imp=HERE/'implementation';files=[p for p in imp.rglob('*') if p.is_file() and p.name!='build_manifest.json' and '__pycache__' not in p.parts and p.suffix!='.pyc']
    manifest=dict(files={str(p.relative_to(imp)):sha(p) for p in files},runtime_files=sorted(p.name for p in (imp/'build/runtime').iterdir() if p.is_file()))
    save(imp/'build_manifest.json',manifest)
    spec=copy.deepcopy(old)
    first=ROOT/'experiments/2026-10-23_rcap-first-cpu';first_state=read(first/'state.json')
    for gate in spec['inherited_input_gates'].values():
        a=first/first_state['jobs'][gate['job_id']]['accepted_attempt'];native=Path(read(a/'job01/recovery_report.json')['run_root']).parent
        spec['archived_input_proofs'][gate['kernel_ref']]=[dict(file_name=native.name+'/'+name,sha256=sha(native/name),bytes=(native/name).stat().st_size) for name in ('native_receipt.json','evidence_inventory.json')]
    spec.update(campaign_id='rcap_performance_exploration_20261024',jobs=jobs,authorized_job_ids=[j['id'] for j in jobs],planned_matches=160,normal_parallel=5,pilot_parallel=2,self_live_max=6,
        implementation_files={n:sha(imp/n) for n in list(manifest['files'])+['build_manifest.json']},implementation_build_sha256=sha(imp/'build_manifest.json'),plan_sha256=sha(imp/'plan.json'),
        stage_deadline_utc=clock['deadline_utc'],original_stage_started_utc=clock['started_utc'],
        budget=dict(baseline_retained_bytes=baseline,new_zip_bytes=0,future_reserved_bytes=confirm+128*1024**2,retry_reserved_bytes=128*1024**2,
            final_zip_future_reserved_bytes=128*1024**2,confirmation_future_forecast_bytes=confirm,cap_bytes=5*1024**3,min_free_bytes=12*1024**3),
        inherited_gate_sha256=sha(OLD/'completion.json'),design_spec_sha256=sha(DESIGN/'comparison_spec.json'),
        initial_resource_gate_sha256=sha(OLD/'resource_gate_final.json'),user_authorization='overnight through chosen ZIP; fixed exploration160; only passed exploration can start separate independent confirmation360; no competition posting',
        phase='exploration',auto_adopt=False,new_training_runs=0,source_payload_codec='json_gzip9_base64_lossless',
        predeclared_pilot_reordering='eight first guard-seed pairs split from original jobs; then original main and remaining guard; no extra or changed cards')
    save(HERE/'campaign.json',spec)
    save(HERE/'full_design_jobs.json',original_jobs)
    save(HERE/'case_resource_bounds.json',resource['case_bounds'])
    save(HERE/'initial_resource_data.json',dict(fixed_per_job_bound_bytes=fixed,confirmation_forecast_bytes=confirm,
        old_comparison_520_performance_bytes=resource['updated_performance_forecast_bytes'],all56_forecast_bytes=sum(j['all_raw_lease_bytes'] for j in jobs)+confirm,
        all_output_reserved_bytes=baseline+sum(j['all_raw_lease_bytes'] for j in jobs)+confirm+2*128*1024**2,
        phase_clock=clock,source_resource_gate_sha256=sha(OLD/'resource_gate_final.json'),pilot_cards_are_fixed_exploration_rows=True))
    assert read(HERE/'initial_resource_data.json')['all_output_reserved_bytes']<=5*1024**3
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),sources_sha256={p.name:sha(p) for p in HERE.glob('*.py') if p.name!='bootstrap.py'},implementation_files=spec['implementation_files'],
        data_sha256={name:sha(HERE/name) for name in ['full_design_jobs.json','case_resource_bounds.json','initial_resource_data.json','package.json','stage_clock.json']},
        external_sources_sha256={'experiments/2026-10-22_r0-detail-first/build.py':sha(ROOT/'experiments/2026-10-22_r0-detail-first/build.py')}))
    print(dict(exploration_cards=160,jobs=23,pilot_cards=16,confirmation_reserved=confirm,all_reserved_gib=read(HERE/'initial_resource_data.json')['all_output_reserved_bytes']/2**30,deadline=clock['deadline_utc']))


if __name__=='__main__':main()
