"""既存の検査済み新版CPU runtimeを使う、adapter最初1対→残1対の4セルを生成。"""
import ast
import hashlib
import json
from pathlib import Path
from pool_data import read,save,sha,blocks

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PLAN=ROOT/'experiments/2026-10-16_pool-and-training-plan'
PRE=ROOT/'experiments/2026-10-16_nr1-behavior'


def inherited_helpers():
    nb=read(ROOT/'kaggle_nb/notebooks/nr1_behavior_phase2_j01.ipynb')
    tree=ast.parse(nb['cells'][0]['source'])
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and
        any(isinstance(t,ast.Name) and t.id=='HELPER_FILES' for t in n.targets))


def templates():
    tree=ast.parse((ROOT/'experiments/2026-10-16_loss-diagnostics-retry2/build_notebooks.py').read_text())
    return {n.targets[0].id:ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and
            isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('FIRST','SECOND')}


def build():
    if any(HERE.glob('job*/recovered')) or any(HERE.glob('job*/execution.json')):
        raise RuntimeError('do not rebuild after execution/preflight')
    verification=read(PLAN/'verification.json')
    for name,pin in verification['design_artifacts_sha256'].items():
        if sha(PLAN/name)!=pin: raise ValueError('preregistered design changed')
    spec=read(PRE/'campaign.json')
    helpers=inherited_helpers()
    own=('frozen_policy.py','training_adapter.py','pool_data.py','pool_worker.py','check_block.py','compare_cpu.py','check_output.py','cpu_runtime.py')
    for name in own: helpers[name]=(HERE/name).read_text()
    binding=dict(plan_commit='ead37ab',preimplementation_commit='eb90a52',plan_verification_sha256=sha(PLAN/'verification.json'),
                 c0_members=spec['l50_files'],trained={},authorized_stage=['T1','adapter_baseline'],prior_output_bytes=0,
                 adapter_source_sha256=sha(HERE/'frozen_policy.py'),
                 generator_source_sha256=read(PLAN/'source_manifest.json')['sources_sha256']['simulator/sample/scripts/R8Contest/HandyRLSample/handyrl/generation.py'])
    binding['binding_sha256']=hashlib.sha256(json.dumps(binding,sort_keys=True).encode()).hexdigest()
    save(HERE/'cpu_binding.json',binding)
    groups=blocks(PLAN/'cards.csv','T1','adapter_baseline')
    joblist=[dict(job=i,track='T1',stage='adapter_baseline',blocks=[group],binding_sha256=binding['binding_sha256'],
        max_parallel=1,requires_first_job_recovery=i>1,requires=[] if i==1 else [1],
        output_lease_bytes=1024**3,run_prefix=f'pool_adapter_j{i:02d}_',
        notebook=f'kaggle_nb/notebooks/pool_adapter_retry2_j{i:02d}.ipynb') for i,group in enumerate(groups,1)]
    spec=dict(spec,phase='pool_adapter',jobs=joblist,cpu_binding=binding,
        planned_cards=4,planned_matches=4,planned_full_matches=4,planned_cold_prefix=0,
        preimplementation_commit='eb90a52',preregistration_commit='ead37ab',
        primary='C0 original opponent vs FrozenL50 adapter strict neutrality; no performance selection',
        helpers_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in helpers.items()})
    spec.pop('binding',None);spec.pop('binding_sha256',None)
    spec['campaign_id']='pool_adapter_'+hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()[:20]
    save(HERE/'campaign.json',spec)
    base=templates()
    first=base['FIRST'].replace('phase1_started_utc','stage_started_utc').replace('Phase1','Pool adapter')
    first=first.replace("save(OUT/'campaign.json',SPEC);", "save(OUT/'cpu_binding.json',SPEC['cpu_binding']); save(OUT/'campaign.json',SPEC);")
    first=first.replace("len(JOB['cards'])","sum(map(len,JOB['blocks']))")
    first=first.replace('通常/記録の同CPU対、行動変更なし。','元C0相手/固定相手adapterの同CPU対。')
    second=base['SECOND'].replace("str(HELPERS/'verify_job.py')","str(HELPERS/'check_output.py','cpu_runtime.py')")
    third='''assert state['status']=='ready'
from datetime import datetime,timezone
save(OUT/'cpu_job.json',JOB)
command=[PY,str(HELPERS/'compare_cpu.py'),str(OUT/'cpu_job.json'),str(REPO),str(OUT/'run'),str(OUT/'cpu_binding.json'),
    '--stage-started-utc',state['stage_started_utc'],'--notebook-seconds-left',str(max(0,DEADLINE-time.monotonic()-120))]
if JOB['requires']: command+=['--first-recovery',str(OUT/'first_recovery.json')]
run(command,OUT/'compare.log',timeout=14000,deadline=DEADLINE,cwd=REPO,env=env)
state['status']='native_checked'
save(OUT/'summary.json',state)
'''
    fourth='''assert state['status']=='native_checked'
state['status']='complete_pending_api_recovery'
save(OUT/'summary.json',state)
run([PY,str(HELPERS/'check_output.py','cpu_runtime.py'),'complete',str(OUT)],OUT/'complete.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=env)
print('全原票の回収待ち:',OUT,flush=True)
'''
    notebooks={}
    for job in joblist:
        cells=[f'RECOVERY_GATES = {{}}\nSPEC = {spec!r}\nJOB = {job!r}\nHELPER_FILES = {helpers!r}\n'+first,second,third,fourth]
        for source in cells: ast.parse(source)
        nb=dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3'), language_info=dict(name='python',version='3.10')),cells=[dict(cell_type='code',id=f'cell-{i+1}',metadata={},
            execution_count=None,outputs=[],source=source) for i,source in enumerate(cells)])
        save(ROOT/job['notebook'],nb);notebooks[job['notebook']]=sha(ROOT/job['notebook'])
    save(HERE/'build_manifest.json',dict(plan_verification_sha256=sha(PLAN/'verification.json'),
        campaign_sha256=sha(HERE/'campaign.json'),binding_sha256=sha(HERE/'cpu_binding.json'),
        notebooks_sha256=notebooks,sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},
        inherited_notebook_sha256=sha(ROOT/'kaggle_nb/notebooks/nr1_behavior_phase2_j01.ipynb'),native_runs=0))
    print('Prepared 2 notebooks / 4 adapter matches, first pair only; no native/API/model load.')


if __name__=='__main__': build()
