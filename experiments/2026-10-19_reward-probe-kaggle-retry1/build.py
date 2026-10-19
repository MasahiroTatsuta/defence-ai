"""D0最初2戦だけの4セルNotebook。既存CPU復元と固定GPU保存版の報酬ソースを接続。"""
import ast
import copy
import hashlib
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ORIGINAL = ROOT/'experiments/2026-10-19_reward-probe'


def read(p): return json.loads(Path(p).read_bytes())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,v): Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def main():
    if (HERE/'job01/execution.json').exists(): raise ValueError('allocated attempt cannot be rebuilt')
    core=HERE/'probe';core.mkdir(exist_ok=True)
    for p in ORIGINAL.glob('*.py'): shutil.copy2(p,core/p.name)
    shutil.copytree(ORIGINAL/'runtime',core/'runtime',dirs_exist_ok=True)
    # 分離CWDからも、SHA検査済みの報酬packageにだけ到達させる。
    p=core/'run_d0.py';s=p.read_text();old="str(work), str(HERE), str(runtime)"
    if s.count(old)!=1: raise ValueError('worker PYTHONPATH contract changed')
    p.write_text(s.replace(old,"str(work), str(base), str(HERE), str(runtime)"))
    binding=read(ORIGINAL/'binding.json')
    binding['probe_sources']={n:sha(core/n) for n in binding['probe_sources']}
    binding['preimplementation_commit']='efcec868'
    save(core/'binding.json',binding)
    plan=read(ORIGINAL/'plan.json');plan['reward_binding_sha256']=sha(core/'binding.json')
    save(core/'plan.json',plan)
    template=read(ROOT/'kaggle_nb/notebooks/timing_resume_j01.ipynb')
    helpers={p.name:p.read_text() for p in (core/'runtime').glob('*.py')}
    probe_files={str(p.relative_to(core)):p.read_text() for p in core.rglob('*') if p.is_file() and p.suffix in ('.py','.json')}
    saved=ROOT/'experiments/2026-10-17_gpu-pool-main/job01/recovered/files/gpu_pool_main_20261017T054846Z_7cf82a'
    inventory=read(saved/'inventory.json')
    source_pins={p.name:sha(p) for p in (saved/'module/r8_contest_sample').glob('*.py')}
    for name,pin in source_pins.items():
        if inventory['module/r8_contest_sample/'+name]['sha256']!=pin:raise ValueError('frozen reward module changed')
    spec=copy.deepcopy(read(ROOT/'experiments/2026-10-17_cpu-timing-resume/campaign.json'))
    job=dict(job=1,requires=[],run_prefix='reward_d0_retry1_',notebook='kaggle_nb/notebooks/reward_d0_retry1.ipynb',
             blocks=[plan['cards'][:2]],planned_matches=2)
    spec.update(phase='D0_reward_first_pair',jobs=[job],kernel_inputs=['masahirotatsuta/defence-ai226','masahirotatsuta/defence-ai270'],
        helpers_sha256={n:hashlib.sha256(v.encode()).hexdigest() for n,v in helpers.items()},
        probe_files_sha256={n:hashlib.sha256(v.encode()).hexdigest() for n,v in probe_files.items()},
        reward_module_sha256=source_pins,probe_binding_sha256=sha(core/'binding.json'),
        planned_matches=2,planned_full_matches=2,planned_cards=2,additional_diagnostic_matches=2,
        performance_samples_added=0,seeds=[26110100],monitor_hours=8,max_parallel=1,allowed_max_parallel=1,
        original_stage_started_utc=None,preimplementation_commit='efcec868',
        scope='D0 first H4 Red baseline/detail pair only; remaining six not authorized by this execution',
        user_authorization='2026-10-19 Kaggle connection, first two matches, continuous monitoring and all-output recovery',
        status='prepared_not_started')
    spec['campaign_id']='reward_d0_'+hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()[:20]
    save(HERE/'campaign.json',spec)
    first=template['cells'][0]['source'];first=first[first.index('import hashlib, json, os, shutil, sys, time, uuid, zipfile'):]
    first=first.replace('STARTED+14400','STARTED+18000')
    first=first.replace("stage_started_utc=SPEC['original_stage_started_utc']", "stage_started_utc=datetime.now(timezone.utc).isoformat()")
    first='\n'.join(line for line in first.splitlines() if not line.startswith('DEADLINE=min('))+'\n'
    marker="sys.path.insert(0,str(HELPERS))"
    extra="""PROBE=OUT/'probe'; PROBE.mkdir()
for name,content in PROBE_FILES.items():
    path=PROBE/name; path.parent.mkdir(parents=True,exist_ok=True); path.write_text(content)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==SPEC['probe_files_sha256'][name]
"""
    first=first.replace(marker,extra+marker)
    marker="    save(OUT/'inputs_checked.json',dict("
    at=first.index(marker)
    source="""    modules=[p.parent for p in find_inputs('/kaggle/input','R8ContestPyRewardSample01.py')
        if p.parent.name=='r8_contest_sample' and all((p.parent/n).is_file() and sha(p.parent/n)==h for n,h in SPEC['reward_module_sha256'].items())]
    assert len(modules)==1, 'fixed 270 reward package missing/ambiguous'
    (REPO/'r8_contest_sample').mkdir()
    for n,h in SPEC['reward_module_sha256'].items(): shutil.copy2(modules[0]/n,REPO/'r8_contest_sample'/n)
    save(OUT/'reward_module_source.json',dict(source=str(modules[0]),files=SPEC['reward_module_sha256']))
"""
    first=first[:at]+source+first[at:]
    first=first.replace('Timing resume','D0 reward first pair')
    second=template['cells'][1]['source']
    start=second.index("    run([PY,str(HELPERS/'check_output.py'),'prerequisites'")
    end=second.index("    state['status']='ready'",start)
    second=second[:start]+second[end:]
    third="""assert state['status']=='ready'
try:
    run([PY,'-B',str(PROBE/'run_d0.py'),'run','--base-repo',str(REPO),'--out',str(OUT/'run'),'--stage','first_pair'],
        OUT/'compare.log',timeout=10000,deadline=DEADLINE,cwd=REPO,env=env)
    state['status']='native_checked'
except BaseException as exc:
    state.update(status='failed',reason=str(exc));raise
finally:save(OUT/'summary.json',state)
"""
    fourth="""assert state['status']=='native_checked'
assert read(OUT/'run/state.json')['native_completed_matches']==2
state['status']='complete_pending_api_recovery';save(OUT/'summary.json',state)
inventory={str(p.relative_to(OUT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in OUT.rglob('*')
    if p.is_file() and p.name not in ('evidence_inventory.json','completion.json')}
save(OUT/'evidence_inventory.json',inventory)
save(OUT/'completion.json',dict(status='native_complete_pending_api_recovery',matches=2,
    inventory_sha256=sha(OUT/'evidence_inventory.json'),campaign_id=SPEC['campaign_id'],performance_samples_added=0))
print('D0 first pair complete; all-output recovery required:',OUT,flush=True)
"""
    cells=[f'RECOVERY_GATES = {{}}\nSPEC = {spec!r}\nJOB = {job!r}\nHELPER_FILES = {helpers!r}\nPROBE_FILES = {probe_files!r}\n'+first,second,third,fourth]
    for cell in cells:ast.parse(cell)
    notebook=dict(nbformat=4,nbformat_minor=5,metadata=template['metadata'],cells=[dict(cell_type='code',id=f'cell-{i}',metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)])
    save(ROOT/job['notebook'],notebook)
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),
        notebooks_sha256={job['notebook']:sha(ROOT/job['notebook'])},sources_sha256={},native_runs=0))
    print('D0 first 2 matches notebook prepared; no execution.')


if __name__=='__main__':main()
