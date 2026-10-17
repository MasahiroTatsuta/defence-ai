"""凍結済み18カードとGPU候補証明書からCPUの4セルを生成。ローカルML importなし。"""
import ast
import hashlib
from pathlib import Path
from pool_data import read,save,sha,blocks,jobs,certificate
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PLAN=ROOT/'experiments/2026-10-16_pool-and-training-plan'
PRIOR=ROOT/'experiments/2026-10-17_pool-runtime-retry4'

def inherited_helpers():
    nb=read(ROOT/'kaggle_nb/notebooks/pool_adapter_retry4_j01.ipynb')
    return next(ast.literal_eval(n.value) for n in ast.parse(nb['cells'][0]['source']).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='HELPER_FILES' for t in n.targets))

def build():
    if any(HERE.glob('job*/execution.json')): raise RuntimeError('do not rebuild after allocation')
    v=read(PLAN/'verification.json')
    for name,pin in v['design_artifacts_sha256'].items():
        if sha(PLAN/name)!=pin: raise ValueError('frozen design changed')
    spec=read(PRIOR/'campaign.json');members=spec['l50_files'];weights=read(ROOT/'experiments/2026-10-17_gpu-main-recovery/weights_manifest.json')
    gpu_audit=read(ROOT/'experiments/2026-10-17_gpu-main-recovery/audit.json')
    if gpu_audit['status']!='passed': raise ValueError('GPU independent audit not passed')
    trained={}
    for arm,item in weights.items():
        path=ROOT/item['certificate'];cert=read(path)
        bound=certificate(path,arm,dict(initial_weight_sha256=members['model.pth']),sha(PLAN/'verification.json'),members)
        if sha(ROOT/item['path'])!=cert['sha256']: raise ValueError('local checkpoint copy mismatch')
        bound.pop('checkpoint_path');bound['certificate']=cert
        trained[arm]=bound
    binding=dict(plan_commit='ead37ab',preimplementation_commit='33608ec7',
        plan_verification_sha256=sha(PLAN/'verification.json'),c0_members=members,trained=trained,
        authorized_stage=['T1','trained_weight_diagnostic'],prior_output_bytes=16089776+6863054,
        gpu_audit_sha256=sha(ROOT/'experiments/2026-10-17_gpu-main-recovery/audit.json'),
        weights_manifest_sha256=sha(ROOT/'experiments/2026-10-17_gpu-main-recovery/weights_manifest.json'),
        repair_preregistration_sha256=sha(ROOT/'experiments/2026-10-17_cpu-trained-smoke/repair_preregistration.json'),
        only_candidate_package_change='model.pth plus matching checkpoint.json integrity metadata',frozen_opponent='original submitted C0 CpuPolicy')
    import json
    binding['binding_sha256']=hashlib.sha256(json.dumps(binding,sort_keys=True).encode()).hexdigest();save(HERE/'cpu_binding.json',binding)
    groups=blocks(PLAN/'cards.csv','T1','trained_weight_diagnostic')
    if len(groups)!=6 or sum(map(len,groups))!=18 or {c['seed'] for g in groups for c in g}!={26101801}: raise ValueError('not fixed eighteen cards')
    schedule=[[groups[0]]]+jobs(groups[1:]);assert list(map(lambda gs:sum(map(len,gs)),schedule))==[3,6,6,3]
    joblist=[dict(job=i,track='T1',stage='trained_weight_diagnostic',blocks=group,binding_sha256=binding['binding_sha256'],max_parallel=4,
        requires_first_job_recovery=i>1,requires=[] if i==1 else [1],
        output_lease_bytes=(2*1024**3-binding['prior_output_bytes'])//4,run_prefix=f'trained_cpu_retry1_j{i:02d}_',
        notebook=f'kaggle_nb/notebooks/trained_cpu_smoke_retry1_j{i:02d}.ipynb') for i,group in enumerate(schedule,1)]
    helpers=inherited_helpers()
    for name in ('pool_data.py','pool_worker.py','check_block.py','compare_cpu.py','check_output.py','cpu_runtime.py','frozen_policy.py','training_adapter.py'):
        helpers[name]=(HERE/name).read_text()
    spec.update(phase='trained_cpu_smoke',cpu_binding=binding,jobs=joblist,planned_cards=18,planned_matches=18,planned_full_matches=18,planned_cold_prefix=0,
        preimplementation_commit='33608ec7',preregistration_commit='ead37ab',primary='cold practical-limit diagnostics only; performance samples zero',
        kernel_inputs=[spec['kernel_input'],'masahirotatsuta/defence-ai270'],
        allowed_max_parallel=4,max_parallel=4,monitor_hours=24,new_planned_matches=18,seeds=[26101801],
        helpers_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in helpers.items()},
        gpu_recovery_inventory_sha256=sha(ROOT/'experiments/2026-10-17_gpu-pool-main/job01/recovered/archive_inventory.json'),
        status='prepared_not_started',performance_samples_added=0)
    spec['campaign_id']='trained_cpu_smoke_'+hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()[:20];save(HERE/'campaign.json',spec)
    base=read(ROOT/'kaggle_nb/notebooks/pool_adapter_retry4_j01.ipynb')
    old=base['cells'][0]['source'];start=old.index('import hashlib, json, os, shutil, sys, time, uuid, zipfile')
    first=old[start:].replace('Pool adapter','Trained CPU smoke').replace('元C0相手/固定相手adapterの同CPU対。','C0/A/B cold診断。性能加算0。')
    second=base['cells'][1]['source'];third=base['cells'][2]['source'];fourth=base['cells'][3]['source']
    notebooks={}
    for job in joblist:
        cells=['RECOVERY_GATES = {}\n'+f'SPEC = {spec!r}\nJOB = {job!r}\nHELPER_FILES = {helpers!r}\n'+first,second,third,fourth]
        for s in cells: ast.parse(s)
        nb=dict(nbformat=4,nbformat_minor=5,metadata=base['metadata'],cells=[dict(cell_type='code',id=f'cell-{i+1}',metadata={},execution_count=None,outputs=[],source=s) for i,s in enumerate(cells)])
        save(ROOT/job['notebook'],nb);notebooks[job['notebook']]=sha(ROOT/job['notebook'])
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),binding_sha256=sha(HERE/'cpu_binding.json'),
        notebooks_sha256=notebooks,sources_sha256={p.name:sha(p) for p in HERE.glob('*.py') if p.name!='verify_local.py'},
        inherited_notebook_sha256=sha(ROOT/'kaggle_nb/notebooks/pool_adapter_retry4_j01.ipynb'),native_runs=0))
    print('Prepared 4 Notebooks / 18 fixed diagnostics (3 then 6/6/3). No native/model/API execution.')
if __name__=='__main__':build()
