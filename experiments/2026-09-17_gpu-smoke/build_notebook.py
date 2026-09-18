"""更新版コードとrequirementsを同梱し、push不要のGPU疎通Notebookを生成。"""
import base64
import hashlib
import io
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sample = ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample'
module = ROOT/'simulator/sample/modules/r8_contest_sample/r8_contest_sample'
files = {}
for src, prefix in ((sample,'sample'),(module,'module/r8_contest_sample')):
    for p in sorted(src.rglob('*')):
        if p.is_file() and p.suffix in ('.py','.json','.yaml') and '__pycache__' not in p.parts:
            files[str(Path(prefix)/p.relative_to(src))] = p.read_bytes()
for name in ('runtime.py','launch_training.py','smoke_config.py','prepare_training.py',
             'environment_check.py','verify_checkpoint.py'):
    files['helpers/'+name] = (HERE/name).read_bytes()
files['setup.sh'] = (ROOT/'kaggle_nb/setup.sh').read_bytes()
files['requirements.txt'] = (ROOT/'dist/linux/requirements.txt').read_bytes()
wheel_hashes = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'dist/linux').glob('*.whl'))}
assert len(wheel_hashes)==9 and b'ray[default,tune,rllib]==2.46.0' in files['requirements.txt']
hashes = {name:hashlib.sha256(b).hexdigest() for name,b in files.items()}
blob = io.BytesIO()
with zipfile.ZipFile(blob,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for name,b in files.items():
        info=zipfile.ZipInfo(name,date_time=(2026,9,17,0,0,0))
        info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,b)
packed = base64.b64encode(blob.getvalue()).decode()
old = json.loads((ROOT/'kaggle_nb/notebooks/h4_near_lane.ipynb').read_text())
clone = next(''.join(c['source']) for c in old['cells'] if c['cell_type']=='code')
clone = clone.replace('env=env, check=True)', 'env=env, check=True, timeout=300)')
cell1 = '''import time, subprocess
SMOKE_STARTED = time.monotonic()
SMOKE_DEADLINE = SMOKE_STARTED + 2*3600
subprocess.run(['nvidia-smi','--query-gpu=name','--format=csv,noheader'],check=True,timeout=30)
''' + clone
cell2 = '''import base64, hashlib, io, json, os, sys, tempfile, uuid, zipfile
from pathlib import Path
from datetime import datetime, timezone
OUT = Path('/kaggle/working') / ('gpu_smoke_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:6])
OUT.mkdir()
PAYLOAD = OUT/'payload'
PAYLOAD.mkdir()
'''
cell2 += f'ARCHIVE_B64 = {packed!r}\nSOURCE_HASHES = {hashes!r}\nWHEEL_HASHES = {wheel_hashes!r}\n'
cell2 += '''with zipfile.ZipFile(io.BytesIO(base64.b64decode(ARCHIVE_B64))) as z:
    assert set(z.namelist()) == set(SOURCE_HASHES)
    for name,digest in SOURCE_HASHES.items():
        dest = PAYLOAD/name
        assert dest.resolve().is_relative_to(PAYLOAD.resolve())
        data = z.read(name)
        assert hashlib.sha256(data).hexdigest() == digest
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
sys.path.insert(0,str(PAYLOAD/'helpers'))
from runtime import run, save
state = dict(status='preparing', source_sha256=SOURCE_HASHES, wheel_sha256=WHEEL_HASHES)
save(OUT/'summary.json',state)
try:
    # 旧Datasetのwheelは同一。依存指定だけ更新版へ置換した一時ディレクトリを使用。
    options = list(Path('/kaggle/input').rglob('asrcaisim1-2.0.1-py3-none-any.whl'))
    assert len(options)==1, 'asrc-simulator-distを1つだけ追加してください'
    dist = options[0].parent
    save(OUT/'dataset_requirements.json',{'original':(dist/'requirements.txt').read_text(),
                                        'effective':(PAYLOAD/'requirements.txt').read_text()})
    overlay = Path(tempfile.mkdtemp(prefix='gpu_smoke_dist_'))
    for name,digest in WHEEL_HASHES.items():
        wheel = dist/name
        assert hashlib.sha256(wheel.read_bytes()).hexdigest()==digest, f'配布wheel不一致: {name}'
        (overlay/name).symlink_to(wheel)
    (overlay/'requirements.txt').write_bytes((PAYLOAD/'requirements.txt').read_bytes())
    constraints = overlay/'constraints.txt'
    constraints.write_text('numpy==1.26.4\\ntorch==2.7.0\\npandas==2.1.4\\nscikit-learn==1.6.1\\nlightgbm==4.5.0\\nopencv-python-headless==4.11.0.86\\nray==2.46.0\\n')
    env = dict(os.environ, DIST_DIR=str(overlay), VENV_DIR='/tmp/gpu_smoke_venv310',
               REPO_DIR=str(REPO), PIP_CONSTRAINT=str(constraints), CUDA='1',
               OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
    run(['bash',str(PAYLOAD/'setup.sh'),'train'],OUT/'setup.log',timeout=45*60,deadline=SMOKE_DEADLINE,cwd=REPO,env=env)
    PY = '/tmp/gpu_smoke_venv310/bin/python'
    env['PYTHONPATH'] = os.pathsep.join(str(PAYLOAD/p) for p in ('sample','module','helpers'))
    run([PY,'-m','pip','check'],OUT/'pip_check.log',timeout=120,deadline=SMOKE_DEADLINE,env=env)
    run([PY,'-m','pip','freeze'],OUT/'installed_packages.txt',timeout=120,deadline=SMOKE_DEADLINE,env=env)
    state['status']='environment_prepared'
except Exception as exc:
    state.update(status='failed',reason=str(exc))
    raise
finally:
    save(OUT/'summary.json',state)
print('保存先:',OUT)
'''
cell3 = '''try:
    run([PY,str(PAYLOAD/'helpers/environment_check.py'),str(OUT)],OUT/'environment_check.log',
        timeout=300,deadline=SMOKE_DEADLINE,cwd=PAYLOAD/'sample',env=env)
    run([PY,str(PAYLOAD/'helpers/prepare_training.py'),str(OUT)],OUT/'prepare.log',
        timeout=120,deadline=SMOKE_DEADLINE,cwd=PAYLOAD/'sample',env=env)
    state['status']='ready_to_train'
except Exception as exc:
    state.update(status='failed',reason=str(exc))
    raise
finally:
    save(OUT/'summary.json',state)
'''
cell4 = '''assert state['status']=='ready_to_train'
state['status']='training'
save(OUT/'summary.json',state)
try:
    run([PY,'-u',str(PAYLOAD/'helpers/launch_training.py'),str(OUT/'smoke_config.yaml')],
        OUT/'training.log',timeout=45*60,deadline=SMOKE_DEADLINE,cwd=PAYLOAD/'sample',env=env)
    # GPUを隠し、CPUだけで保存重みを検査。
    cpu_env = dict(env, CUDA_VISIBLE_DEVICES='')
    run([PY,str(PAYLOAD/'helpers/verify_checkpoint.py'),str(OUT)],OUT/'checkpoint_check.log',
        timeout=180,deadline=SMOKE_DEADLINE,cwd=PAYLOAD/'sample',env=cpu_env)
    state.update(status='passed',checkpoint_check=json.loads((OUT/'checkpoint_check.json').read_text()))
except Exception as exc:
    state.update(status='failed',reason=str(exc))
    raise
finally:
    state['elapsed_seconds']=time.monotonic()-SMOKE_STARTED
    save(OUT/'summary.json',state)
    print('結果:',state['status'],'保存先:',OUT)
'''
intro = (HERE/'plan.md').read_text()
nb = dict(nbformat=4,nbformat_minor=4,metadata=old['metadata'],
          cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))])
md=intro
for i,c in enumerate((cell1,cell2,cell3,cell4),1):
    compile(c,f'cell{i}','exec')
    nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=c.splitlines(True)))
    md+=f'\n## セル{i}\n\n```python\n{c.rstrip()}\n```\n'
(ROOT/'kaggle_nb/notebooks/gpu_training_smoke.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=1)+'\n')
(ROOT/'kaggle_nb/notebooks/gpu_training_smoke_cells.md').write_text(md)
(HERE/'payload_manifest.json').write_text(json.dumps(dict(source_sha256=hashes,wheel_sha256=wheel_hashes),indent=2)+'\n')
print('Generated GPU smoke notebook; payload bytes',len(blob.getvalue()),'files',len(files))
