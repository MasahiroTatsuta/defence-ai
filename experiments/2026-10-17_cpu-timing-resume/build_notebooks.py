"""通常/詳細計時2戦→全回収→未着手BM赤3戦。旧18戦の失敗は置換しない。"""
import ast,hashlib,json
from pathlib import Path
from pool_data import read,save,sha
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
OLD=ROOT/'experiments/2026-10-17_cpu-trained-smoke-retry1'

def build():
    if any(HERE.glob('job*/execution.json')):raise ValueError('already allocated; do not rebuild')
    old=read(OLD/'campaign.json');spec=dict(old);binding=old['cpu_binding'];save(HERE/'cpu_binding.json',binding)
    firstgate=read(OLD/'job01/recovery_report.json');failed=read(ROOT/'experiments/2026-10-17_cpu-trained-smoke-recovery/job03_failure_audit.json')
    template=read(ROOT/'kaggle_nb/notebooks/trained_cpu_smoke_retry1_j01.ipynb')
    helpers=next(ast.literal_eval(n.value) for n in ast.parse(template['cells'][0]['source']).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='HELPER_FILES' for t in n.targets))
    for file in HERE.glob('*.py'):
        if file.name not in ('launch.py','recover.py','watch.py','build_notebooks.py','verify_local.py','release_job.py','poll.py'):helpers[file.name]=file.read_text()
    original=old['jobs'][2]['blocks'][0][0];pair=[]
    for i,role in enumerate(('baseline','profile'),1):
        pair.append(dict(original,card_id=original['card_id']+'_timing_'+role,block_id='timing_C0_mirror_Blue_26101801',position=i,block_size=2,timing_role=role))
    stage=firstgate['stage_started_utc']
    jobs=[dict(job=i,track='T1',stage='trained_weight_diagnostic',kind=kind,blocks=groups,
        binding_sha256=binding['binding_sha256'],requires_first_job_recovery=i==2,requires=[] if i==1 else [1],
        output_lease_bytes=256*1024**2,stage_started_utc=stage,max_parallel=1,
        run_prefix=f'timing_resume_j{i:02d}_',notebook=f'kaggle_nb/notebooks/timing_resume_j{i:02d}.ipynb')
        for i,kind,groups in ((1,'timing_pair',[pair]),(2,'remaining_three',[failed['unstarted_cards']]))]
    spec.update(phase='timing_resume',jobs=jobs,planned_matches=5,planned_full_matches=5,planned_cards=5,
        original_eighteen_matches_added=3,additional_diagnostic_matches=2,performance_samples_added=0,
        previous_first_gate=firstgate,previous_binding_file_sha256=sha(Path(firstgate['run_root'])/'cpu_binding.json'),
        legacy_check_output_sha256=sha(HERE/'legacy_check_output.py'),original_stage_started_utc=stage,
        kernel_inputs=old['kernel_inputs']+[firstgate['kernel_ref']],monitor_hours=24,max_parallel=1,allowed_max_parallel=1,
        user_authorization='2026-10-17 diagnose first-action time, confirm resume, start remaining three; continue until a submission ZIP',
        original_274_kept_failed=True,original_failed_cards_retried_for_success=False,
        helpers_sha256={n:hashlib.sha256(v.encode()).hexdigest() for n,v in helpers.items()},
        preimplementation_commit='3d0ea8bd',status='prepared_not_started')
    spec['campaign_id']='timing_resume_'+hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()[:20];save(HERE/'campaign.json',spec)
    source=template['cells'][0]['source'];source=source[source.index('import hashlib, json, os, shutil, sys, time, uuid, zipfile'):]
    source=source.replace("stage_started_utc=RECOVERY_GATES.get('1',{}).get('stage_started_utc',datetime.now(timezone.utc).isoformat())", "stage_started_utc=SPEC['original_stage_started_utc']")
    source=source.replace('Trained CPU smoke','Timing resume')
    second=template['cells'][1]['source'];fourth=template['cells'][3]['source']
    hashes={}
    for job in jobs:
        if job['kind']=='timing_pair':
            third="""assert state['status']=='ready'
save(OUT/'cpu_job.json',JOB)
run([PY,str(HELPERS/'diagnose.py'),str(OUT/'cpu_job.json'),str(REPO),str(OUT/'run'),str(OUT/'cpu_binding.json')],OUT/'compare.log',timeout=10000,deadline=DEADLINE,cwd=REPO,env=env)
state['status']='native_checked';save(OUT/'summary.json',state)
"""
        else:third=template['cells'][2]['source']
        cells=['RECOVERY_GATES = {}\n'+f'SPEC = {spec!r}\nJOB = {job!r}\nHELPER_FILES = {helpers!r}\n'+source,second,third,fourth]
        for c in cells:ast.parse(c)
        nb=dict(nbformat=4,nbformat_minor=5,metadata=template['metadata'],cells=[dict(cell_type='code',id=f'cell-{i+1}',metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)])
        save(ROOT/job['notebook'],nb);hashes[job['notebook']]=sha(ROOT/job['notebook'])
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),binding_sha256=sha(HERE/'cpu_binding.json'),notebooks_sha256=hashes,
        sources_sha256={f.name:sha(f) for f in HERE.glob('*.py') if f.name!='verify_local.py'},native_runs=0))
    print('Prepared diagnostic pair2 then exact unstarted triple3; legacy worker/3s unchanged, original failure retained.')
if __name__=='__main__':build()
