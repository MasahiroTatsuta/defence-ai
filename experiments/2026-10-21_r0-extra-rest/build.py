"""主400＋受理済み追加2戦を継承し、安全余白込みで残438戦へ接続。"""
import ast,copy,heapq,math
from datetime import datetime,timezone
from pathlib import Path
from common import HERE,ROOT,read,save,sha
BASE=ROOT/'experiments/2026-10-21_r0-extra'
DESIGN=ROOT/'experiments/2026-10-21_r0-confirmation-design'


def inherited():
    complete=read(BASE/'completion.json');state=read(BASE/'state.json');spec=read(BASE/'campaign.json')
    assert complete['status']=='extra_first_pair_api_all_raw_and_independent_audit_passed'
    assert complete['verified_total_cards']==402 and complete['verified_extra_cards']==2 and complete['unstarted_extra_cards']==438
    assert complete['monitor_pids_all_exited'] and not complete['running_or_recovery_pending'] and not state['active_attempts'] and not state['errors']
    for key,name in [('state_sha256','state.json'),('campaign_sha256','campaign.json'),('rows_sha256','first_pair_rows.json'),('verification_sha256','verification.json')]:assert complete[key]==sha(BASE/name)
    primary=ROOT/'experiments/2026-10-21_r0-primary'
    assert complete['inherited_primary_completion_sha256']==sha(primary/'completion.json')
    assert complete['inherited_primary_gate_sha256']==sha(BASE/'gates/primary.json')==sha(primary/'gates/primary.json')
    assert read(BASE/'gates/primary.json')['status']=='passed'
    pins={a['path']:a for a in complete['attempts']};jobs={}
    for job in spec['jobs']:
        item=state['jobs'][job['id']]
        if not item.get('accepted_attempt'):
            assert not item['attempts'];continue
        saved=copy.deepcopy(item)
        for field in ('attempts','resolved_failed_attempts'):
            if field in saved:saved[field]=[str((BASE/n).resolve()) for n in item[field]]
        saved['accepted_attempt']=str((BASE/item['accepted_attempt']).resolve())
        a=Path(saved['accepted_attempt']);receipt=read(a/'job01/recovery_report.json')
        assert sha(a/'job01/recovery_report.json')==saved['accepted_report_sha256']
        assert receipt['archive_inventory_sha256']==sha(a/'job01/recovered/inventory.json')
        assert receipt['verified_matches']==saved['verified_matches']
        for name in item['attempts']:
            if name in pins:assert sha(BASE/name/'job01/recovered/inventory.json')==pins[name]['inventory_sha256']
        jobs[job['id']]=saved
    assert len(jobs)==36 and sum(j['verified_matches'] for j in jobs.values())==402
    return complete,state,jobs


def build():
    complete,oldstate,jobs=inherited();spec=copy.deepcopy(read(BASE/'campaign.json'))
    for name,pin in read(DESIGN/'manifest.json')['files_sha256'].items():assert sha(DESIGN/name)==pin
    for name,pin in spec['helpers_sha256'].items():assert sha(HERE/'runtime'/name)==pin
    budget=read(DESIGN/'budget_report.json');old_known={(x['variant'],x['opponent'],x['color']):dict(x) for x in budget['measured_conditions']};known=copy.deepcopy(old_known)
    accepted=Path(jobs['extra_001']['accepted_attempt']);native,=(accepted/'job01/recovered/files').iterdir()
    measured=[]
    for card in spec['jobs'][35]['blocks'][0]:
        folder=native/'run/matches'/card['card_id'];key=(card['variant'],card['opponent'],card['color'])
        seconds=read(folder/'wall.json')['seconds'];size=sum(p.stat().st_size for p in folder.rglob('*') if p.is_file())
        known[key]['max_seconds']=max(known[key]['max_seconds'],seconds);known[key]['max_bytes']=max(known[key]['max_bytes'],size);known[key]['measured_seeds']+=1
        measured.append(dict(card=card,seconds=seconds,bytes=size,wall_sha256=sha(folder/'wall.json'),metrics_sha256=sha(folder/'metrics.json')))
    remaining=[j for j in spec['jobs'] if j['id'] not in jobs]
    assert len(remaining)==37 and sum(sum(map(len,j['blocks'])) for j in remaining)==438
    safety=2*1024**2
    for job in remaining:
        cards=[c for g in job['blocks'] for c in g]
        original=budget['per_job_fixed_bytes']+sum(math.ceil(old_known[c['variant'],c['opponent'],c['color']]['max_bytes']*1.25) for c in cards)
        assert job['all_raw_lease_bytes']==original
        job['all_raw_lease_bytes']=budget['per_job_fixed_bytes']+safety+sum(math.ceil(known[c['variant'],c['opponent'],c['color']]['max_bytes']*1.25) for c in cards)
        job['output_lease_bytes']=job['all_raw_lease_bytes']-spec['resource']['api_reserve_per_attempt_bytes']
        job['projected_seconds']=budget['per_job_fixed_seconds']+1.25*sum(known[c['variant'],c['opponent'],c['color']]['max_seconds'] for c in cards)
    spec.pop('inherited_primary_jobs',None)
    spec.update(campaign_id='r0_extra_rest_20261021',authorized_job_ids=[j['id'] for j in remaining],authorized_matches=438,
        new_native_matches=438,extra_plan_matches=440,performance_released=True,stop_after_phase='extra',
        user_authorization='2026-10-21: reserve logging safety, connect, run and fully recover remaining 438; no final ZIP or submission',
        inherited_completion_path=str((BASE/'completion.json').relative_to(ROOT)),inherited_completion_sha256=sha(BASE/'completion.json'),
        inherited_state_sha256=sha(BASE/'state.json'),inherited_primary_gate_sha256=sha(BASE/'gates/primary.json'),inherited_jobs=jobs,
        inherited_verified_matches=402,study_started_utc=oldstate['started_utc'],fixed_stage_deadlines=oldstate['stage_deadlines'],
        logging_safety_bytes_per_new_job=safety,logging_safety_budget_source_sha256=sha(BASE/'failure_root_cause.json'))
    assert sha(HERE/'gates/primary.json')==spec['inherited_primary_gate_sha256']
    from gates import resource_reservation
    states={j['id']:dict(attempts=[]) for j in spec['jobs']};states.update(jobs)
    reserve=resource_reservation(spec,states);assert reserve['fits']
    spec['resource']['original_forecast_bytes']=reserve['total_reserved_bytes']
    scenarios=[]
    for factor in (1.,1.25,1.5):
        lanes=[0.]*5
        for job in remaining:
            duration=budget['per_job_fixed_seconds']+factor*sum(known[c['variant'],c['opponent'],c['color']]['max_seconds'] for g in job['blocks'] for c in g)
            i=min(range(5),key=lanes.__getitem__);lanes[i]+=duration
        scenarios.append(dict(multiplier=factor,remaining_hours=max(lanes)/3600))
    deadline=spec['fixed_stage_deadlines']['confirmation'];hours_left=(datetime.fromisoformat(deadline)-datetime.now(timezone.utc)).total_seconds()/3600
    assert scenarios[1]['remaining_hours']<hours_left,'time forecast lacks remaining original deadline'
    save(HERE/'budget_review.json',dict(status='remaining_438_reserved_with_explicit_safety',at_utc=datetime.now(timezone.utc).isoformat(),
        source_budget_sha256=sha(DESIGN/'budget_report.json'),first_pair_completion_sha256=sha(BASE/'completion.json'),
        safety_bytes_per_new_job=safety,total_explicit_safety_bytes=safety*37,
        newly_measured_conditions=measured,updated_condition_maxima=list(known.values()),reservation=reserve,
        scenarios=scenarios,original_deadline_utc=deadline,deadline_hours_left_at_review=hours_left,
        note='failed358 raw held within retry reserve; no double counting; 1/2 measured seeds on heldout conditions are not confidence limits'))
    save(HERE/'campaign.json',spec)
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),
        sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},helpers_sha256=spec['helpers_sha256'],
        comparison_sha256=sha(DESIGN/'evaluate.py'),design_manifest_sha256=sha(DESIGN/'manifest.json'),
        base_manifest_sha256=sha(BASE/'build_manifest.json'),inherited_completion_sha256=sha(BASE/'completion.json'),budget_review_sha256=sha(HERE/'budget_review.json')))
    print('Inherited 402 verified cards; authorized remaining 438 / 37 jobs; 2MiB safety each; 42 native helpers unchanged; reserved',reserve['total_reserved_bytes'])

def notebook(spec,job,release,dest):
    nb=read(ROOT/'kaggle_nb/notebooks/reward_r1_cpu12_resource_retry1.ipynb')
    slim=copy.deepcopy(spec);slim['jobs']=[job];slim['release']=release
    slim['resource'].pop('prior_sources')
    first=nb['cells'][0]['source']
    first=first.replace("    assert set(RECOVERY_GATES)=={str(n) for n in JOB['requires']}, '前段のAPI原本回収後にrelease_job.pyで解除してください'",
        "    assert RECOVERY_GATES==SPEC['release']['recovery_gates']\n    assert SPEC['release']['stage_gate_passed'] and SPEC['release']['first_pair_gate_passed'] and SPEC['release']['resource_reserved']\n    save(OUT/'release.json',SPEC['release'])")
    first=first.replace("    assert RECOVERY_GATES == {'cpu_smoke_001':gate}","    assert RECOVERY_GATES['cpu_smoke_001'] == gate")
    first=first.replace('STARTED=time.monotonic(); DEADLINE=STARTED+28800',
        "STARTED=time.monotonic(); DEADLINE=min(STARTED+28800,STARTED+max(0,(datetime.fromisoformat(SPEC['release']['stage_deadline_utc'])-datetime.now(timezone.utc)).total_seconds()))")
    first=first.replace('shadow_only=True','shadow_only=False').replace('C0/R0/R1 cold診断。性能加算0。','固定C0/R0ペア。全API回収監査待ち。')
    helpers={p.name:p.read_text() for p in (HERE/'runtime').iterdir() if p.is_file()}
    values=dict(SPEC=slim,JOB=job,HELPER_FILES=helpers,RECOVERY_GATES=release['recovery_gates'])
    lines=first.splitlines(keepends=True);edits=[]
    for node in ast.parse(first).body:
        if isinstance(node,ast.Assign) and getattr(node.targets[0],'id',None) in values:
            name=node.targets[0].id
            edits.append((node.lineno-1,node.end_lineno,name+' = '+repr(values[name])+'\n'))
    for start,end,text in sorted(edits,reverse=True):lines[start:end]=[text]
    nb['cells'][0]['source']=''.join(lines)
    nb['cells'][3]['source']=nb['cells'][3]['source'].replace('CPU12 resource finished','R0 confirmation pair finished')
    for cell in nb['cells']:ast.parse(cell['source'],feature_version=(3,10))
    save(dest/'notebook.ipynb',nb);save(dest/'spec.json',slim);save(dest/'release.json',release)
    return slim


if __name__=='__main__':build()
