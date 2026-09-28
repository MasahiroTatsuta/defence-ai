"""GPU保存版30の検証済みソースを利用する小さいNotebookを生成する。"""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OLD = ROOT/'experiments/2026-09-17_gpu-smoke/recovered/gpu_smoke_20260918T022512Z_4862d4'
SEED_SOURCE = 'sample/handyrl/envs/ASRC/ASRCAISim1.py'
SEED_PATCH = (
    'config["Manager"]["seed"]=config["Manager"]["seed"]+worker_index+nw*vector_index',
    'seed_value=config["Manager"]["seed"]\n'
    '                config["Manager"]["seed"]=(seed_value() if isinstance(seed_value,nljson) else seed_value)+worker_index+nw*vector_index',
)
INITIALIZER_PATCH = (
    'super().__init__()\n        original_overrider=',
    'super().__init__()\n'
    '        initializer=args["env_config"].get("additionalInitializer")\n'
    '        if initializer is not None:\n'
    '            initializer()\n'
    '        original_overrider=',
)

def build():
    summary = json.loads((OLD/'summary.json').read_text())
    manifest = {k:summary[k] for k in ('source_sha256','wheel_sha256')}
    digest = hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(',',':')).encode()).hexdigest()
    old = json.loads((OLD/'defence-ai.ipynb').read_text())
    old_codes = [''.join(c['source']) for c in old['cells'] if c['cell_type']=='code']
    helpers = {name:(HERE/name).read_text() for name in ('prepare_training.py','verify_smoke.py','h4_bridge.py','mixed_matchmaker.py','strict_start.py','episode_audit.py','launch_training.py','preflight.py')}
    h4root=ROOT/'experiments/2026-09-26_evasion-confirmation/recovered/evasion_confirm_20260926T120911Z_cc2803/payload/eval/H4'
    h4={n:(h4root/n).read_text() for n in ('__init__.py','baseline_policy.py','agent.py','args.json','config.json')}
    cell1 = '''import hashlib, json, os, shutil, subprocess, sys, tempfile, time, uuid
from pathlib import Path
from datetime import datetime, timezone
SMOKE_STARTED = time.monotonic()
SMOKE_DEADLINE = SMOKE_STARTED + 3*3600
subprocess.run(['nvidia-smi','--query-gpu=name','--format=csv,noheader'], check=True, timeout=30)
OUT = Path('/kaggle/working') / ('gpu_h4_smoke_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:6])
OUT.mkdir()
PAYLOAD = OUT/'payload'
PAYLOAD.mkdir()
'''
    cell1 += f'MANIFEST_SHA256 = {digest!r}\nHELPERS = {helpers!r}\nH4_FILES = {h4!r}\nSEED_SOURCE = {SEED_SOURCE!r}\nSEED_PATCH = {SEED_PATCH!r}\nINITIALIZER_PATCH = {INITIALIZER_PATCH!r}\n'
    cell1 += '''# Inputの別名・symlinkを辿り、同一実体の循環を防ぐ。
seen, candidates, weight_candidates = set(), [], []
for directory, subdirs, names in os.walk('/kaggle/input', followlinks=True):
    stat = os.stat(directory)
    identity = (stat.st_dev, stat.st_ino)
    if identity in seen:
        subdirs[:] = []
        continue
    seen.add(identity)
    if 'Learner-50.pth' in names:
        weight_candidates.append(Path(directory)/'Learner-50.pth')
    if Path(directory).name == 'gpu_smoke_20260918T022512Z_4862d4' and 'summary.json' in names:
        candidates.append(Path(directory))
source = None
for candidate in sorted(candidates):
    data = json.loads((candidate/'summary.json').read_text())
    manifest = {k:data[k] for k in ('source_sha256','wheel_sha256')}
    if data['status']=='passed' and hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode()).hexdigest()==MANIFEST_SHA256:
        source = candidate
        break
if source is None:
    raise FileNotFoundError('Inputにdefence-aiの保存版30 Outputを追加してください。固定ソースを確認できません。')
SOURCE_HASHES, WHEEL_HASHES = manifest['source_sha256'], manifest['wheel_sha256']
for name, digest in SOURCE_HASHES.items():
    src, dest = source/'payload'/name, PAYLOAD/name
    assert src.resolve().is_relative_to((source/'payload').resolve())
    assert dest.resolve().is_relative_to(PAYLOAD.resolve())
    content = src.read_bytes()
    assert hashlib.sha256(content).hexdigest()==digest, name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(content)
BASE_SOURCE_HASHES = dict(SOURCE_HASHES)
# 保存版30の原本SHA照合後、一時コピーのseed値だけPython型へ展開する。
seed_path=PAYLOAD/SEED_SOURCE
seed_source=seed_path.read_text()
assert seed_source.count(SEED_PATCH[0])==1, 'seed compatibility patch target mismatch'
seed_path.write_text(seed_source.replace(*SEED_PATCH))
initialized_source=seed_path.read_text()
assert initialized_source.count(INITIALIZER_PATCH[0])==1, 'initializer patch target mismatch'
seed_path.write_text(initialized_source.replace(*INITIALIZER_PATCH))
SOURCE_HASHES[SEED_SOURCE]=hashlib.sha256(seed_path.read_bytes()).hexdigest()
weight_sha='0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d'
weight=next((p for p in sorted(weight_candidates) if hashlib.sha256(p.read_bytes()).hexdigest()==weight_sha),None)
if weight is None:raise FileNotFoundError('Inputにdefence-ai2保存版4 OutputのLearner-50が必要です')
shutil.copy2(weight,OUT/'Learner-50.pth')
for name,content in H4_FILES.items():
    path=PAYLOAD/'module/H4'/name
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(content)
    SOURCE_HASHES['module/H4/'+name]=hashlib.sha256(content.encode()).hexdigest()
for name, content in HELPERS.items():
    (PAYLOAD/'helpers'/name).write_text(content)
    SOURCE_HASHES['helpers/'+name] = hashlib.sha256(content.encode()).hexdigest()
sys.path.insert(0, str(PAYLOAD/'helpers'))
from runtime import run, save
from find_distribution import select_distribution
REPO = PAYLOAD/'sample'
state = dict(status='preparing', smoke_revision=3, source_run=source.name, base_manifest_sha256=MANIFEST_SHA256,
             base_source_sha256=BASE_SOURCE_HASHES, source_sha256=SOURCE_HASHES, wheel_sha256=WHEEL_HASHES,
             training_target_seconds=1800, notebook_budget_seconds=10800, initial_weight_sha256=weight_sha)
save(OUT/'summary.json', state)
print('H4混合GPU疎通の保存先:', OUT)
'''
    # 実行済みsetupセルを再利用。ベースコードを同梱しないため1MB制限にも余裕がある。
    cell2 = old_codes[1][old_codes[1].index('try:\n    #'):]
    cell2 = cell2.replace('/tmp/gpu_smoke_venv310','/tmp/gpu_h4_smoke_venv310')
    cell3 = old_codes[2].replace("state['status']='ready_to_train'", "for color in ('Blue','Red'):\n        run([PY,str(PAYLOAD/'helpers/preflight.py'),str(OUT/'training_config.yaml'),color],\n            OUT/('preflight_'+color+'.log'),timeout=600,deadline=SMOKE_DEADLINE,cwd=REPO,env=dict(env,CUDA_VISIBLE_DEVICES=''))\n        assert json.loads((OUT/('preflight_'+color+'.json')).read_text())['status']=='passed'\n    state['status']='ready_to_train'")
    cell4 = '''assert state['status']=='ready_to_train'
state['status']='training'
save(OUT/'summary.json', state)
try:
    run([PY,'-u',str(PAYLOAD/'helpers/launch_training.py'),str(OUT/'training_config.yaml')],
        OUT/'training.log', timeout=45*60, deadline=SMOKE_DEADLINE-5*60, cwd=PAYLOAD/'sample', env=env)
    cpu_env = dict(env, CUDA_VISIBLE_DEVICES='')
    run([PY,str(PAYLOAD/'helpers/verify_smoke.py'),str(OUT)], OUT/'checkpoint_check.log',
        timeout=240, deadline=SMOKE_DEADLINE, cwd=PAYLOAD/'sample', env=cpu_env)
    report = json.loads((OUT/'checkpoint_check.json').read_text())
    assert report['status']=='passed' and report['reached_target']
    state.update(status='passed_pending_recovery', checkpoint_check=report)
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    state['elapsed_seconds']=time.monotonic()-SMOKE_STARTED
    state['saved_checkpoints'] = sorted(str(p.relative_to(OUT)) for p in OUT.glob('training/*/policies/checkpoints/Learner-*.pth'))
    save(OUT/'summary.json', state)
    print('結果:',state['status'],'保存重み:',len(state['saved_checkpoints']),'保存先:',OUT)
'''
    intro = (HERE/'plan.md').read_text()
    notebook = dict(nbformat=4, nbformat_minor=4, metadata={'kernelspec':{'name':'python3','language':'python','display_name':'Python 3'}},
                    cells=[dict(cell_type='markdown', metadata={}, source=intro.splitlines(True))])
    md = intro
    for i, code in enumerate((cell1,cell2,cell3,cell4),1):
        ast.parse(code)
        notebook['cells'].append(dict(cell_type='code', metadata={}, execution_count=None, outputs=[], source=code.splitlines(True)))
        md += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    content = json.dumps(notebook, ensure_ascii=False, indent=1)+'\n'
    assert len(content.encode()) < 1000000
    (ROOT/'kaggle_nb/notebooks/gpu_h4_smoke.ipynb').write_text(content)
    (ROOT/'kaggle_nb/notebooks/gpu_h4_smoke_cells.md').write_text(md)
    (HERE/'manifest.json').write_text(json.dumps(dict(smoke_revision=3, seed_patch_source=SEED_SOURCE, seed_patch=SEED_PATCH, initializer_patch=INITIALIZER_PATCH, base_manifest_sha256=digest, source_run=OLD.name, initial_weight_sha256='0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d',
        h4_sha256={k:hashlib.sha256(v.encode()).hexdigest() for k,v in h4.items()},
        helper_sha256={k:hashlib.sha256(v.encode()).hexdigest() for k,v in helpers.items()}), indent=2)+'\n')
    print('Generated',len(content.encode()),'bytes')
    return notebook

if __name__ == '__main__':
    build()
