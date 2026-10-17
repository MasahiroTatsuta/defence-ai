"""所有ソースを圧縮同梱する4セルGPU本学習Notebook。実行開始後は再生成しない。"""
import ast
import base64
import hashlib
import io
import json
from pathlib import Path
import zipfile
from io_utils import read,save,sha

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PLAN=ROOT/'experiments/2026-10-16_pool-and-training-plan'
CPU=ROOT/'experiments/2026-10-17_pool-runtime-retry4'

FIRST='''import base64,hashlib,io,json,os,shutil,subprocess,sys,time,uuid,zipfile
from datetime import datetime,timezone
from pathlib import Path
STARTED=time.monotonic();DEADLINE=STARTED+SPEC['execution_budget_seconds']-60
OUT=Path('/kaggle/working')/('gpu_pool_main_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:6]);OUT.mkdir()
raw=base64.b64decode(ARCHIVE)
assert hashlib.sha256(raw).hexdigest()==SPEC['archive_sha256']
with zipfile.ZipFile(io.BytesIO(raw)) as archive:
    for name in archive.namelist():
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
    archive.extractall(OUT)
HELPERS=OUT/'helpers';REPO=OUT/'repo';sys.path.insert(0,str(HELPERS))
from io_utils import read,save,sha
from artifacts import find_inputs,extract_zip
from distribution import select_distribution
from runtime import run
from check_output import verify as verify_adapter
state=dict(status='preparing',mode='main',main_started=False,performance_samples_added=0)
save(OUT/'campaign.json',SPEC);save(OUT/'summary.json',state)
try:
    from input_gate import verify_smoke_input
    prior=read(OUT/'main_recovery_gate.json')
    receipts=[p for p in find_inputs('/kaggle/input','smoke_verification.json') if sha(p)==prior['receipt_sha256']]
    assert len(receipts)==1
    save(OUT/'prior_gpu_input_check.json',verify_smoke_input(receipts[0].parent,prior))
    cpu=read(OUT/'adapter_campaign.json')
    for job,gate in zip(cpu['jobs'],SPEC['adapter_gates']):
        receipts=[p for p in find_inputs('/kaggle/input','pool_receipt.json') if sha(p)==gate['receipt_sha256']]
        assert len(receipts)==1
        checked=verify_adapter(receipts[0].parent,cpu,job)
        assert checked['verified_matches']==2 and gate['status']=='api_and_all_files_verified'
    DIST=select_distribution('/kaggle/input',read(OUT/'distribution.json'))
    sources=[p for p in find_inputs('/kaggle/input','learner50_20261014_candidate.zip') if sha(p)==SPEC['c0_zip_sha256']]
    assert sources
    extract_zip(sources[0],REPO/'C0',SPEC['c0_members'],SPEC['c0_zip_sha256'])
    gpus=subprocess.check_output(['nvidia-smi','--query-gpu=name,uuid','--format=csv,noheader'],text=True,timeout=30).strip().splitlines()
    assert gpus and all('T4' in s for s in gpus)
    GPU_UUID=gpus[0].split(',')[1].strip()
    save(OUT/'gpu_topology.json',dict(available=gpus,selected_uuid=GPU_UUID,concurrent_gpu_limit=1))
    state['status']='inputs_checked'
except BaseException as exc:
    state.update(status='failed',reason=str(exc));raise
finally:save(OUT/'summary.json',state)
print('GPU本学習の保存先:',OUT,flush=True)
'''
SECOND='''assert state['status']=='inputs_checked'
try:
    VENV=Path('/tmp')/('pool_gpu_'+OUT.name);PY=str(VENV/'bin/python')
    env=dict(os.environ,CUDA_VISIBLE_DEVICES=GPU_UUID,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',
        PYTHONDONTWRITEBYTECODE='1',MPLBACKEND='Agg',TF_FORCE_GPU_ALLOW_GROWTH='true',
        PYTHONPATH=os.pathsep.join([str(REPO),str(OUT/'module'),str(HELPERS)]),
        POOL_BINDING=str(OUT/'binding.json'),POOL_C0_WEIGHT=str(REPO/'C0/model.pth'),POOL_GPU_UUID=GPU_UUID,POOL_OUTPUT_DIR=str(OUT))
    env.pop('PIP_CONSTRAINT',None);env.pop('PIP_REQUIREMENT',None)
    run(['bash',str(HELPERS/'setup_gpu.sh'),str(VENV),str(DIST),str(OUT/'constraints.txt')],OUT/'setup.log',
        timeout=3600,deadline=DEADLINE,cwd=REPO,env=env)
    run([PY,str(HELPERS/'environment_check.py'),str(OUT),str(DIST)],OUT/'environment.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=env)
    state['status']='environment_checked'
except BaseException as exc:
    state.update(status='failed',reason=str(exc));raise
finally:save(OUT/'summary.json',state)
'''
THIRD='''assert state['status']=='environment_checked'
try:
    run([PY,str(HELPERS/'prepare.py'),str(OUT)],OUT/'prepare.log',timeout=120,deadline=DEADLINE,cwd=REPO,env=env)
    save(OUT/'smoke_clock.json',dict(t0=time.monotonic()))
    test_env=dict(env,H4_DIAGNOSTIC_DIR=str(OUT/'selftest'))
    run([PY,str(HELPERS/'selftest_extra.py'),str(OUT/'selftest')],OUT/'selftest.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=test_env)
    assert read(OUT/'selftest/selftest.json')['status']=='passed'
    state['status']='ready'
except BaseException as exc:
    state.update(status='failed',reason=str(exc));raise
finally:save(OUT/'summary.json',state)
'''
FOURTH='''assert state['status']=='ready'
try:
    # 累計8hの残り。新疎通後に各ready最大2分/3h×2/drain計10分/検査20分を確保する。
    assert DEADLINE-time.monotonic()>2*(120+10800+300)+1200+60
    state['status']='smoke_running';save(OUT/'summary.json',state)
    remaining=SPEC['gpu_budget']['smoke_remaining_seconds']-(time.monotonic()-read(OUT/'smoke_clock.json')['t0'])
    run([PY,str(HELPERS/'run_pair.py'),str(OUT),'smoke',str(DEADLINE)],OUT/'smoke.log',timeout=remaining,deadline=DEADLINE-600,cwd=REPO,env=env)
    cpu_env=dict(env,CUDA_VISIBLE_DEVICES='')
    run([PY,str(HELPERS/'verify_training.py'),str(OUT),'smoke'],OUT/'verification.log',timeout=600,deadline=DEADLINE,cwd=REPO,env=cpu_env)
    assert read(OUT/'smoke_verification.json')['status']=='passed'
    assert DEADLINE-time.monotonic()>2*(120+10800+300)+1200+30
    state.update(status='main_running',main_started=True);save(OUT/'summary.json',state)
    run([PY,str(HELPERS/'run_pair.py'),str(OUT),'main',str(DEADLINE)],OUT/'main.log',timeout=DEADLINE-time.monotonic()-1200,deadline=DEADLINE-1200,cwd=REPO,env=env)
    run([PY,str(HELPERS/'verify_training.py'),str(OUT),'main'],OUT/'main_verification.log',timeout=1200,deadline=DEADLINE,cwd=REPO,env=cpu_env)
    assert read(OUT/'main_verification.json')['status']=='passed'
    assert read(OUT/'candidate_pair.json')['status']=='passed'
    assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<1024**3
    state.update(status='passed_pending_api_recovery',main_started=True)
except BaseException as exc:
    state.update(status='failed',reason=str(exc));raise
finally:
    state['elapsed_seconds']=time.monotonic()-STARTED;save(OUT/'summary.json',state)
    save(OUT/'inventory.json',{str(p.relative_to(OUT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in OUT.rglob('*') if p.is_file() and p.name!='inventory.json'})
    print('GPU本学習結果:',state['status'],OUT,flush=True)
'''

def build():
    if (HERE/'job01/execution.json').exists():raise RuntimeError('do not rebuild after preflight')
    plan=read(PLAN/'verification.json')
    for name,pin in plan['design_artifacts_sha256'].items():
        if sha(PLAN/name)!=pin:raise ValueError('preregistered design changed')
    source=read(PLAN/'source_manifest.json');files={}
    base=ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample'
    for p in (base/'handyrl').rglob('*.py'):
        if '__pycache__' not in p.parts:files['repo/'+str(p.relative_to(base))]=p.read_bytes()
    for p in (base/'configs').glob('*.json'):files['repo/configs/'+p.name]=p.read_bytes()
    for name in ('main.py','R8_contest_open_sample_S_phase2.yaml'):files['repo/'+name]=(base/name).read_bytes()
    module=ROOT/'simulator/sample/modules/r8_contest_sample/r8_contest_sample'
    for p in module.glob('*.py'):files['module/r8_contest_sample/'+p.name]=p.read_bytes()
    nb=read(ROOT/'kaggle_nb/notebooks/pool_adapter_retry4_j01.ipynb')
    old_helpers=next(ast.literal_eval(n.value) for n in ast.parse(nb['cells'][0]['source']).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='HELPER_FILES' for t in n.targets))
    for name in ('runtime.py','artifacts.py','evidence.py','check_output.py','pool_data.py'):files['helpers/'+name]=old_helpers[name].encode()
    for name in ('training_adapter.py','frozen_policy.py','cpu_runtime.py'):files['helpers/'+name]=(CPU/name).read_bytes()
    for name in ('numeric_diagnostics.py','patch_training.py','selftest_gpu.py'):files['helpers/'+name]=(ROOT/'experiments/2026-09-29_h4-numeric-diagnostics'/name).read_bytes()
    files['helpers/distribution.py']=(ROOT/'kaggle_nb/distribution.py').read_bytes()
    own=('io_utils.py','configure.py','pool_models.py','pool_hooks.py','patch_runtime.py','launch_arm.py','environment_check.py','verify_training.py','prepare.py','run_pair.py','setup_gpu.sh','selftest_extra.py','retention.py','control_contract.py','input_gate.py','arm_runner.py')
    for name in own:files['helpers/'+name]=(HERE/name).read_bytes()
    with zipfile.ZipFile(ROOT/source['archives']['H4']['path']) as z:
        for name,pin in source['archives']['H4']['members'].items():
            data=z.read(name)
            if hashlib.sha256(data).hexdigest()!=pin:raise ValueError('H4 changed')
            files['repo/H4/'+name]=data
    handy={n:hashlib.sha256(files['repo/handyrl/'+n]).hexdigest() for n in ('train.py','worker.py','ReplayBuffer.py','envs/ASRC/ASRCAISim1.py')}
    if handy['train.py']!=source['sources_sha256'][str((base/'handyrl/train.py').relative_to(ROOT))]:raise ValueError('training baseline changed')
    binding=dict(c0_members=source['archives']['C0']['members'],h4_members=source['archives']['H4']['members'],
        initial_weight_sha256=source['archives']['C0']['members']['model.pth'],plan_verification_sha256=sha(PLAN/'verification.json'),
        handyrl_original_sha256=handy,generator_source_sha256=source['sources_sha256'][str((base/'handyrl/generation.py').relative_to(ROOT))],
        payload_sha256={k:hashlib.sha256(v).hexdigest() for k,v in files.items()})
    def data(name,value):files[name]=(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    data('binding.json',binding);data('adapter_campaign.json',read(CPU/'campaign.json'))
    gate=read(ROOT/'experiments/2026-10-17_gpu-pool-launcher-retry3/job01/recovery_report.json')
    if gate['status']!='api_and_all_files_verified' or gate['verified_matches']!=8:raise ValueError('previous GPU smoke not recovered')
    data('main_recovery_gate.json',gate);data('storage_policy.json',read(HERE/'storage_policy.json'))
    for name in ('training_spec.json','reward_spec.json'):data(name,read(PLAN/name))
    data('distribution.json',source['distribution'])
    quota_path=ROOT/'experiments/2026-10-17_gpu-pool-launcher-retry3/quota_after.json'
    baseline_path=ROOT/'experiments/2026-10-17_gpu-pool-launcher/job01/preflight/quota.json'
    seconds=lambda d:d.get('seconds',0)+d.get('nanos',0)/1e9
    quota=read(quota_path);baseline=read(baseline_path)
    prior=seconds(quota['gpuQuota']['timeUsed'])-seconds(baseline['gpuQuota']['timeUsed'])
    if prior<0 or quota['quotaRefreshTime']!=baseline['quotaRefreshTime']:raise ValueError('GPU quota accounting reset')
    budget=dict(total_seconds=28800,already_used_seconds=prior,remaining_seconds=int(28800-prior),
        quota_refresh=quota['quotaRefreshTime'],observed_quota_used_seconds=seconds(quota['gpuQuota']['timeUsed']),
        baseline_sha256=sha(baseline_path),observed_sha256=sha(quota_path),readiness_seconds_per_arm=120,
        main_seconds_per_arm=10800,drain_seconds_per_arm=300)
    # 前回合格の疎通全体と、旧失敗で実barrierを通過した時間も30分枠から差し引く。
    smoke_path=Path(gate['run_root'])/'smoke_processes.json'
    prior_smoke=read(smoke_path)['elapsed_seconds'];smoke_sources={str(smoke_path.relative_to(ROOT)):sha(smoke_path)}
    for runtime in ('2026-10-17_gpu-pool-launcher-retry1','2026-10-17_gpu-pool-launcher-retry2'):
        paths=list((ROOT/'experiments'/runtime/'job01/recovered/files').glob('gpu_pool_smoke_*/smoke/A/process_end.json'))
        if len(paths)!=1:raise ValueError('missing failed GPU timing evidence')
        prior_smoke+=read(paths[0])['elapsed_seconds'];smoke_sources[str(paths[0].relative_to(ROOT))]=sha(paths[0])
    budget.update(prior_smoke_seconds=prior_smoke,smoke_remaining_seconds=int(1800-prior_smoke),smoke_timing_sources=smoke_sources)
    if budget['smoke_remaining_seconds']<=0:raise ValueError('GPU smoke stage budget exhausted')
    data('gpu_budget.json',budget)
    files['constraints.txt']=b'numpy==1.26.4\ntorch==2.7.0\nray==2.46.0\npandas==2.1.4\nscikit-learn==1.6.1\nlightgbm==4.5.0\nopencv-python-headless==4.11.0.86\nprotobuf==4.25.8\ntyping-extensions==4.15.0\n'
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for name,value in sorted(files.items()):z.writestr(name,value)
    archive=buffer.getvalue();gates=[read(CPU/f'job{i:02d}/recovery_report.json') for i in (1,2)]
    spec=dict(kind='gpu_pool_main',mode='main',gpu_image=read(PLAN/'training_spec.json')['gpu_image_reference'],
        dataset='masahirotatsuta/asrc-simulator-v110-20261012',kernel_inputs=[g['kernel_ref'] for g in gates]+[gate['kernel_ref']],
        adapter_gates=gates,c0_zip_sha256=source['archives']['C0']['sha256'],c0_members=source['archives']['C0']['members'],
        archive_sha256=hashlib.sha256(archive).hexdigest(),notebook='kaggle_nb/notebooks/gpu_pool_main.ipynb',notebook_seconds=budget['remaining_seconds'],execution_budget_seconds=budget['remaining_seconds'],gpu_budget=budget,
        native_smoke_before_main=True,main_seconds_per_arm=10800,drain_seconds_per_arm=300,storage_policy_sha256=sha(HERE/'storage_policy.json'))
    save(HERE/'campaign.json',spec);save(HERE/'binding.json',binding)
    first='SPEC = '+repr(spec)+'\nARCHIVE = '+repr(base64.b64encode(archive).decode())+'\n'+FIRST
    cells=[first,SECOND,THIRD,FOURTH]
    for cell in cells:ast.parse(cell)
    nb=dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3'),language_info=dict(name='python',version='3.10')),
        cells=[dict(cell_type='code',id=f'gpu-cell-{i+1}',metadata={},execution_count=None,outputs=[],source=cell) for i,cell in enumerate(cells)])
    save(ROOT/spec['notebook'],nb)
    save(HERE/'build_manifest.json',dict(sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},
        setup_sha256=sha(HERE/'setup_gpu.sh'),storage_policy_sha256=sha(HERE/'storage_policy.json'),notebook_sha256=sha(ROOT/spec['notebook']),campaign_sha256=sha(HERE/'campaign.json'),binding_sha256=sha(HERE/'binding.json')))
    print('GPU main Notebook prepared:',len(archive),'compressed payload bytes; 4 cells; no native/API execution')

if __name__=='__main__':build()
