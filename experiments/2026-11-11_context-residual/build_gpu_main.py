"""Bound one-T4 smoke/main notebooks. No POST here."""
import ast,base64,gzip,json
from pathlib import Path
from common import HERE,ROOT,read,save,sha

GPU_SOURCE=ROOT/'experiments/2026-11-02_pmix-gpu2-release'
NATIVE_SOURCE=ROOT/'experiments/2026-11-06_v120-native-source'
PERF=ROOT/'experiments/2026-11-06_v120-resource-performance'

FIRST='''import base64,hashlib,json,os,shutil,subprocess,sys,time,zipfile
from pathlib import Path
from datetime import datetime,timezone
START=time.monotonic();DEADLINE=min(START+SPEC['lease_seconds']-45,START+(datetime.fromisoformat(SPEC['absolute_deadline'])-datetime.now(timezone.utc)).total_seconds())
OUT=Path('/kaggle/working')/SPEC['run_name'];OUT.mkdir(exist_ok=False)
RUNTIME=Path('/tmp')/SPEC['run_name'];sys.dont_write_bytecode=True
print('OUT',datetime.now(timezone.utc).isoformat(),'residual GPU actual start',SPEC['mode'],flush=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\\n')
def snapshot(status):
 write(OUT/'summary.json',dict(status=status,mode=SPEC['mode'],notebook_elapsed_seconds=time.monotonic()-START,performance_samples_added=0))
 write(OUT/'evidence_inventory.json',{str(p.relative_to(OUT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in OUT.rglob('*') if p.is_file() and p.name not in ('evidence_inventory.json','completion.json')})
 write(OUT/'completion.json',dict(status=status,inventory_sha256=sha(OUT/'evidence_inventory.json')))
namespace={};exec(SHARED_SOURCE,namespace)
# Inode-aware Input discovery is also used by the verified original Source.
findns={};exec(ARTIFACTS,findns);find_inputs=findns['find_inputs']
hits=[p for p in find_inputs('/kaggle/input','pmix_sources.zip') if sha(p)==REFERENCE['archive']['sha256']];assert len(hits)==1
namespace['install_bundle'](hits[0],REFERENCE,RUNTIME,OUT/'source_receipt.json')
HELPERS=RUNTIME/'helpers';REPO=RUNTIME/'repo'
for n,b in OVERLAY.items():
 data=base64.b64decode(b);assert hashlib.sha256(data).hexdigest()==OVERLAY_SHA[n]
 p=RUNTIME/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
for item in (str(HELPERS),str(RUNTIME)):sys.path.insert(0,item)
from runtime import run
from distribution import select_distribution
from c0_reference import install
install('/kaggle/input',RUNTIME/'C0_reference',C0_REFERENCE)
for n,pin in read(RUNTIME/'binding.json')['c0_members'].items():
 if n!='model.pth':assert sha(REPO/'C0'/n)==pin,n
shutil.copy2(RUNTIME/'C0_reference/model.pth',REPO/'C0/model.pth')
hits=[p for p in find_inputs('/kaggle/input','SwitchResidual_zero.zip') if sha(p)==ZERO['zip_sha256']];assert len(hits)==1
package=RUNTIME/'SubmissionAgent';package.mkdir()
with zipfile.ZipFile(hits[0]) as z:
 assert len(z.namelist())==14 and set(z.namelist())==set(ZERO['members_sha256']) and z.testzip() is None
 for n,h in ZERO['members_sha256'].items():
  assert Path(n).name==n;data=z.read(n);assert hashlib.sha256(data).hexdigest()==h;(package/n).write_bytes(data)
(RUNTIME/'initial').mkdir();shutil.copy2(package/'model.pth',RUNTIME/'initial/model.pth');shutil.copy2(package/'model_config.json',RUNTIME/'initial/model_config.json')
write(RUNTIME/'model_contract.json',CONTRACT);write(RUNTIME/'distribution_v120.json',DISTRIBUTION)
assert sha(RUNTIME/'initial/model.pth')==CONTRACT['initial_checkpoint_sha256']
DIST=select_distribution('/kaggle/input',DISTRIBUTION)
gpus=subprocess.check_output(['nvidia-smi','--query-gpu=name,uuid','--format=csv,noheader'],text=True,timeout=30).strip().splitlines();assert gpus and all('T4' in x for x in gpus)
GPU_UUID=gpus[0].split(',')[1].strip()
write(OUT/'input_binding.json',dict(source497=REFERENCE['archive'],overlay=OVERLAY_SHA,zero=ZERO,distribution=DISTRIBUTION,native_gate=SPEC['native_gate_sha256']))
write(OUT/'campaign.json',SPEC);write(OUT/'gpu_topology.json',dict(available=gpus,selected_uuid=GPU_UUID))
snapshot('inputs_checked')
'''

SECOND='''VENV=Path('/tmp')/('venv_'+SPEC['run_name']);PY=str(VENV/'bin/python')
env=dict(os.environ,CUDA_VISIBLE_DEVICES=GPU_UUID,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',MPLBACKEND='Agg',TF_FORCE_GPU_ALLOW_GROWTH='true',
 PYTHONPATH=os.pathsep.join(map(str,(RUNTIME,RUNTIME/'project',REPO,RUNTIME/'module',HELPERS))),
 POOL_BINDING=str(RUNTIME/'binding.json'),POOL_C0_WEIGHT=str(RUNTIME/'initial/model.pth'),POOL_GPU_UUID=GPU_UUID,
 POOL_OUTPUT_DIR=str(OUT),POOL_NOTEBOOK_DEADLINE=str(DEADLINE),POOL_STAGE_CAP_BYTES=str(120*1024**2))
env.pop('PIP_CONSTRAINT',None);env.pop('PIP_REQUIREMENT',None)
try:
 run(['bash',str(HELPERS/'setup_gpu.sh'),str(VENV),str(DIST),str(RUNTIME/'constraints.txt')],OUT/'setup.log',timeout=900,deadline=DEADLINE,cwd=REPO,env=env)
 run([PY,'-B',str(HELPERS/'residual_environment.py'),str(RUNTIME),str(OUT),str(DIST)],OUT/'environment.log',timeout=240,deadline=DEADLINE,cwd=REPO,env=env)
except BaseException:snapshot('failed_environment');raise
snapshot('environment_checked')
'''

THIRD='''try:
 folder=OUT/SPEC['mode']/'Pmix';folder.mkdir(parents=True)
 text=(RUNTIME/SPEC['mode']/'Pmix/config.json').read_text().replace('{OUT}',str(OUT)).replace('{RUNTIME}',str(RUNTIME))
 cfg=json.loads(text);assert cfg['pool']['max_issued']==(8 if SPEC['mode']=='smoke' else 2048)
 write(folder/'config.json',cfg)
 e=dict(env,POOL_ARM_DIR=str(folder),POOL_TEACHER_ARM='Ctrain',H4_DIAGNOSTIC_DIR=str(folder/'numeric_diagnostics'))
 if SPEC['mode']=='smoke':e['POOL_R1_CAPTURE_BATCH_PATH']=str(folder/'fixed_batch.pt')
 required=cfg['pool']['seconds']+120+(300 if SPEC['mode']=='main' else 30)+480
 assert DEADLINE-time.monotonic()>=required,'insufficient full learning and verification time'
 entry="from pathlib import Path;from arm_runner import run;import sys;run(sys.argv[1:4],Path(sys.argv[4]),timeout=float(sys.argv[5]),deadline=float(sys.argv[6]),cwd=Path(sys.argv[7]),env=__import__('os').environ.copy())"
 command=[PY,'-B',str(HELPERS/'launch_arm.py'),str(folder/'config.json')]
 # Parent watchdog tracks all owned Ray descendants, including readiness/drain.
 launcher=HELPERS/'residual_launch.py'
 launcher.write_text("from pathlib import Path;import sys,os;from arm_runner import run;run([sys.executable,'-B',sys.argv[1],sys.argv[2]],Path(sys.argv[3]),timeout=float(sys.argv[4]),deadline=float(sys.argv[5]),cwd=Path(sys.argv[6]),env=dict(os.environ))")
 run([PY,'-B',str(launcher),str(HELPERS/'launch_arm.py'),str(folder/'config.json'),str(folder/'training.log'),str(cfg['pool']['seconds']+420),str(DEADLINE-180),str(REPO)],OUT/'training_parent.log',timeout=cfg['pool']['seconds']+450,deadline=DEADLINE-150,cwd=REPO,env=e)
 if SPEC['mode']=='smoke':
  run([PY,'-B',str(HELPERS/'residual_loss_verify.py'),str(folder/'fixed_batch.pt'),str(RUNTIME/'reference_train.py'),str(REPO/'handyrl/train.py'),sha(REPO/'handyrl/train.py'),str(OUT/'real_loss_verification.json')],OUT/'loss_check.log',timeout=180,deadline=DEADLINE,cwd=REPO,env=e)
 snapshot('training_finished')
except BaseException:snapshot('failed_training_or_loss');raise
'''

FOURTH='''try:
 cpu_env=dict(e,CUDA_VISIBLE_DEVICES='')
 run([PY,'-B',str(HELPERS/'residual_rollout_verify.py'),str(RUNTIME),str(OUT),SPEC['mode']],OUT/'rollout_check.log',timeout=180,deadline=DEADLINE,cwd=REPO,env=cpu_env)
 run([PY,'-B',str(HELPERS/'training_checkpoint_check.py'),str(folder),SPEC['mode'],str(RUNTIME/'initial/model.pth'),str(RUNTIME/'model_contract.json'),'SubmissionAgent',str(OUT/'checkpoint_verification.json')],OUT/'checkpoint_check.log',timeout=120,deadline=DEADLINE,cwd=REPO,env=cpu_env)
 assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=120*1024**2
 snapshot('passed_pending_api_recovery')
except BaseException:snapshot('failed_independent_verification');raise
'''

def notebook(mode,dest):
    assert mode=='main'
    assert read(HERE/'native_independent_recheck.json')['status']=='native12_all_raw_independently_rechecked'
    done=read(HERE/'bootstrap_completion.json');out=Path(done['output_root'])
    zero=read(out/'zero_manifest.json');contract=read(out/'contract/model_contract.json')
    manifest=read(HERE/'training_overlay_v5/overlay_manifest.json')
    files={n:(HERE/'training_overlay_v5'/n).read_bytes() for n in manifest['overlay_sha256']}
    for n,h in manifest['overlay_sha256'].items():assert __import__('hashlib').sha256(files[n]).hexdigest()==h
    for p in (HERE/'gpu_helpers').glob('*.py'):files['helpers/'+p.name]=p.read_bytes()
    files['helpers/training_checkpoint_check.py']=(HERE/'semantic_helpers/training_checkpoint_check_v2.py').read_bytes()
    files['helpers/c0_reference.py']=(HERE/'native_helpers/c0_reference.py').read_bytes()
    spec=read(NATIVE_SOURCE/'source_manifest.json')['spec']
    spec=dict(spec,kernel_inputs=['masahirotatsuta/defence-ai497','masahirotatsuta/defence-ai568','masahirotatsuta/defence-ai295'],mode=mode,
              docker_image=read(GPU_SOURCE/'initial_pair_candidate_v2.json')['gpu_image_candidate'],
              lease_seconds=2400 if mode=='smoke' else 10200,run_name='context_residual_'+mode,
              absolute_deadline=read(HERE/'clock.json')['deadline_utc'],native_gate_sha256=sha(HERE/'native_independent_recheck.json'))
    archive=ROOT/'experiments/2026-11-02_pmix-live-backend/runs/source_input_defence-ai497/job01/recovered'
    reference_file='pmix_gpu2_shared_sources/source_input_reference.json'
    pin=read(archive/'inventory.json')['files/'+reference_file]
    assert sha(archive/'files'/reference_file)==pin['sha256']
    spec['archived_input_proofs']=dict(spec['archived_input_proofs'],**{'masahirotatsuta/defence-ai497':[dict(file_name=reference_file,**pin)]})
    if mode=='main':
        gate=read(HERE/'gpu_smoke_gate.json');assert gate['status']=='all_raw_verified_and_budget_settled'
        spec['smoke_gate']=gate
        semantic=read(HERE/'semantic_gate.json');assert semantic['status']=='CPU_actual_recipe_loss_and_feature_order_passed'
        spec['semantic_gate_sha256']=sha(HERE/'semantic_gate.json');spec['context_critic_order']=semantic['context_critic_order']
    import zipfile
    with zipfile.ZipFile(GPU_SOURCE/'bundles/pmix_sources_input.zip') as z:artifacts=z.read('helpers/artifacts.py').decode()
    payload=dict(SPEC=spec,REFERENCE=read(GPU_SOURCE/'source_input_reference.json'),SHARED_SOURCE=(ROOT/'kaggle_nb/shared_source.py').read_text(),ARTIFACTS=artifacts,
                 OVERLAY={n:base64.b64encode(b).decode() for n,b in files.items()},OVERLAY_SHA={n:__import__('hashlib').sha256(b).hexdigest() for n,b in files.items()},ZERO=zero,CONTRACT=contract,
                 C0_REFERENCE=read(PERF/'extension_spec.json')['c0_reference'],DISTRIBUTION=spec['distribution'])
    packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
    cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+FIRST,SECOND,THIRD,FOURTH]
    for c in cells:ast.parse(c,feature_version=(3,10))
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',dict(spec,overlay_sha256=payload['OVERLAY_SHA']))
    save(dest/'job.json',dict(id='gpu_'+mode,session_seconds=spec['lease_seconds'],all_raw_cap_bytes=124*1024**2))
    save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),
        cells=[dict(cell_type='code',metadata={},id='resgpu-'+str(i),execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
    return spec
