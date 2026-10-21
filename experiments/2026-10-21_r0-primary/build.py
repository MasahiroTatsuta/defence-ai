"""初回受理2カードと固定42helperを継承し、主400戦まで接続する。"""
import ast
import copy
from pathlib import Path
from common import HERE,ROOT,read,save,sha
BASE=ROOT/'experiments/2026-10-21_r0-confirmation'
DESIGN=ROOT/'experiments/2026-10-21_r0-confirmation-design'


def inherited():
    complete=read(BASE/'completion.json');state=read(BASE/'state.json')
    assert complete['status']=='first_pair_api_all_raw_and_independent_audit_passed'
    assert complete['verified_confirmation_cards']==2 and complete['unstarted_cards']==838
    assert complete['state_sha256']==sha(BASE/'state.json')
    assert complete['campaign_sha256']==sha(BASE/'campaign.json')
    assert complete['monitor_pids_all_exited'] and complete['running_or_recovery_pending']==0
    first=copy.deepcopy(state['jobs']['primary_001'])
    first['attempts']=[str((BASE/a).resolve()) for a in first['attempts']]
    first['accepted_attempt']=str((BASE/state['jobs']['primary_001']['accepted_attempt']).resolve())
    assert sha(Path(first['accepted_attempt'])/'job01/recovery_report.json')==first['accepted_report_sha256']
    return complete,state,first


def build():
    complete,oldstate,first=inherited()
    manifest=read(BASE/'build_manifest.json');spec=copy.deepcopy(read(BASE/'campaign.json'))
    assert manifest['campaign_sha256']==sha(BASE/'campaign.json')
    for name,pin in read(DESIGN/'manifest.json')['files_sha256'].items():assert sha(DESIGN/name)==pin
    for name,pin in spec['helpers_sha256'].items():assert sha(HERE/'runtime'/name)==pin
    primary=[j['id'] for j in spec['jobs'] if j['phase']=='primary']
    assert len(primary)==35 and sum(sum(map(len,j['blocks'])) for j in spec['jobs'] if j['phase']=='primary')==400
    spec.update(campaign_id='r0_primary_20261021',authorized_job_ids=primary,authorized_matches=400,
        new_native_matches=398,performance_released=True,stop_after_phase='primary',
        user_authorization='2026-10-21: connect, run and fully recover remaining 398 primary matches; do not run extra 440',
        inherited_completion_path=str((BASE/'completion.json').relative_to(ROOT)),inherited_completion_sha256=sha(BASE/'completion.json'),
        inherited_state_sha256=sha(BASE/'state.json'),inherited_first_job=first,
        study_started_utc=oldstate['started_utc'],fixed_stage_deadlines=oldstate['stage_deadlines'])
    spec['resource']['original_forecast_bytes']+=first['accepted_raw_bytes']-spec['jobs'][0]['all_raw_lease_bytes']
    save(HERE/'campaign.json',spec)
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),
        sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},helpers_sha256=spec['helpers_sha256'],
        comparison_sha256=sha(DESIGN/'evaluate.py'),design_manifest_sha256=sha(DESIGN/'manifest.json'),
        base_manifest_sha256=sha(BASE/'build_manifest.json')))
    print('Inherited 2 verified cards; authorized remaining 398 / 34 jobs; extra 440 held; all 42 native helpers unchanged')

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
