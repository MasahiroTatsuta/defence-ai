"""参照Inputから一時repoを構築する専用GPU4セル。ソース複製のOutputを作らない。"""
import ast
import base64
import copy
from pathlib import Path
from common import HERE, ROOT, read, save

FIRST = '''import hashlib,json,os,shutil,subprocess,sys,time,zipfile
from pathlib import Path
from datetime import datetime,timezone
START=time.monotonic();DEADLINE=START+SPEC['lease_seconds']-60
sys.dont_write_bytecode=True
OUT=Path('/kaggle/working')/SPEC['run_name'];OUT.mkdir(exist_ok=False)
print('OUT',datetime.now(timezone.utc).isoformat(),'O1 GPU actual start',SPEC['mode'],flush=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+chr(10))
def snapshot(status):
    write(OUT/'summary.json',dict(status=status,mode=SPEC['mode'],performance_samples_added=0))
    rows={str(p.relative_to(OUT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in OUT.rglob('*') if p.is_file() and p.name not in ('evidence_inventory.json','completion.json')}
    write(OUT/'evidence_inventory.json',rows)
    write(OUT/'completion.json',dict(status=status,inventory_sha256=sha(OUT/'evidence_inventory.json')))
namespace={};exec(BOOTSTRAP,namespace)
# 固定した共通Input束だけを展開。MLはまだimportしない。
candidates=list(Path('/kaggle/input').rglob('o1_learning_sources.zip'))
archives=[p for p in candidates if sha(p)==REFERENCE['archive']['sha256']]
assert len(archives)==1, 'missing/ambiguous fixed source Input'
RUNTIME=Path('/tmp')/SPEC['run_name']
namespace['install_bundle'](archives[0],REFERENCE,RUNTIME,OUT/'source_receipt.json')
HELPERS=RUNTIME/'helpers';REPO=RUNTIME/'repo'
for path in (str(HELPERS),str(RUNTIME)):sys.path.insert(0,path)
from artifacts import find_inputs
from distribution import select_distribution
from runtime import run
binding=read(RUNTIME/'binding.json')
controls=[p for p in find_inputs('/kaggle/input','model.pth') if sha(p)==binding['c0_members']['model.pth']]
assert len(controls)==1
shutil.copyfile(controls[0],REPO/'C0/model.pth')
zips=[p for p in Path('/kaggle/input').rglob('*.zip') if sha(p)==SPEC['initial_zip_sha256']]
assert len(zips)==1
(RUNTIME/'initial').mkdir()
with zipfile.ZipFile(zips[0]) as package:
    assert package.testzip() is None
    (RUNTIME/'initial/model.pth').write_bytes(package.read('model.pth'))
assert sha(RUNTIME/'initial/model.pth')==SPEC['initial_weight_sha256']
shutil.copyfile(REPO/'C0/model_config.json',RUNTIME/'initial/model_config.json')
write(OUT/'initial_source.json',dict(zip_sha256=sha(zips[0]),model_sha256=sha(RUNTIME/'initial/model.pth'),
    frozen_opponent_sha256=sha(REPO/'C0/model.pth')))
if SPEC['mode']=='main':
    gate=SPEC['smoke_gate']
    hits=[p for p in Path('/kaggle/input').rglob('native_verification.json') if sha(p)==gate['native_verification_sha256']]
    assert len(hits)==1
    write(OUT/'recovered_smoke_gate.json',gate)
DIST=select_distribution('/kaggle/input',read(RUNTIME/'distribution.json'))
gpus=subprocess.check_output(['nvidia-smi','--query-gpu=name,uuid','--format=csv,noheader'],text=True,timeout=30).strip().splitlines()
assert gpus and all('T4' in g for g in gpus)
GPU_UUID=gpus[0].split(',')[1].strip()
write(OUT/'gpu_topology.json',dict(available=gpus,selected_uuid=GPU_UUID,concurrent_gpu_limit=1))
write(OUT/'campaign.json',SPEC)
snapshot('inputs_checked')
if SPEC['mode']=='main' and time.monotonic()-START>100:
    snapshot('failed_input_time_budget');raise TimeoutError('main input/bookkeeping budget exceeded')
'''
FIRST += """
from saved_pair_input import locate_and_check
training_folder, training_proof = locate_and_check('/kaggle/input',SPEC['training_reference'])
assert OUT.name==SPEC['training_reference']['run_name']
shutil.copytree(training_folder/'smoke',OUT/'smoke')
write(OUT/'training_input_proof.json',training_proof)
if time.monotonic()-START>30:
    snapshot('failed_recheck_input_time');raise TimeoutError('recheck input budget exceeded')
snapshot('saved_training_pair_checked')
"""


SECOND = '''VENV=Path('/tmp')/('venv_'+SPEC['run_name']);PY=str(VENV/'bin/python')
env=dict(os.environ,CUDA_VISIBLE_DEVICES=GPU_UUID,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',
    PYTHONDONTWRITEBYTECODE='1',MPLBACKEND='Agg',TF_FORCE_GPU_ALLOW_GROWTH='true',
    PYTHONPATH=os.pathsep.join(map(str,(RUNTIME,RUNTIME/'project',REPO,RUNTIME/'module',HELPERS))),
    POOL_BINDING=str(RUNTIME/'binding.json'),POOL_C0_WEIGHT=str(RUNTIME/'initial/model.pth'),POOL_GPU_UUID=GPU_UUID,
    POOL_OUTPUT_DIR=str(OUT),POOL_NOTEBOOK_DEADLINE=str(DEADLINE),
    POOL_STAGE_CAP_BYTES=str((240 if SPEC['mode']=='smoke' else 768)*1024**2))
env.pop('PIP_CONSTRAINT',None);env.pop('PIP_REQUIREMENT',None)
try:
    run(['bash',str(HELPERS/'setup_gpu.sh'),str(VENV),str(DIST),str(RUNTIME/'constraints.txt')],OUT/'setup.log',
        timeout=540,deadline=DEADLINE,cwd=REPO,env=env)
    run([PY,'-B',str(HELPERS/'environment_check.py'),str(RUNTIME),str(OUT),str(DIST),str(OUT/'source_receipt.json')],OUT/'environment.log',
        timeout=60,deadline=DEADLINE,cwd=REPO,env=env)
except BaseException:
    snapshot('failed_environment');raise
snapshot('environment_checked')
'''

THIRD = """try:
    run([PY,'-B',str(RUNTIME/'recheck_native.py'),str(RUNTIME),str(OUT)],OUT/'pair_recheck.log',
        timeout=120,deadline=DEADLINE-90,cwd=REPO,env=env)
except BaseException:
    snapshot('failed_fixed_batch_recheck');raise
snapshot('fixed_batch_recheck_complete')
"""

FOURTH = '''try:
    cpu_env=dict(env,CUDA_VISIBLE_DEVICES='')
    run([PY,'-B',str(RUNTIME/'native_verify.py'),str(RUNTIME),str(OUT),SPEC['mode']],OUT/'cpu_verification.log',
        timeout=90,deadline=DEADLINE,cwd=REPO,env=cpu_env)
    assert read(OUT/'native_verification.json')['status']=='passed'
    assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=1024**3
except BaseException:
    snapshot('failed_verification');raise
snapshot('passed_pending_api_recovery')
print('OUT',datetime.now(timezone.utc).isoformat(),'O1 GPU complete; all API recovery required',flush=True)
'''


def notebook(kind, dest, spec):
    reference = read(HERE / "source_reference.json")
    bootstrap = (ROOT / "kaggle_nb/shared_source.py").read_text()
    if kind == "sources":
        tree = ast.parse((ROOT / "experiments/2026-10-27_o1-generator-native/build.py").read_text())
        cells = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "PUB_CELLS" for t in n.targets))
        cells = [s.replace("o1_generator_shared_sources", "o1_learning_shared_sources")
                  .replace("shared_generator_sources.zip", "o1_learning_sources.zip") for s in cells]
        cells[0] = ("PAYLOAD=" + repr(base64.b64encode((HERE / "bundles/o1_learning_sources.zip").read_bytes()).decode())
                    + "\nREFERENCE=" + repr(reference) + "\nBOOTSTRAP=" + repr(bootstrap) + "\n" + cells[0])
    else:
        cells = ["SPEC=" + repr(spec) + "\nREFERENCE=" + repr(reference) + "\nBOOTSTRAP=" + repr(bootstrap) + "\n" + FIRST,
                 SECOND, THIRD, FOURTH]
    if kind == 'sources':
        cells[0] = "SPEC="+repr(spec)+"\nSAVED_PAIR_HELPER="+repr((HERE/'saved_pair_input.py').read_text())+"\n"+cells[0]
        cells[3] += "\nnamespace={};exec(SAVED_PAIR_HELPER,namespace)\nfolder,proof=namespace['locate_and_check']('/kaggle/input',SPEC['training_reference'])\nfrom pathlib import Path\nimport json\nreference,=list(Path('/kaggle/working').rglob('source_input_reference.json'))\n(reference.parent/'training_input_probe.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+chr(10))\nprint('saved training pair all SHA verified; no new matches')\n"
    for cell in cells: ast.parse(cell, feature_version=(3, 10))
    save(dest / "notebook.ipynb", dict(nbformat=4, nbformat_minor=5,
        metadata=dict(kernelspec=dict(display_name="Python 3", language="python", name="python3")),
        cells=[dict(cell_type="code", id="o1-"+str(i), metadata={}, source=s, execution_count=None, outputs=[])
               for i,s in enumerate(cells)]))
