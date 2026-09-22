"""実測済みCPU payloadを再利用。重みだけKaggle Inputから選ぶ。"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CPU = ROOT/'experiments/2026-09-18_cpu-checkpoint/recovered/cpu_checkpoint_20260921T131100Z_b9ec01'
GPU = ROOT/'experiments/2026-09-21_gpu-duration/recovered/gpu_duration_20260921T141918Z_a9558c'
OUTPUT = ROOT/'kaggle_nb/notebooks'

def tree_digest(files):
    h = hashlib.sha256()
    for name, data in sorted(files.items()):
        h.update(name.encode()+b'\0'+data.encode()+b'\0')
    return h.hexdigest()

def build():
    previous = json.loads((CPU/'summary.json').read_text())
    files = {str(p.relative_to(CPU/'payload')):p.read_text() for p in
             (CPU/'payload').rglob('*') if p.is_file() and p.suffix != '.pth' and '__pycache__' not in p.parts}
    assert tree_digest(files) == previous['source_tree_sha256']
    long = json.loads((GPU/'checkpoint_check.json').read_text())
    short = previous['checkpoint']
    files['eval/CpuCheckpoint/__init__.py'] = files['eval/CpuCheckpoint/__init__.py'].replace("HERE/'Learner-2.pth'", "HERE/'model.pth'")
    files['eval/CpuCheckpoint/checkpoint.json'] = json.dumps(long, indent=2)+'\n'
    files['helpers/check_environment.py'] = files['helpers/check_environment.py'].replace(
        'import CpuCheckpoint as agent', "import importlib\n    agent = importlib.import_module(sys.argv[2])")
    specs = {'CpuCheckpoint':dict(filename='Learner-50.pth', sha256=long['sha256']),
             'CpuShort':dict(filename='Learner-2.pth', sha256=short['sha256'])}
    cell1 = '''import hashlib, json, os, shutil, sys, time, uuid
from pathlib import Path
from datetime import datetime, timezone
STARTED = time.monotonic()
DEADLINE = STARTED + 8*3600
OUT = Path('/kaggle/working') / ('cpu_duration_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:6])
OUT.mkdir()
PAYLOAD = OUT/'payload'
PAYLOAD.mkdir()
'''
    cell1 += f'INLINE_FILES = {files!r}\nSOURCE_TREE_SHA256 = {tree_digest(files)!r}\nCHECKPOINTS = {specs!r}\nWHEEL_HASHES = {previous["wheel_sha256"]!r}\n'
    cell1 += '''h = hashlib.sha256()
for relative, content in sorted(INLINE_FILES.items()):
    h.update(relative.encode()+b'\\0'+content.encode()+b'\\0')
    dest = PAYLOAD/relative
    assert dest.resolve().is_relative_to(PAYLOAD.resolve())
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content)
assert h.hexdigest() == SOURCE_TREE_SHA256
REPO = PAYLOAD/'eval'
shutil.copytree(REPO/'CpuCheckpoint', REPO/'CpuShort')
(REPO/'CpuShort/checkpoint.json').write_text(json.dumps(CHECKPOINTS['CpuShort'],indent=2))
sys.path.insert(0, str(PAYLOAD/'helpers'))
from runtime import run, save
from find_distribution import select_distribution
from check_result import check_result
state = dict(status='preparing', source_tree_sha256=SOURCE_TREE_SHA256,
    wheel_sha256=WHEEL_HASHES, checkpoints=CHECKPOINTS, planned_matches=80, matches=[])
save(OUT/'summary.json', state)
scan, selected, seen = [], {}, set()
try:
    # Kaggle Inputのリンクと別名をたどり、循環・同じ実体の二重探索を防ぐ。
    for directory, dirs, names in os.walk('/kaggle/input', followlinks=True):
        info = os.stat(directory)
        key = (info.st_dev, info.st_ino)
        if key in seen:
            dirs[:] = []
            continue
        seen.add(key)
        for model, spec in CHECKPOINTS.items():
            if spec['filename'] not in names:
                continue
            path = Path(directory)/spec['filename']
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            scan.append(dict(path=str(path),sha256=digest))
            if digest == spec['sha256'] and model not in selected:
                selected[model] = str(path)
    save(OUT/'checkpoint_scan.json', dict(candidates=scan,selected=selected))
    missing = sorted(set(CHECKPOINTS)-set(selected))
    if missing:
        raise FileNotFoundError('必要な重みがありません: '+str(missing)+
            '。defence-ai2保存版4とdefence-ai保存版30のOutputをInputへ追加してください。')
    for model, path in selected.items():
        dest = REPO/model/'model.pth'
        shutil.copy2(path,dest)
        assert hashlib.sha256(dest.read_bytes()).hexdigest() == CHECKPOINTS[model]['sha256']
    state['checkpoint_sources'] = selected
except Exception as exc:
    state.update(status='failed',reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
print('評価コードと2つの重みを確認:',OUT)
'''
    nb = json.loads((CPU/'defence-ai2.ipynb').read_text())
    codes = [''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
    cell2 = codes[1].replace('cpu_checkpoint_', 'cpu_duration_')
    cell3 = '''assert state['status']=='environment_prepared'
try:
    for model in CHECKPOINTS:
        run([PY,str(PAYLOAD/'helpers/check_environment.py'),str(OUT/f'environment_{model}.json'),model],
            OUT/f'environment_{model}.log', timeout=300, deadline=DEADLINE, cwd=REPO, env=env)
    state['status']='ready_to_evaluate'
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
'''
    codes = [cell1, cell2, cell3, (HERE/'cell4.py').read_text()]
    intro = (HERE/'plan.md').read_text()
    result = dict(nbformat=4,nbformat_minor=4,
        metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},
        cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))])
    md = intro
    for i, code in enumerate(codes,1):
        compile(code,f'cell{i}','exec')
        result['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        md += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    data = (json.dumps(result,ensure_ascii=False,indent=1)+'\n').encode()
    assert len(data) < 1_000_000
    (OUTPUT/'cpu_duration_eval.ipynb').write_bytes(data)
    (OUTPUT/'cpu_duration_eval_cells.md').write_text(md)
    (HERE/'manifest.json').write_text(json.dumps(dict(source_tree_sha256=tree_digest(files),
        source_sha256={k:hashlib.sha256(v.encode()).hexdigest() for k,v in files.items()},
        checkpoints=specs, notebook_bytes=len(data)),indent=2)+'\n')
    print('Generated notebook bytes:',len(data))
    return codes, files

if __name__ == '__main__':
    build()
