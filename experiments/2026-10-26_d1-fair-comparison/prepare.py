"""検証済みD1と事前520カードから、固定探索／独立追試を準備する。"""
import ast
import copy
from datetime import datetime, timezone, timedelta
import math
from pathlib import Path
import sys
from common import HERE, ROOT, read, save, sha

FIRST=ROOT/'experiments/2026-10-26_d1-inference-first'
PARENT=ROOT/'experiments/2026-10-26_d1-fair-comparison'
OLD=ROOT/'experiments/2026-10-24_rcap-performance-exploration'


def chunks(groups, first=False):
    return ([groups[:1]]+[groups[i:i+7] for i in range(1,len(groups),7)]) if first else [groups[i:i+7] for i in range(0,len(groups),7)]


def design_groups(design,phase,stage):
    pairs={}
    for c in design['cards']:
        if c['phase']==phase and c['stage']==stage:
            pairs.setdefault(c['pair_id'],[]).append(dict(c,route='R'))
    return list(pairs.values())


def full_jobs(design):
    result=[]
    for phase in ('exploration','confirmation'):
        for stage in ('main','guard'):
            for index,groups in enumerate(chunks(design_groups(design,phase,stage),True),1):
                result.append(dict(id=f'D1_{phase}_{stage}_{index:03d}',phase=phase,stage=stage,groups=groups))
    return result


def main(phase='exploration'):
    if (HERE/'state.json').exists():raise ValueError('preserve launched frozen campaign')
    design=read(FIRST/'next_comparison_spec.json');initial=read(FIRST/'completion.json')
    assert design['initial_four_completed_proof_sha256']==sha(FIRST/'completion.json')
    assert initial['verified_matches']==4 and initial['all_monitor_pids_exited'] and initial['same_cpu_initial_physical_and_public_rng_verified']
    assert initial['neutrality']['nn_behavior_tolerance']==0 and initial['neutrality']['returned_rewards_exact']
    from audit import inventory
    for a in initial['attempts']:
        arc=FIRST/a['attempt']/'job01/recovered';inventory(arc);assert sha(arc/'inventory.json')==a['inventory_sha256']
    assert sha(ROOT/read(HERE/'package.json')['path'])==design['candidate_zip_sha256']
    fixed=read(OLD/'initial_resource_data.json')['fixed_per_job_bound_bytes']
    bounds=read(OLD/'case_resource_bounds.json')
    for key,value in bounds.items():
        value.pop('Rcap_native_measured',None);value['D1_native_measured']=key=='B26:Red'
    baseline=read(FIRST/'capacity_final.json')['all_retained_conservative_bytes']+2*1024**2
    if phase=='confirmation':
        prior=read(PARENT/'completion.json');assert prior['status']=='exploration_all_gates_passed_confirmation_pending'
        assert prior['verified_performance_matches']==160 and prior['all_monitor_pids_exited']
        assert all(x['status']=='passed' for x in prior['reports'])
        gate=read(PARENT/'pilot_resource_gate.json');assert gate['status']=='passed'
        bounds=gate['bounds'];fixed=gate['fixed_with_protocol_bound_bytes']
        baseline=prior['all_retained_with_current_protocol_and_receipt_allowance_bytes']+2*1024**2
        save(HERE/'pilot_resource_gate.json',dict(status='passed',inherited_all_ten_conditions=True,
             source_completion_sha256=sha(PARENT/'completion.json'),source_gate_sha256=sha(PARENT/'pilot_resource_gate.json'),
             meaning='same frozen D1; independent CPU first block still requires full recovery',bounds=bounds,fixed_with_protocol_bound_bytes=fixed))
    complete_jobs=full_jobs(design);main=[j for j in complete_jobs if j['phase']==phase and j['stage']=='main']
    guard_groups=design_groups(design,phase,'guard');schedule=[]
    if phase=='exploration':
        pilots=[g for g in guard_groups if g[0]['seed']==26600100];assert len(pilots)==8
        first=next(g for g in pilots if (g[0]['opponent'],g[0]['color'])==('H4','Red'))
        pair='D1_resource_26600000_B26_Blue'
        blue=[dict(card_id=pair+'_'+v,pair_id=pair,phase=phase,stage='resource',seed=26600000,
                   opponent='B26',color='Blue',variant=v,position=i,route='R') for i,v in enumerate(('D1','F'),1)]
        schedule=[dict(id='pilot_01',groups=[first,blue],kind='pilot',requires=[]),
                  dict(id='pilot_02',groups=[g for g in pilots if g!=first],kind='pilot',requires=['pilot_01'])]
        pilot_pairs={g[0]['pair_id'] for g in pilots}
        guard_groups=[g for g in guard_groups if g[0]['pair_id'] not in pilot_pairs]
    pilots_ids=[j['id'] for j in schedule]
    for i,j in enumerate(main):
        schedule.append(dict(id=j['id'],groups=j['groups'],kind='main',requires=pilots_ids if i==0 else [main[0]['id']]))
    main_ids=[j['id'] for j in main]
    for i,groups in enumerate(chunks(guard_groups,first=phase=='confirmation'),1):
        identity=f'D1_{phase}_guard_{i:03d}'
        requires=main_ids if i==1 or phase=='exploration' else [f'D1_{phase}_guard_001']
        schedule.append(dict(id=identity,groups=groups,kind='guard',requires=requires))
    cards=[];jobs=[]
    for i,j in enumerate(schedule,1):
        group=[dict(c,measurement='baseline',block_id=c['pair_id'],job_id=j['id']) for g in j['groups'] for c in g]
        amount=sum(bounds[c['opponent']+':'+c['color']]['case_bound_bytes'] for c in group)+fixed
        assert len(group)<=14
        jobs.append(dict(job=i,id=j['id'],kind=j['kind'],requires=j['requires'],cards=group,
             run_prefix='d1_fair_'+j['id']+'_',all_raw_lease_bytes=amount,output_lease_bytes=amount-3*1024**2,
             native_auxiliary_reserved_bytes=4*1024**2,failure_extra_bytes=(128*1024**2)//5,
             failure_native_cap_bytes=amount+(128*1024**2)//5-3*1024**2))
        cards+=group
    expected=[c for c in design['cards'] if c['phase']==phase]
    assert {c['card_id'] for c in cards if c['stage'] in ('main','guard')}=={c['card_id'] for c in expected}
    assert len(cards)==(162 if phase=='exploration' else 360)
    future=sum(sum(bounds[c['opponent']+':'+c['color']]['case_bound_bytes'] for g in j['groups'] for c in g)+fixed
               for j in complete_jobs if j['phase']=='confirmation') if phase=='exploration' else 0
    if not (HERE/'stage_clock.json').exists():
        now=datetime.now(timezone.utc);save(HERE/'stage_clock.json',dict(started_utc=now.isoformat(),
             deadline_utc=(now+timedelta(hours=24 if phase=='exploration' else 48)).isoformat(),phase=phase,old_clocks_modified=False))
    clock=read(HERE/'stage_clock.json');assert clock['phase']==phase
    plan=read(FIRST/'implementation/plan.json')
    plan.update(cards=cards,phase=phase,planned_matches=len(cards),stage_clock=clock,
         minimum_reservations=dict(baseline=baseline,candidate_copies=0,future=future+128*1024**2,retry=128*1024**2))
    save(HERE/'implementation/plan.json',plan)
    save(HERE/'implementation/source_lineage.json',dict(source_first_completion_sha256=sha(FIRST/'completion.json'),
         source_first_build_sha256=sha(FIRST/'implementation/build_manifest.json'),performance_spec_sha256=sha(FIRST/'next_comparison_spec.json'),
         no_policy_weight_reward_or_neural_changes=True,changes='role-dependent policy probes, fixed pair batching <=14, resource-only Blue excluded from performance'))
    for name in ('contract.py','range_package.py','factory_probe.py'):
        (HERE/'implementation/build/runtime'/name).write_bytes((HERE/'implementation'/name).read_bytes())
    imp=HERE/'implementation'
    files=[f for f in imp.rglob('*') if f.is_file() and f.name!='build_manifest.json' and '__pycache__' not in f.parts]
    for f in files:
        if f.suffix=='.py':ast.parse(f.read_text(),feature_version=(3,10))
    manifest=dict(files={str(f.relative_to(imp)):sha(f) for f in files},runtime_files=sorted(f.name for f in (imp/'build/runtime').iterdir() if f.is_file()))
    save(imp/'build_manifest.json',manifest)
    spec=copy.deepcopy(read(FIRST/'campaign.json'));gates={};state=read(FIRST/'state.json')
    for key,identity in [('comparison_initial','comparison_first'),('neutrality_initial','neutrality')]:
        a=FIRST/state['jobs'][identity]['accepted_attempt'];r=read(a/'job01/recovery_report.json');root=Path(r['run_root']).parent
        assert sha(r['independent_audit_file'])==r['independent_audit_sha256']
        gate=dict(status=r['status'],kernel_ref=r['kernel_ref'],job_id=identity,verified_matches=2,
             candidate_zip_sha256=r['candidate_zip_sha256'],receipt_sha256=sha(root/'native_receipt.json'),
             inventory_sha256=sha(root/'evidence_inventory.json'),native_checks_sha256=sha(root/'run/native_checks.json'))
        gates[key]=gate
        spec['archived_input_proofs'][r['kernel_ref']]=[dict(file_name=root.name+'/'+n,sha256=sha(root/n),bytes=(root/n).stat().st_size) for n in ('native_receipt.json','evidence_inventory.json')]
    spec.update(campaign_id='d1_fair_'+phase+'_20261026',phase=phase,jobs=jobs,authorized_job_ids=[j['id'] for j in jobs],
         planned_matches=len(cards),planned_performance_matches=len(expected),normal_parallel=5,pilot_parallel=2,self_live_max=5,
         implementation_files={n:sha(imp/n) for n in list(manifest['files'])+['build_manifest.json']},
         implementation_build_sha256=sha(imp/'build_manifest.json'),plan_sha256=sha(imp/'plan.json'),
         stage_deadline_utc=clock['deadline_utc'],original_stage_started_utc=clock['started_utc'],candidate=read(HERE/'package.json'),
         inherited_input_gates=gates,inherited_gate_sha256=sha(FIRST/'completion.json'),design_spec_sha256=sha(FIRST/'next_comparison_spec.json'),
         budget=dict(baseline_retained_bytes=baseline,new_zip_bytes=0,future_reserved_bytes=future+128*1024**2,retry_reserved_bytes=128*1024**2,
              final_zip_future_reserved_bytes=128*1024**2,confirmation_future_forecast_bytes=future,cap_bytes=5*1024**3,min_free_bytes=12*1024**3),
         user_authorization='2026-10-26 both colors/multiple opponents resource checks and fixed fair comparison; staged gates, fixes/retries/full recovery; no competition posting',
         auto_adopt=False,new_training_runs=0,source_payload_codec='json_gzip9_base64_lossless')
    save(HERE/'campaign.json',spec);save(HERE/'full_design_jobs.json',complete_jobs);save(HERE/'case_resource_bounds.json',bounds)
    total=baseline+sum(j['all_raw_lease_bytes'] for j in jobs)+future+2*128*1024**2
    assert total<=5*1024**3,(total,5*1024**3)
    save(HERE/'initial_resource_data.json',dict(fixed_per_job_bound_bytes=fixed,confirmation_forecast_bytes=future,
         all_output_reserved_bytes=total,phase_clock=clock,all_performance_cards_unchanged=True,
         source_first_completion_sha256=sha(FIRST/'completion.json'),source_performance_spec_sha256=sha(FIRST/'next_comparison_spec.json')))
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),sources_sha256={f.name:sha(f) for f in HERE.glob('*.py')},
         implementation_files=spec['implementation_files'],data_sha256={n:sha(HERE/n) for n in ['full_design_jobs.json','case_resource_bounds.json','initial_resource_data.json','package.json','stage_clock.json']},
         external_sources_sha256={'experiments/2026-10-22_r0-detail-first/build.py':sha(ROOT/'experiments/2026-10-22_r0-detail-first/build.py')}))
    print(dict(phase=phase,cards=len(cards),performance=len(expected),jobs=len(jobs),future_confirmation=future,reserved_gib=total/1024**3,deadline=clock['deadline_utc']))


if __name__=='__main__':main('confirmation' if '--confirmation' in sys.argv else 'exploration')
