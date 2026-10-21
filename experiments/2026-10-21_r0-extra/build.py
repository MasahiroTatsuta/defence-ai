"""主400戦の受理原票を継承し、追加440戦計画の初回2戦だけ接続する。"""
import ast
import copy
from pathlib import Path
from common import HERE,ROOT,read,save,sha
BASE=ROOT/'experiments/2026-10-21_r0-primary'
DESIGN=ROOT/'experiments/2026-10-21_r0-confirmation-design'


def inherited():
    complete=read(BASE/'completion.json');state=read(BASE/'state.json')
    assert complete['status']=='primary_400_api_all_raw_and_independent_audit_passed'
    assert complete['verified_matches']==400 and complete['primary_gate_status']=='passed'
    assert complete['unstarted_extra_matches']==440 and not state['active_attempts'] and not state['errors']
    assert complete['monitor_pids_all_exited'] and complete['running_or_recovery_pending']==0
    for key,name in [('state_sha256','state.json'),('campaign_sha256','campaign.json'),('gate_sha256','gates/primary.json'),('independent_rows_sha256','independent_rows.json')]:assert complete[key]==sha(BASE/name)
    assert read(BASE/'gates/primary.json')['status']=='passed'
    jobs={}
    for job in read(BASE/'campaign.json')['jobs']:
        item=state['jobs'][job['id']]
        if job['phase']=='extra':
            assert not item['attempts'];continue
        inherited=copy.deepcopy(item)
        inherited['attempts']=[str((BASE/a).resolve()) for a in item['attempts']]
        inherited['accepted_attempt']=str((BASE/item['accepted_attempt']).resolve())
        a=Path(inherited['accepted_attempt']);receipt=read(a/'job01/recovery_report.json')
        assert sha(a/'job01/recovery_report.json')==inherited['accepted_report_sha256']
        assert receipt['archive_inventory_sha256']==sha(a/'job01/recovered/inventory.json')
        assert receipt['verified_matches']==inherited['verified_matches']
        jobs[job['id']]=inherited
    assert len(jobs)==35 and sum(j['verified_matches'] for j in jobs.values())==400
    return complete,state,jobs


def build():
    complete,oldstate,jobs=inherited();base=read(BASE/'build_manifest.json');spec=copy.deepcopy(read(BASE/'campaign.json'))
    assert base['campaign_sha256']==sha(BASE/'campaign.json')
    for name,pin in read(DESIGN/'manifest.json')['files_sha256'].items():assert sha(DESIGN/name)==pin
    for name,pin in spec['helpers_sha256'].items():assert sha(HERE/'runtime'/name)==pin
    first=next(j for j in spec['jobs'] if j['phase']=='extra')
    assert first['id']=='extra_001' and sum(map(len,first['blocks']))==2
    failure=read(HERE/'failure_audit.json')
    assert failure['status']=='failed_originals_all_sha_and_saved_version_verified' and failure['accepted_performance_samples']==0
    assert failure['cards']==first['blocks'][0]
    assert failure['inventory_sha256']==sha(HERE/failure['attempt']/'job01/recovered/inventory.json')
    old_output=first['output_lease_bytes'];old_all_raw=first['all_raw_lease_bytes']
    # 計測出力の割当だけ増やす。全体5GiB/公式3秒/7.5GiB/1800秒は不変。
    first['output_lease_bytes']=128*1024**2
    first['all_raw_lease_bytes']=first['output_lease_bytes']+spec['resource']['api_reserve_per_attempt_bytes']
    spec['logging_reservation_repair']=dict(failure_audit_sha256=sha(HERE/'failure_audit.json'),failure_attempt=failure['attempt'],
        old_output_lease_bytes=old_output,old_all_raw_lease_bytes=old_all_raw,new_output_lease_bytes=first['output_lease_bytes'],
        new_all_raw_lease_bytes=first['all_raw_lease_bytes'],scope='first pair logging allocation only; global cap/native helpers/cards/weights/evaluation limits unchanged')
    spec.pop('inherited_first_job',None)
    spec.update(campaign_id='r0_extra_first_20261021',authorized_job_ids=[first['id']],authorized_matches=2,
        new_native_matches=2,extra_plan_matches=440,performance_released=True,stop_after_phase='extra_first_pair',
        user_authorization='2026-10-21: connect extra 440 plan and fully recover its first 2 matches; hold remaining 438',
        inherited_completion_path=str((BASE/'completion.json').relative_to(ROOT)),inherited_completion_sha256=sha(BASE/'completion.json'),
        inherited_state_sha256=sha(BASE/'state.json'),inherited_primary_gate_sha256=sha(BASE/'gates/primary.json'),inherited_primary_jobs=jobs,
        study_started_utc=oldstate['started_utc'],fixed_stage_deadlines=oldstate['stage_deadlines'])
    assert sha(HERE/'gates/primary.json')==spec['inherited_primary_gate_sha256']
    from gates import resource_reservation
    states={j['id']:dict(attempts=[]) for j in spec['jobs']};states.update(jobs)
    spec['resource']['original_forecast_bytes']=resource_reservation(spec,states)['total_reserved_bytes']
    save(HERE/'campaign.json',spec)
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),
        sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},helpers_sha256=spec['helpers_sha256'],
        comparison_sha256=sha(DESIGN/'evaluate.py'),design_manifest_sha256=sha(DESIGN/'manifest.json'),
        base_manifest_sha256=sha(BASE/'build_manifest.json'),primary_completion_sha256=sha(BASE/'completion.json')))
    print('Inherited 400 verified cards; authorized first extra pair 2; remaining 438 held; all 42 native helpers unchanged')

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
