"""凍結GPU270とR1実装から疎通専用4セルNotebookを作る。実行・モデルロードなし。"""
import ast
import base64
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
from pathlib import Path
import tempfile
import zipfile
from common import HERE, ROOT, read, save, sha

IMPLEMENTATION = ROOT / 'experiments/2026-10-19_reward-r1'
SOURCE = ROOT / 'experiments/2026-10-17_gpu-pool-main/job01/recovered/files/gpu_pool_main_20261017T054846Z_7cf82a'

FIRST = '''import base64,hashlib,io,json,os,shutil,subprocess,sys,time,zipfile
from pathlib import Path
STARTED=time.monotonic();DEADLINE=STARTED+SPEC['execution_budget_seconds']-60
sys.dont_write_bytecode=True
OUT=Path(SPEC['runtime_root']);OUT.mkdir(exist_ok=False)
state=dict(status='preparing',main_started=False,performance_samples_added=0)
def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\\n')
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def snapshot():
    state['elapsed_seconds']=time.monotonic()-STARTED
    write(OUT/'summary.json',state)
    files={str(p.relative_to(OUT)):dict(bytes=p.stat().st_size,sha256=digest(p)) for p in OUT.rglob('*') if p.is_file() and p not in (OUT/'evidence_inventory.json',OUT/'completion.json')}
    write(OUT/'evidence_inventory.json',files)
    write(OUT/'completion.json',dict(status=state['status'],inventory_sha256=digest(OUT/'evidence_inventory.json')))
write(OUT/'campaign.json',SPEC)
try:
    raw=base64.b64decode(ARCHIVE)
    assert hashlib.sha256(raw).hexdigest()==SPEC['archive_sha256']
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in archive.namelist())
        archive.extractall(OUT)
    HELPERS=OUT/'helpers';REPO=OUT/'repo'
    sys.path.insert(0,str(HELPERS))
    from artifacts import find_inputs
    from distribution import select_distribution
    from runtime import run
    candidates=[p for p in find_inputs('/kaggle/input','inventory.json') if digest(p)==SPEC['source_inventory_sha256']]
    assert len(candidates)==1, 'GPU270 Input missing/ambiguous'
    weight=candidates[0].parent/'repo/C0/model.pth'
    assert digest(weight)==SPEC['initial_weight_sha256']
    shutil.copyfile(weight,REPO/'C0/model.pth')
    write(OUT/'input_source.json',dict(inventory_sha256=digest(candidates[0]),initial_weight_sha256=digest(weight),source_root=str(candidates[0].parent)))
    manifest=json.loads((OUT/'manifest.json').read_text())
    assert all(digest(OUT/name)==pin for name,pin in manifest['output_sha256'].items())
    DIST=select_distribution('/kaggle/input',json.loads((OUT/'distribution.json').read_text()))
    gpus=subprocess.check_output(['nvidia-smi','--query-gpu=name,uuid','--format=csv,noheader'],text=True,timeout=30).strip().splitlines()
    assert gpus and all('T4' in row for row in gpus)
    GPU_UUID=gpus[0].split(',')[1].strip()
    write(OUT/'gpu_topology.json',dict(available=gpus,selected_uuid=GPU_UUID,concurrent_gpu_limit=1))
    state['status']='inputs_checked'
except BaseException as exc:
    state.update(status='failed',reason=str(exc));raise
finally:snapshot()
print('R0/R1 GPU疎通の実処理開始:',OUT,flush=True)
'''

SECOND = '''assert state['status']=='inputs_checked'
try:
    VENV=Path('/tmp')/('r1_gpu_'+OUT.name);PY=str(VENV/'bin/python')
    env=dict(os.environ,CUDA_VISIBLE_DEVICES=GPU_UUID,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',
        PYTHONDONTWRITEBYTECODE='1',MPLBACKEND='Agg',TF_FORCE_GPU_ALLOW_GROWTH='true',
        PYTHONPATH=os.pathsep.join(map(str,(OUT,REPO,OUT/'module',HELPERS))),
        POOL_BINDING=str(OUT/'binding.json'),POOL_C0_WEIGHT=str(REPO/'C0/model.pth'),POOL_GPU_UUID=GPU_UUID,
        POOL_OUTPUT_DIR=str(OUT),POOL_NOTEBOOK_DEADLINE=str(DEADLINE))
    env.pop('PIP_CONSTRAINT',None);env.pop('PIP_REQUIREMENT',None)
    run(['bash',str(HELPERS/'setup_gpu.sh'),str(VENV),str(DIST),str(OUT/'constraints.txt')],OUT/'setup.log',
        timeout=3600,deadline=DEADLINE,cwd=REPO,env=env)
    run([PY,'-B',str(HELPERS/'environment_check.py'),str(OUT),str(DIST)],OUT/'environment.log',
        timeout=300,deadline=DEADLINE,cwd=REPO,env=env)
    state['status']='environment_checked'
except BaseException as exc:
    state.update(status='failed',reason=str(exc));raise
finally:snapshot()
'''

THIRD = '''assert state['status']=='environment_checked'
try:
    state['status']='smoke_running';snapshot()
    run([PY,'-B',str(OUT/'run_smoke.py'),'--root',str(OUT)],OUT/'smoke_pair.log',
        timeout=DEADLINE-time.monotonic()-600,deadline=DEADLINE-600,cwd=REPO,env=env)
    assert json.loads((OUT/'smoke_result.json').read_text())['status']=='passed'
    state['status']='smoke_complete'
except BaseException as exc:
    state.update(status='failed',reason=str(exc));raise
finally:snapshot()
'''

FOURTH = '''assert state['status']=='smoke_complete'
try:
    cpu_env=dict(env,CUDA_VISIBLE_DEVICES='')
    run([PY,'-B',str(OUT/'native_verify.py'),str(OUT)],OUT/'native_verification.log',
        timeout=600,deadline=DEADLINE,cwd=REPO,env=cpu_env)
    assert json.loads((OUT/'native_verification.json').read_text())['status']=='passed'
    state.update(status='passed_pending_api_recovery',main_started=False)
except BaseException as exc:
    state.update(status='failed',reason=str(exc));raise
finally:
    snapshot()
    print('R0/R1 GPU疎通終了:',state['status'],OUT,flush=True)
'''


def build():
    if (HERE / 'job01/execution.json').exists():
        raise ValueError('do not rebuild an allocated job')
    module_spec = importlib.util.spec_from_file_location('frozen_reward_r1_prepare', IMPLEMENTATION / 'prepare.py')
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    root_name = 'reward_r1_smoke_retry4_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    runtime_root = Path('/kaggle/working') / root_name
    inventory = read(SOURCE / 'inventory.json')
    with tempfile.TemporaryDirectory(prefix='r1_smoke_build_') as folder:
        staged = Path(folder) / 'runtime'
        module.prepare(staged, runtime_root)
        # 完全復元に必要なmoduleと環境情報も元inventoryで照合する。
        for name, receipt in inventory.items():
            if name.startswith('module/') or name in ('constraints.txt', 'distribution.json', 'training_spec.json'):
                if sha(SOURCE / name) != receipt['sha256'] or (SOURCE / name).stat().st_size != receipt['bytes']:
                    raise ValueError('frozen environment source differs: ' + name)
                path = staged / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((SOURCE / name).read_bytes())
        for name in ('run_smoke.py', 'native_verify.py', 'gpu_verify.py', 'model_recipe.py'):
            (staged / name).write_bytes((HERE / name).read_bytes())
        (staged / 'helpers/pool_hooks.py').write_bytes((HERE / 'pool_hooks.py').read_bytes())
        outputs = {str(p.relative_to(staged)): sha(p) for p in sorted(staged.rglob('*'))
                   if p.is_file() and p != staged / 'manifest.json'}
        manifest = read(staged / 'manifest.json')
        manifest.update(output_sha256=outputs, kind='r0_r1_smoke_only', implementation_commit='445637d6')
        save(staged / 'manifest.json', manifest)
        files = {str(p.relative_to(staged)): p.read_bytes() for p in sorted(staged.rglob('*'))
                 if p.is_file() and p != staged / 'repo/C0/model.pth'}
        data = io.BytesIO()
        with zipfile.ZipFile(data, 'w', zipfile.ZIP_DEFLATED) as z:
            for name, value in files.items():
                z.writestr(name, value)
        archive = data.getvalue()
    binding = read(SOURCE / 'binding.json')
    spec = dict(kind='reward_r1_gpu_smoke', mode='smoke', scope='8 smoke matches, CUDA faults, fixed batches, full recovery; no main/performance/submission',
        runtime_root=str(runtime_root), run_prefix=root_name,
        gpu_image='gcr.io/kaggle-private-byod/python@sha256:37c64f7dd9c54116ecd1bcc88817c5469b88387388fade02bfa8bf3fc647d461',
        dataset='masahirotatsuta/asrc-simulator-v110-20261012', kernel_inputs=['masahirotatsuta/defence-ai270'],
        source_inventory_sha256=module.PINS['inventory.json'], initial_weight_sha256=binding['initial_weight_sha256'],
        archive_sha256=hashlib.sha256(archive).hexdigest(), manifest_sha256=hashlib.sha256(files['manifest.json']).hexdigest(),
        notebook='kaggle_nb/notebooks/reward_r1_smoke_retry4.ipynb', execution_budget_seconds=7200,
        order=['R0','R1'], scenario_seeds=[26111000,26111001,26111002,26111003], replay_seed=26115001,
        alpha={'R0':1,'R1':0}, matches_per_arm=4, min_optimizer_updates_per_arm=32,
        prepared_files_sha256=outputs, implementation_spec_sha256=sha(IMPLEMENTATION / 'implementation_spec.json'),
        failed_predecessor_inventory_sha256=sha(HERE.parent/'2026-10-19_reward-r1-smoke/job01/recovered/inventory.json'))
    save(HERE / 'campaign.json', spec)
    first = 'SPEC = ' + repr(spec) + '\nARCHIVE = ' + repr(base64.b64encode(archive).decode()) + '\n' + FIRST
    cells = [first, SECOND, THIRD, FOURTH]
    for cell in cells:
        ast.parse(cell, feature_version=(3, 10))
    notebook = dict(nbformat=4, nbformat_minor=5, metadata=dict(
        kernelspec=dict(display_name='Python 3',language='python',name='python3'),
        language_info=dict(name='python',version='3.10')),
        cells=[dict(cell_type='code',id='r1-smoke-'+str(i+1),metadata={},execution_count=None,outputs=[],source=cell)
               for i, cell in enumerate(cells)])
    save(ROOT / spec['notebook'], notebook)
    save(HERE / 'build_manifest.json', dict(campaign_sha256=sha(HERE / 'campaign.json'),
        notebook_sha256=sha(ROOT / spec['notebook']), sources_sha256={p.name:sha(p) for p in sorted(HERE.glob('*.py'))},
        implementation_sources_sha256={p.name:sha(p) for p in sorted(IMPLEMENTATION.glob('*.py'))}))
    print('4 cells prepared;', len(archive), 'compressed bytes;',len(outputs),'runtime files; native/API execution 0')


if __name__ == '__main__':
    build()
