"""CPU-only actual-recipe loss/order verification using the completed GPU smoke Input."""
import ast,base64,gzip,hashlib,json
from pathlib import Path
from common import HERE,ROOT,read,save,sha
import build_gpu

def notebook(dest):
    attempt=HERE/'gpu_runs/smoke';execution=read(attempt/'job01/execution.json')
    arc=attempt/'job01/recovered';inv=read(arc/'inventory.json')
    raw=arc/'files/context_residual_smoke';batch=raw/'smoke/Pmix/fixed_batch.pt'
    assert batch.is_file() and read(raw/'smoke/Pmix/process_end.json')['normal_shutdown']
    assert read(raw/'smoke/Pmix/arm_report.json')['completed_matches']==8
    initial=Path(read(HERE/'bootstrap_completion.json')['output_root'])
    zero=read(initial/'zero_manifest.json');contract=read(initial/'contract/model_contract.json')
    native=read(build_gpu.NATIVE_SOURCE/'source_manifest.json')['spec']
    reference=read(build_gpu.GPU_SOURCE/'source_input_reference.json')
    manifest=read(HERE/'training_overlay_v5/overlay_manifest.json')
    files={n:(HERE/'training_overlay_v5'/n).read_bytes() for n in manifest['overlay_sha256']}
    for p in (HERE/'semantic_helpers').glob('*.py'):files['helpers/'+p.name]=p.read_bytes()
    files['helpers/c0_reference.py']=(HERE/'native_helpers/c0_reference.py').read_bytes()
    files['helpers/restore_runtime.py']=(build_gpu.NATIVE_SOURCE/'helpers/restore_runtime.py').read_bytes()
    files['helpers/feature_contract.py']=(HERE/'feature_contract.py').read_bytes()
    spec=dict(native,mode='semantic',lease_seconds=1800,run_name='context_semantic_smoke',absolute_deadline=read(HERE/'clock.json')['deadline_utc'])
    spec['kernel_inputs']=['masahirotatsuta/defence-ai497','masahirotatsuta/defence-ai568','masahirotatsuta/defence-ai295','masahirotatsuta/defence-ai226','masahirotatsuta/'+execution['slug']]
    gpu_spec=read(attempt/'spec.json');spec['archived_input_proofs']=gpu_spec['archived_input_proofs']
    with __import__('zipfile').ZipFile(build_gpu.GPU_SOURCE/'bundles/pmix_sources_input.zip') as z:artifacts=z.read('helpers/artifacts.py').decode()
    payload=dict(SPEC=spec,REFERENCE=reference,SHARED_SOURCE=(ROOT/'kaggle_nb/shared_source.py').read_text(),ARTIFACTS=artifacts,
        OVERLAY={n:base64.b64encode(b).decode() for n,b in files.items()},OVERLAY_SHA={n:hashlib.sha256(b).hexdigest() for n,b in files.items()},ZERO=zero,CONTRACT=contract,
        C0_REFERENCE=read(build_gpu.PERF/'extension_spec.json')['c0_reference'],DISTRIBUTION=native['distribution'],
        BUNDLE_SHA=native['bundle_manifest_sha256'],BUNDLE_FILES=native['bundle_files'],BATCH_SHA=sha(batch),RAW_INVENTORY_SHA=sha(raw/'evidence_inventory.json'))
    first=build_gpu.FIRST[:build_gpu.FIRST.index('gpus=subprocess.check_output')]+"write(OUT/'campaign.json',SPEC)\nsnapshot('inputs_checked')\n"
    second='''bundles=[p.parent for p in find_inputs('/kaggle/input','bundle_manifest.json') if sha(p)==BUNDLE_SHA];assert len(bundles)==1;BUNDLE=bundles[0]
assert sha(BUNDLE/'runtime.tar.gz')==read(BUNDLE/'bundle_manifest.json')['runtime_sha256']
run([sys.executable,str(HELPERS/'restore_runtime.py'),str(BUNDLE/'runtime.tar.gz'),str(BUNDLE/'bundle_manifest.json')],OUT/'restore.log',timeout=900,deadline=DEADLINE)
PY='/tmp/defence_submission_venv310/bin/python'
env=dict(os.environ,CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',MPLBACKEND='Agg',PYTHONPATH=os.pathsep.join(map(str,(RUNTIME,RUNTIME/'project',REPO,RUNTIME/'module',HELPERS))),
 POOL_BINDING=str(RUNTIME/'binding.json'),POOL_C0_WEIGHT=str(RUNTIME/'initial/model.pth'),POOL_OUTPUT_DIR=str(OUT),POOL_STAGE_CAP_BYTES=str(120*1024**2),SEMANTIC_REPORT_DIR=str(OUT))
env.pop('PIP_CONSTRAINT',None);env.pop('PIP_REQUIREMENT',None)
run([PY,'-m','pip','install','--no-index','--no-deps','--force-reinstall']+[str(DIST/n) for n in DISTRIBUTION['wheels']],OUT/'reinstall.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=env)
check="import sys,json,torch,importlib.metadata;from pathlib import Path;from distribution import verify_installed_wheels;assert torch.__version__=='2.7.0+cpu' and not torch.cuda.is_available();assert importlib.metadata.version('numpy')=='1.26.4';manifest=json.loads(Path(sys.argv[2]).read_text());proof=verify_installed_wheels(sys.argv[1],manifest);Path(sys.argv[3]).write_text(json.dumps(dict(status='passed',distribution_version='1.2.0',torch=torch.__version__,installed_wheels=proof),indent=2))"
run([PY,'-B','-c',check,str(DIST),str(RUNTIME/'distribution_v120.json'),str(OUT/'semantic_environment.json')],OUT/'environment.log',timeout=120,deadline=DEADLINE,cwd=REPO,env=env)
'''
    third='''roots=[p.parent for p in find_inputs('/kaggle/input','evidence_inventory.json') if sha(p)==RAW_INVENTORY_SHA];assert len(roots)==1;GPU_OUT=roots[0]
batch=GPU_OUT/'smoke/Pmix/fixed_batch.pt';assert sha(batch)==BATCH_SHA
run([PY,'-B',str(HELPERS/'residual_loss_verify_cpu.py'),str(batch),str(RUNTIME/'reference_train.py'),str(REPO/'handyrl/train.py'),sha(REPO/'handyrl/train.py'),str(OUT/'semantic_loss.json')],OUT/'loss.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=env)
run([PY,'-B',str(HELPERS/'residual_rollout_verify_cpu.py'),str(RUNTIME),str(GPU_OUT),'smoke'],OUT/'rollout.log',timeout=180,deadline=DEADLINE,cwd=REPO,env=env)
run([PY,'-B',str(HELPERS/'training_checkpoint_check_v2.py'),str(GPU_OUT/'smoke/Pmix'),'smoke',str(RUNTIME/'initial/model.pth'),str(RUNTIME/'model_contract.json'),'SubmissionAgent',str(OUT/'checkpoint_verification.json'),'/kaggle/working/context_residual_smoke/smoke/Pmix'],OUT/'checkpoint.log',timeout=180,deadline=DEADLINE,cwd=REPO,env=env)
proof=read(OUT/'semantic_loss.json');assert proof['status']=='passed' and proof['context_critic_order']==['return','value']
assert read(OUT/'checkpoint_verification.json')['context_critic_order']==proof['context_critic_order']
snapshot('passed_pending_api_recovery')
'''
    fourth="assert read(OUT/'completion.json')['status']=='passed_pending_api_recovery'\nassert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<3*1024**2\nprint('OUT CPU actual recipe and feature order contract passed; host recovery pending',flush=True)\n"
    packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
    cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,second,third,fourth]
    for c in cells:ast.parse(c,feature_version=(3,10))
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);spec.update(extension_sha256=payload['OVERLAY_SHA'],batch_sha256=sha(batch),GPU_raw_inventory_sha256=payload['RAW_INVENTORY_SHA']);save(dest/'spec.json',spec)
    save(dest/'job.json',dict(id='semantic',session_seconds=1800,all_raw_cap_bytes=4*1024**2))
    save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),
       cells=[dict(cell_type='code',metadata={},id='semantic-'+str(i),execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
    return spec
