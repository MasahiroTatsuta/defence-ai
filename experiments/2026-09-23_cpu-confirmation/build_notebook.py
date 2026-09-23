"""80戦完走済みpayloadを照合して再利用。方策・評価器・依存指定は固定。"""
import ast
import hashlib
import json
from pathlib import Path

from analyze_confirmation import PLANNED_MATCHES, REPEATS

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PREVIOUS = ROOT/'experiments/2026-09-22_cpu-duration'
CPU = PREVIOUS/'recovered/cpu_duration_20260922T045744Z_a27d03'
OUTPUT = ROOT/'kaggle_nb/notebooks'


def tree_digest(files):
    h = hashlib.sha256()
    for name, data in sorted(files.items()):
        h.update(name.encode()+b'\0'+data.encode()+b'\0')
    return h.hexdigest()


def build():
    previous = json.loads((CPU/'summary.json').read_text())
    manifest = json.loads((PREVIOUS/'manifest.json').read_text())
    files = {name: (CPU/'payload'/name).read_text() for name in manifest['source_sha256']}
    assert previous['status'] == 'passed' and len(previous['matches']) == 80
    assert tree_digest(files) == previous['source_tree_sha256'] == manifest['source_tree_sha256']
    assert all(hashlib.sha256(data.encode()).hexdigest() == manifest['source_sha256'][name]
               for name, data in files.items())
    nb = json.loads((CPU/'defence-ai3.ipynb').read_text())
    previous_codes = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
    local_nb = json.loads((OUTPUT/'cpu_duration_eval.ipynb').read_text())
    local_codes = [''.join(c['source']) for c in local_nb['cells'] if c['cell_type'] == 'code']
    assert len(previous_codes) == len(local_codes) == 4
    assert all(ast.dump(ast.parse(a)) == ast.dump(ast.parse(b)) for a, b in zip(previous_codes, local_codes))
    files['helpers/analyze_confirmation.py'] = (HERE/'analyze_confirmation.py').read_text()
    specs = {'CpuCheckpoint': previous['checkpoints']['CpuCheckpoint']}
    assert specs['CpuCheckpoint']['sha256'] == json.loads(files['eval/CpuCheckpoint/checkpoint.json'])['sha256']
    cell1 = '''import hashlib, json, os, shutil, sys, time, uuid
from pathlib import Path
from datetime import datetime, timezone
STARTED = time.monotonic()
DEADLINE = STARTED + 8*3600
OUT = Path('/kaggle/working') / ('cpu_confirmation_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:6])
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
sys.path.insert(0, str(PAYLOAD/'helpers'))
from runtime import run, save
from find_distribution import select_distribution
from check_result import check_result
from analyze_confirmation import PLANNED_MATCHES, REPEATS
state = dict(status='preparing', source_tree_sha256=SOURCE_TREE_SHA256,
    wheel_sha256=WHEEL_HASHES, checkpoints=CHECKPOINTS, planned_matches=PLANNED_MATCHES,
    repeats_per_opponent_color=REPEATS, matches=[], error_matches=0, active_match=None,
    independent_confirmation=True, primary_opponent='H4')
save(OUT/'summary.json', state)
scan, selected, seen = [], {}, set()
try:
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
            scan.append(dict(path=str(path), sha256=digest))
            if digest == spec['sha256'] and model not in selected:
                selected[model] = str(path)
    save(OUT/'checkpoint_scan.json', dict(candidates=scan, selected=selected))
    if set(CHECKPOINTS)-set(selected):
        raise FileNotFoundError('Learner-50の一致重みがありません。defence-ai2保存版4のOutputをInputへ追加してください。')
    for model, path in selected.items():
        dest = REPO/model/'model.pth'
        shutil.copy2(path, dest)
        assert hashlib.sha256(dest.read_bytes()).hexdigest() == CHECKPOINTS[model]['sha256']
    state['checkpoint_sources'] = selected
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
print('評価コードと固定Learner-50を確認:', OUT)
'''
    # 実行済みセットアップの一時領域名だけ変更。
    cell2 = previous_codes[1].replace('cpu_duration_', 'cpu_confirmation_')
    cell3 = previous_codes[2]  # CHECKPOINTSは今回の固定重み1つだけ。
    codes = [cell1, cell2, cell3, (HERE/'cell4.py').read_text()]
    intro = (HERE/'plan.md').read_text()
    result = dict(nbformat=4, nbformat_minor=4,
        metadata={'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}},
        cells=[dict(cell_type='markdown', metadata={}, source=intro.splitlines(True))])
    md = intro
    for i, code in enumerate(codes, 1):
        compile(code, f'cell{i}', 'exec')
        result['cells'].append(dict(cell_type='code', metadata={}, execution_count=None, outputs=[], source=code.splitlines(True)))
        md += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    data = (json.dumps(result, ensure_ascii=False, indent=1)+'\n').encode()
    assert len(data) < 1_000_000
    (OUTPUT/'cpu_confirmation.ipynb').write_bytes(data)
    (OUTPUT/'cpu_confirmation_cells.md').write_text(md)
    record = dict(source_tree_sha256=tree_digest(files), source_sha256={
        k: hashlib.sha256(v.encode()).hexdigest() for k, v in files.items()},
        checkpoints=specs, notebook_bytes=len(data), planned_matches=PLANNED_MATCHES,
        repeats_per_opponent_color=REPEATS, primary_opponent='H4',
        previous_run=CPU.name, previous_source_tree_sha256=previous['source_tree_sha256'],
        wheel_sha256=previous['wheel_sha256'])
    (HERE/'manifest.json').write_text(json.dumps(record, indent=2)+'\n')
    print('Generated notebook bytes:', len(data))
    return codes, files


if __name__ == '__main__':
    build()
