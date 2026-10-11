"""新版wheel専用Inputと、固定L50/H4の7戦CPU疎通Notebookを生成。外部操作なし。"""
import ast
import hashlib
import json
from pathlib import Path
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = ROOT / 'experiments/2026-09-23_submission-offline'
OLD_BUNDLE = OLD / 'recovered/submission_bundle_20260923T083421Z_d67ac3/submission_runtime_bundle'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build():
    old = json.loads((OLD / 'manifest.json').read_text())
    bundle = json.loads((OLD_BUNDLE / 'bundle_manifest.json').read_text())
    assert old['bundle_files'] == bundle['files'] and bundle['zip_sha256'] == old['zip_sha256']
    dist = json.loads((ROOT / 'kaggle_nb/distributions/v1.1.0.json').read_text())
    from sys import path
    path.insert(0, str(ROOT / 'kaggle_nb'))
    from distribution import verify_distribution
    verify_distribution(ROOT / 'dist/linux', dist)
    for name, expected in old['base_files'].items():
        assert sha(OLD_BUNDLE / 'payload' / name) == expected, name
    assert sha(ROOT / 'submissions' / old['zip_name']) == old['zip_sha256']
    overlay_names = ['validate.py', 'src/fight.py', 'src/validator.py', 'src/utils.py', 'src/result_metrics.py']
    overlay_names += ['common/' + p.name for p in sorted((ROOT / 'common').glob('*.json'))]
    overlay = {name: (ROOT / name).read_text() for name in overlay_names}
    helpers = {name: (OLD_BUNDLE / 'helpers' / name).read_text()
               for name in ('artifacts.py', 'runtime.py', 'restore_runtime.py', 'pack_runtime.py')}
    helpers.update({name: (HERE / name).read_text()
                    for name in ('check_runtime.py', 'validate_instrumented.py', 'check_result.py')})
    helpers['distribution.py'] = (ROOT / 'kaggle_nb/distribution.py').read_text()
    for source in list(helpers.values()) + [s for n, s in overlay.items() if n.endswith('.py')]:
        ast.parse(source)
    cards = [dict(agent='Agents/BenchMark', opponent='Agents/BenchMark', color='Red', seed=26101201)]
    for agent, opponent, seed in [('H4', 'Agents/BenchMark', 26101202),
                                   ('SubmissionAgent', 'Agents/BenchMark', 26101203),
                                   ('SubmissionAgent', 'H4', 26101204)]:
        cards += [dict(agent=agent, opponent=opponent, color=c, seed=seed) for c in ('Red', 'Blue')]
    spec = dict(distribution=dist, old_bundle_manifest_sha256=sha(OLD_BUNDLE / 'bundle_manifest.json'),
                old_runtime_sha256=bundle['runtime_sha256'], old_source_run=old['source_run'],
                old_bundle_files=old['bundle_files'], old_base_files=old['base_files'],
                zip_name=old['zip_name'], zip_sha256=old['zip_sha256'], agent_files=old['agent_files'],
                overlay_sha256={n: hashlib.sha256(s.encode()).hexdigest() for n, s in overlay.items()},
                helper_sha256={n: hashlib.sha256(s.encode()).hexdigest() for n, s in helpers.items()},
                schedule=cards, planned_diagnostic_matches=7, performance_samples_added=0,
                action_seconds=3.0, memory_gib=7.5, Notebook_seconds=3*3600,
                preimplementation_commit='5aeecd6', auto_adopt=False,
                docker_image='gcr.io/kaggle-images/python@sha256:dafd4ce5668bbf1ad422e4c109e0f18c9623c3a7c7f48b0235f13142755c40b9',
                required_saved_metadata=dict(enableInternet=False, enableGpu=False, enableTpu=False,
                                             isPrivate=True, old_kernel_input='masahirotatsuta/defence-ai4', old_input_version=2))
    # 公開配布データも既存NotebookのInputを差し替えず、別のPrivate Datasetで扱う。
    input_zip = ROOT / 'zip_data/simulator_v1.1.0_kaggle_input.zip'
    with zipfile.ZipFile(input_zip, 'w', compression=zipfile.ZIP_STORED) as archive:
        sources = {'dist/linux/' + n: ROOT / 'dist/linux' / n for n in dist['wheels']}
        sources['dist/linux/requirements.txt'] = ROOT / 'dist/linux/requirements.txt'
        sources['distribution_manifest.json'] = ROOT / 'kaggle_nb/distributions/v1.1.0.json'
        for name, source in sorted(sources.items()):
            info = zipfile.ZipInfo(name, date_time=(2026, 10, 12, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, source.read_bytes())
    spec['kaggle_input_zip'] = dict(path=str(input_zip.relative_to(ROOT)), sha256=sha(input_zip), bytes=input_zip.stat().st_size)
    (HERE / 'plan.json').write_text(json.dumps(spec, indent=2) + '\n')
    first = '''import hashlib, json, os, shutil, sys, time, uuid
from pathlib import Path
from datetime import datetime, timezone
STARTED = time.monotonic()
DEADLINE = STARTED + 3*3600
OUT = Path('/kaggle/working')/('v110_cpu_smoke_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:6])
OUT.mkdir()
HELPERS = OUT/'helpers'
HELPERS.mkdir()
'''
    first += f'SPEC = {spec!r}\nHELPER_FILES = {helpers!r}\nOVERLAY = {overlay!r}\n'
    first += '''for name, content in HELPER_FILES.items():
    (HELPERS/name).write_text(content)
    assert hashlib.sha256((HELPERS/name).read_bytes()).hexdigest() == SPEC['helper_sha256'][name]
sys.path.insert(0, str(HELPERS))
from runtime import run, save
from artifacts import VENV, sha, read, find_inputs, extract_zip, probe_offline
from distribution import select_distribution
from check_result import check_result
state = dict(status='preparing', distribution_version='1.1.0', diagnostic_matches=[],
    planned_diagnostic_matches=7, error_matches=0, performance_samples_added=0,
    auto_adopt=False, candidate_selected=False, active_match=None)
save(OUT/'plan.json', SPEC)
save(OUT/'summary.json', state)
try:
    assert not VENV.exists(), '新しいCPUセッションが必要です'
    state['network_check'] = probe_offline()
    candidates = [p for p in find_inputs('/kaggle/input', 'bundle_manifest.json')
        if sha(p) == SPEC['old_bundle_manifest_sha256'] and (p.parent/'runtime.tar.gz').is_file()]
    assert len(candidates) == 1, 'defence-ai4保存版2 Outputを一意に追加してください'
    BUNDLE = candidates[0].parent
    for name, expected in SPEC['old_bundle_files'].items():
        assert sha(BUNDLE/name) == expected, name
    assert sha(BUNDLE/SPEC['zip_name']) == SPEC['zip_sha256']
    DIST = select_distribution('/kaggle/input', SPEC['distribution'])
    save(OUT/'distribution_manifest.json', SPEC['distribution'])
    PAYLOAD = OUT/'payload'
    for name, expected in SPEC['old_base_files'].items():
        dest = PAYLOAD/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(BUNDLE/'payload'/name, dest)
    REPO = PAYLOAD/'eval'
    for name, content in OVERLAY.items():
        dest = REPO/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content)
        assert sha(dest) == SPEC['overlay_sha256'][name]
    ZIP = OUT/SPEC['zip_name']
    shutil.copy2(BUNDLE/SPEC['zip_name'], ZIP)
    extract_zip(ZIP, REPO/'SubmissionAgent', SPEC['agent_files'], SPEC['zip_sha256'])
    save(OUT/'old_bundle_manifest.json', read(BUNDLE/'bundle_manifest.json'))
    state.update(status='inputs_checked', distribution_directory=str(DIST), old_input_bundle=str(BUNDLE))
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
print('新版CPU疎通の保存先:', OUT, '7診断戦・固定L50/H4・学習なし', flush=True)
'''
    second = '''assert state['status'] == 'inputs_checked'
try:
    run([sys.executable, str(HELPERS/'restore_runtime.py'), str(BUNDLE/'runtime.tar.gz'),
         str(OUT/'old_bundle_manifest.json')], OUT/'restore_runtime.log', timeout=45*60, deadline=DEADLINE)
    PY = str(VENV/'bin/python')
    env = dict(os.environ, MPLBACKEND='Agg', CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='1',
        MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1',
        PYTHONPATH=os.pathsep.join([str(REPO), str(HELPERS)]), PIP_NO_INDEX='1', PIP_DISABLE_PIP_VERSION_CHECK='1')
    env.pop('PIP_CONSTRAINT', None)
    env.pop('PIP_REQUIREMENT', None)
    run([PY, '-m', 'pip', 'install', '--no-index', '--no-deps', '--force-reinstall'] +
        [str(DIST/name) for name in SPEC['distribution']['wheels']], OUT/'reinstall_v110.log',
        timeout=15*60, deadline=DEADLINE, cwd=REPO, env=env)
    run([PY, '-m', 'pip', 'freeze'], OUT/'installed_packages.txt', timeout=120, deadline=DEADLINE, env=env)
    state['status'] = 'new_wheels_installed'
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
'''
    third = '''assert state['status'] == 'new_wheels_installed'
try:
    run([PY, str(HELPERS/'check_runtime.py'), str(OUT/'environment.json'),
         str(OUT/'distribution_manifest.json'), str(DIST)], OUT/'environment.log',
         timeout=300, deadline=DEADLINE, cwd=REPO, env=env)
    state['environment'] = read(OUT/'environment.json')
    assert state['environment']['distribution_version'] == '1.1.0'
    state['status'] = 'ready_to_evaluate'
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
'''
    fourth = '''assert state['status'] == 'ready_to_evaluate' and not state['diagnostic_matches']
try:
    for index, card in enumerate(SPEC['schedule']):
        if time.monotonic()+20*60+90 >= DEADLINE:
            raise TimeoutError('時間予算不足。未完了として停止します')
        name = f"{index:02d}_{card['agent'].split('/')[-1]}_{card['opponent'].split('/')[-1]}_{card['color']}"
        dest = OUT/'matches'/name
        dest.mkdir(parents=True)
        state.update(status='evaluating', active_match=name)
        save(OUT/'summary.json', state)
        save(dest/'card.json', card)
        run([PY, str(HELPERS/'validate_instrumented.py'), str(dest/'metrics.json'), str(card['seed']),
             '--myagent-module-path', card['agent'], '--opponent-module-path', card['opponent'],
             '--color', card['color'], '--num-validation', '1', '--make-log', '0',
             '--time-out', '3.0', '--memory-limit', '7.5', '--result-dir', str(dest)],
            dest/'match.log', timeout=20*60, deadline=DEADLINE, cwd=REPO, env=env)
        run([PY, str(HELPERS/'check_result.py'), str(dest), str(dest/'card.json'), str(dest/'check.json')],
            dest/'check.log', timeout=120, deadline=DEADLINE, cwd=REPO, env=env)
        checked = read(dest/'check.json')
        assert checked['verification_python'][:2] == [3, 10] and checked['verification_executable'] == PY
        checked['directory'] = str(dest.relative_to(OUT))
        state['diagnostic_matches'].append(checked)
        state['active_match'] = None
        save(OUT/'summary.json', state)
    assert len(state['diagnostic_matches']) == 7
    # 次のCPU基準測定用に新版の環境だけを別bundleとして保存する。
    bundle = OUT/'v110_runtime_bundle'
    bundle.mkdir()
    shutil.copytree(PAYLOAD, bundle/'payload', ignore=shutil.ignore_patterns('SubmissionAgent', '__pycache__'))
    shutil.copytree(HELPERS, bundle/'helpers', ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy2(ZIP, bundle/SPEC['zip_name'])
    shutil.copy2(OUT/'distribution_manifest.json', bundle/'distribution_manifest.json')
    run([PY, str(HELPERS/'pack_runtime.py'), str(bundle/'runtime.tar.gz')], OUT/'pack_runtime.log',
        timeout=45*60, deadline=DEADLINE, env=env)
    from artifacts import system_fingerprint
    files = {str(p.relative_to(bundle)): sha(p) for p in sorted(bundle.rglob('*'))
        if p.is_file() and p.name != 'runtime.tar.gz'}
    save(bundle/'bundle_manifest.json', dict(status='ready_for_v1.1.0_evaluation_pending_recovery',
        distribution_version='1.1.0', runtime_sha256=sha(bundle/'runtime.tar.gz'),
        zip_sha256=SPEC['zip_sha256'], system=system_fingerprint(), files=files,
        environment=state['environment'], diagnostic_matches=7, performance_samples_added=0))
    state.update(status='v1.1.0_smoke_complete_pending_recovery', runtime_sha256=sha(bundle/'runtime.tar.gz'))
except Exception as exc:
    state.update(status='failed', reason=str(exc), error_matches=state['error_matches']+int(state['active_match'] is not None))
    raise
finally:
    state['elapsed_seconds'] = time.monotonic()-STARTED
    save(OUT/'summary.json', state)
print(state['status'], OUT)
'''
    intro = '''# 配布版1.1.0 CPU疎通（未実行）

CPU / Internet Off / 新規Private Notebook / 4コードセル。
Input: defence-ai4保存版2 Outputと、新版専用Private Dataset（simulator_v1.1.0_kaggle_input.zipの内容）。
同名wheelは9個すべてSHA検査後、オフラインでforce-reinstallする。
最初のBenchMark同士1戦に合格した場合だけ、H4/L50の両陣営6戦へ進む。
7戦は診断専用。性能標本0・自動採用なし。失敗時は原票を保存して停止する。
最後に新版runtimeを別bundleへ保存。旧実験のInput・重み・ZIPは保持する。
保存版metadataと原票回収までは検査完了としない。全体3時間・1戦20分上限、行動3秒/RSS7.5GiB。
旧bundleと同じKaggle imageを指定する。システム指紋不一致の場合は新版wheel導入前に停止する。
'''
    codes = [first, second, third, fourth]
    nb = dict(nbformat=4, nbformat_minor=4,
              metadata={'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}},
              cells=[dict(cell_type='markdown', metadata={}, source=intro.splitlines(True))])
    md = intro
    for i, code in enumerate(codes, 1):
        ast.parse(code)
        nb['cells'].append(dict(cell_type='code', metadata={}, execution_count=None, outputs=[], source=code.splitlines(True)))
        md += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    target = ROOT / 'kaggle_nb/notebooks/simulator_v110_cpu_smoke.ipynb'
    target.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n')
    target.with_name('simulator_v110_cpu_smoke_cells.md').write_text(md)
    spec['notebook_sha256'] = sha(target)
    (HERE / 'build_manifest.json').write_text(json.dumps(spec, indent=2) + '\n')
    print('Notebook', target.stat().st_size, 'bytes; Input', input_zip.stat().st_size, 'bytes; 7 diagnostic matches')
    return spec, codes


if __name__ == '__main__':
    build()
