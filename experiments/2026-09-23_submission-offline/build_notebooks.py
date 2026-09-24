"""固定ZIPと2段階Notebookを生成。ローカルでは標準ライブラリのみ使う。"""
import ast
import hashlib
import json
from pathlib import Path
import shutil

from artifacts import ZIP_NAME, make_zip, sha

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONFIRM = ROOT/'experiments/2026-09-23_cpu-confirmation'
SOURCE = CONFIRM/'recovered/cpu_confirmation_20260922T170812Z_17c5d3'
NOTEBOOKS = ROOT/'kaggle_nb/notebooks'


def render(name, intro, codes):
    notebook = dict(nbformat=4, nbformat_minor=4,
        metadata={'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}},
        cells=[dict(cell_type='markdown', metadata={}, source=intro.splitlines(True))])
    md = intro
    for i, code in enumerate(codes, 1):
        compile(code, f'{name}_cell{i}', 'exec')
        notebook['cells'].append(dict(cell_type='code', metadata={}, execution_count=None, outputs=[], source=code.splitlines(True)))
        md += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    data = (json.dumps(notebook, ensure_ascii=False, indent=1)+'\n').encode()
    assert len(data) < 1_000_000
    (NOTEBOOKS/f'{name}.ipynb').write_bytes(data)
    (NOTEBOOKS/f'{name}_cells.md').write_text(md)
    print(name, len(data), 'bytes')


def build():
    manifest = json.loads((CONFIRM/'manifest.json').read_text())
    recovery = json.loads((SOURCE/'recovery.json').read_text())
    assert recovery['analysis']['status'] == 'passed' and recovery['analysis']['matches'] == 160
    payload = SOURCE/'payload'
    for name, expected in manifest['source_sha256'].items():
        assert sha(payload/name) == expected
    agent = payload/'eval/CpuCheckpoint'
    hashes = {name.removeprefix('eval/CpuCheckpoint/'): expected for name, expected in manifest['source_sha256'].items()
              if name.startswith('eval/CpuCheckpoint/')}
    hashes['model.pth'] = manifest['checkpoints']['CpuCheckpoint']['sha256']
    hashes['config.json'] = hashes['agent_config.json']  # 既存4関数が返す内容と同一。
    functions = {node.name for node in ast.parse((agent/'__init__.py').read_text()).body if isinstance(node, ast.FunctionDef)}
    assert {'getUserAgentClass', 'getUserAgentModelConfig', 'isUserAgentSingleAsset', 'getUserPolicy'} <= functions
    target = ROOT/'submissions'/ZIP_NAME
    temporary = HERE/'candidate.tmp.zip'
    try:
        make_zip(agent, hashes, temporary)
        if target.exists():
            assert target.read_bytes() == temporary.read_bytes(), '既存提出ZIPを上書きしません'
        else:
            shutil.copy2(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    desktop = Path.home()/'Desktop'/ZIP_NAME
    assert desktop.parent.is_dir()
    if desktop.exists():
        assert sha(desktop) == sha(target), 'Desktopに異なる同名ZIPがあります'
    else:
        shutil.copy2(target, desktop)
    helpers = {name: (HERE/name).read_text() for name in ('artifacts.py', 'check_runtime.py', 'pack_runtime.py', 'restore_runtime.py')}
    for name in ('runtime.py', 'find_distribution.py', 'validate_instrumented.py', 'check_result.py'):
        helpers[name] = (payload/'helpers'/name).read_text()
    base_files = {name: expected for name, expected in manifest['source_sha256'].items()
                  if (name.startswith('eval/') and not name.startswith('eval/CpuCheckpoint/')) or name in ('setup.sh', 'requirements.txt')}
    bundle_hashes = {'payload/'+name: expected for name, expected in base_files.items()}
    bundle_hashes.update({'helpers/'+name: hashlib.sha256(data.encode()).hexdigest() for name, data in helpers.items()})
    spec = dict(source_run=SOURCE.name, source_tree_sha256=manifest['source_tree_sha256'],
        source_files=manifest['source_sha256'], base_files=base_files,
        wheel_sha256=manifest['wheel_sha256'], agent_files=hashes, zip_name=ZIP_NAME,
        zip_sha256=sha(target), zip_bytes=target.stat().st_size, bundle_files=bundle_hashes)
    (HERE/'manifest.json').write_text(json.dumps(spec, indent=2)+'\n')
    common = '''import hashlib, json, os, shutil, sys, time, uuid
from pathlib import Path
from datetime import datetime, timezone
STARTED = time.monotonic()
DEADLINE = STARTED+3*3600
OUT = Path('/kaggle/working')/('RUN_PREFIX_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:6])
OUT.mkdir()
HELPERS = OUT/'helpers'
HELPERS.mkdir()
'''
    common += f'SPEC = {spec!r}\nHELPER_FILES = {helpers!r}\n'
    common += '''for name, content in HELPER_FILES.items():
    (HELPERS/name).write_text(content)
sys.path.insert(0, str(HELPERS))
from runtime import run, save
from artifacts import VENV, sha, read, find_inputs, make_zip, extract_zip, system_fingerprint, unpack_runtime, probe_offline
from find_distribution import select_distribution
from check_result import check_result
state = dict(status='preparing', zip_sha256=SPEC['zip_sha256'], source_run=SPEC['source_run'],
    matches=[], error_matches=0, active_match=None, planned_matches=8)
save(OUT/'summary.json', state)
'''
    prepare1 = common.replace('RUN_PREFIX_', 'submission_bundle_').replace('planned_matches=8', 'planned_matches=0')+'''try:
    candidates = []
    for path in find_inputs('/kaggle/input', 'summary.json'):
        data = read(path)
        if path.parent.name == SPEC['source_run'] and data.get('source_tree_sha256') == SPEC['source_tree_sha256']:
            candidates.append(path.parent)
    assert candidates, 'defence-ai3保存版2 OutputをInputへ追加してください'
    source = candidates[0]/'payload'
    for name, expected in SPEC['source_files'].items():
        assert sha(source/name) == expected, name
    PAYLOAD = OUT/'payload'
    for name, expected in SPEC['base_files'].items():
        dest = PAYLOAD/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source/name, dest)
    REPO = PAYLOAD/'eval'
    ZIP = OUT/SPEC['zip_name']
    make_zip(source/'eval/CpuCheckpoint', SPEC['agent_files'], ZIP)
    extract_zip(ZIP, REPO/'SubmissionAgent', SPEC['agent_files'], SPEC['zip_sha256'])
    state.update(status='zip_prepared', input_source=str(source))
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
print('固定ZIP確認:', ZIP, SPEC['zip_bytes'], 'bytes')
'''
    check = '''assert state['status'] == 'environment_prepared'
try:
    run([PY, str(HELPERS/'check_runtime.py'), str(OUT/'environment.json')], OUT/'environment.log',
        timeout=300, deadline=DEADLINE, cwd=REPO, env=env)
    state['environment'] = read(OUT/'environment.json')
    state['status'] = 'NEXT_STATUS'
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
'''
    prepare4 = '''assert state['status'] == 'runtime_checked'
try:
    bundle = OUT/'submission_runtime_bundle'
    bundle.mkdir()
    for name, expected in SPEC['base_files'].items():
        dest = bundle/'payload'/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(PAYLOAD/name, dest)
    shutil.copytree(HELPERS, bundle/'helpers', ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy2(ZIP, bundle/SPEC['zip_name'])
    run([PY, str(HELPERS/'pack_runtime.py'), str(bundle/'runtime.tar.gz')], OUT/'pack_runtime.log',
        timeout=45*60, deadline=DEADLINE, env=env)
    for name, expected in SPEC['bundle_files'].items():
        assert sha(bundle/name) == expected
    metadata = dict(status='ready_for_offline_check', source_run=SPEC['source_run'],
        zip_sha256=SPEC['zip_sha256'], runtime_sha256=sha(bundle/'runtime.tar.gz'),
        system=system_fingerprint(), files=SPEC['bundle_files'], environment=state['environment'])
    save(bundle/'bundle_manifest.json', metadata)
    state.update(status='bundle_ready', bundle=str(bundle.relative_to(OUT)),
        runtime_sha256=metadata['runtime_sha256'], runtime_bytes=(bundle/'runtime.tar.gz').stat().st_size,
        note='オンライン環境準備完了。Internet Offの別Notebookで8戦検査する。')
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    state['elapsed_seconds'] = time.monotonic()-STARTED
    save(OUT/'summary.json', state)
print(state['status'], OUT)
'''
    offline1 = common.replace('RUN_PREFIX_', 'submission_offline_')+'''try:
    candidates = []
    for path in find_inputs('/kaggle/input', 'bundle_manifest.json'):
        meta = read(path)
        if meta.get('status') == 'ready_for_offline_check' and meta.get('zip_sha256') == SPEC['zip_sha256']:
            candidates.append(path)
    assert candidates, '準備用Notebookの完了OutputをInputへ追加してください'
    BUNDLE = candidates[0].parent
    metadata = read(candidates[0])
    assert metadata['source_run'] == SPEC['source_run'] and metadata['files'] == SPEC['bundle_files']
    for name, expected in SPEC['bundle_files'].items():
        assert sha(BUNDLE/name) == expected, name
    state['network_check'] = probe_offline()
    PAYLOAD = OUT/'payload'
    shutil.copytree(BUNDLE/'payload', PAYLOAD)
    REPO = PAYLOAD/'eval'
    ZIP = OUT/SPEC['zip_name']
    shutil.copy2(BUNDLE/SPEC['zip_name'], ZIP)
    extract_zip(ZIP, REPO/'SubmissionAgent', SPEC['agent_files'], SPEC['zip_sha256'])
    assert not (REPO/'CpuCheckpoint').exists()
    save(OUT/'bundle_manifest.json', metadata)
    state.update(status='zip_prepared', input_bundle=str(BUNDLE))
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
'''
    offline2 = '''assert state['status'] == 'zip_prepared'
try:
    run([sys.executable, str(HELPERS/'restore_runtime.py'), str(BUNDLE/'runtime.tar.gz'),
         str(OUT/'bundle_manifest.json')], OUT/'restore_runtime.log', timeout=45*60, deadline=DEADLINE)
    PY = str(VENV/'bin/python')
    env = dict(os.environ, MPLBACKEND='Agg', CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
        OPENBLAS_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1',
        PYTHONPATH=os.pathsep.join([str(REPO), str(HELPERS)]), PIP_NO_INDEX='1')
    env.pop('PIP_CONSTRAINT', None)
    run([PY, '-m', 'pip', 'freeze'], OUT/'installed_packages.txt', timeout=120, deadline=DEADLINE, env=env)
    state['status'] = 'environment_prepared'
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
'''
    intro = (HERE/'plan.md').read_text()
    prepare = [prepare1, (HERE/'prepare_environment.py').read_text(), check.replace('NEXT_STATUS', 'runtime_checked'), prepare4]
    offline = [offline1, offline2, check.replace('NEXT_STATUS', 'ready_to_evaluate'), (HERE/'offline_matches.py').read_text()]
    render('submission_runtime_prepare', '# 今回実行する準備用Notebook（Internet On）\n\n'+intro, prepare)
    render('submission_offline_check', '# 準備完了後の検査用Notebook（Internet Off）\n\n'+intro, offline)
    print('ZIP:', target, spec['zip_bytes'], 'bytes; SHA256:', spec['zip_sha256'])
    print('Desktop copy matched:', sha(desktop) == sha(target))
    return spec, prepare, offline


if __name__ == '__main__':
    build()
