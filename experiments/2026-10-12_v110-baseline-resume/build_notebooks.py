"""検証済みv1.1.0 runtimeを使う300戦の固定計画と10 Notebookを生成。"""
import ast
import re
from reuse import OLD, SPEED, verify_reused
from common import *


def build():
    frozen = read(FROZEN / 'bundle_manifest.json')
    recovered = read(ROOT / 'experiments/2026-10-12_simulator-v110-cpu-smoke/recovery_report.json')
    assert recovered['diagnostic_matches_verified'] == 7 and recovered['error_matches'] == 0
    assert frozen['runtime_sha256'] == recovered['runtime_sha256']
    for name, digest in frozen['files'].items():
        assert sha(FROZEN / name) == digest, name
    original = read(MIGRATION / 'plan.json')
    helpers = {Path(n).name: (FROZEN / n).read_text() for n in frozen['files'] if n.startswith('helpers/')}
    helpers['validate_seeded.py'] = (HERE / 'validate_seeded.py').read_text()
    for name in ('candidate_agent.py', 'static_mask.py'):
        helpers[name] = (HERE / name).read_text()
    old_campaign = read(OLD/'campaign.json')
    speed_campaign = read(ROOT/'experiments/2026-10-12_v110-static-mask/campaign.json')
    for name in ('candidate_agent.py', 'static_mask.py'):
        assert sha(HERE/name) == speed_campaign['variants_sha256'][name]
    helper_sha = {n: hashlib.sha256(s.encode()).hexdigest() for n, s in helpers.items()}
    seeds = old_campaign['seeds']
    jobs = []
    for old_job in old_campaign['jobs']:
        job = dict(old_job)
        if job['job'] <= 6:
            job['reused_from'] = str((OLD/job['name']).relative_to(ROOT))
        else:
            job.update(slug=f"defence-ai{233+job['job']}",
                run_prefix=f"v110_resume_j{job['job']:02d}_",
                notebook=f"kaggle_nb/notebooks/v110_baseline_resume/{job['name']}.ipynb",
                requires=[] if job['job'] == 7 else [7])
        jobs.append(job)
    campaign = dict(campaign_id='v110_h4_l50_baseline_resume_20261012', distribution_version='1.1.0',
        preimplementation_commit='98d38a4', preregistration_commit='3349b89', seeds=seeds,
        planned_matches=300, jobs=jobs, max_parallel=2, monitor_hours=24,
        kernel_input='masahirotatsuta/defence-ai226', kernel_input_version=1,
        dataset_input='masahirotatsuta/asrc-simulator-v110-20261012', dataset_input_version=1,
        docker_image=recovered['actual_docker_image'], bundle_manifest_sha256=sha(FROZEN / 'bundle_manifest.json'),
        runtime_sha256=frozen['runtime_sha256'], bundle_files=frozen['files'], bundle_environment=frozen['environment'],
        distribution=original['distribution'], agent_files=original['agent_files'], zip_name=original['zip_name'],
        zip_sha256=original['zip_sha256'], helpers_sha256=helper_sha,
        frozen_inputs_proof_sha256=sha(ROOT / 'experiments/2026-10-12_simulator-v110-smoke-recovery/verification.json'),
        action_seconds=3.0, memory_gib=7.5, rng_seed_sources=['random', 'numpy', 'torch', 'simulator'],
        primary='L50_H4: mean of seed-paired Red/Blue scores minus 0.5',
        secondary='paired per-seed L50_BenchMark minus H4_BenchMark',
        independent_seed_units=50, provisional_decisions=False, auto_adopt=False, candidate_selected=False,
        notebook_status='complete only after all 30 raw checks', old_environment_matches_added=0,
        reuse_proof_sha256=sha(HERE/'reuse_proof.json'), shortening_proof_sha256=sha(SPEED/'verification.json'),
        variants_sha256={name:sha(HERE/name) for name in ('candidate_agent.py','static_mask.py')},
        reused_matches=180,new_planned_matches=120,historical_known_match_failures=1,excluded_partial_completed_matches=15)
    save(HERE / 'campaign.json', campaign)
    cells = []
    first = '''import hashlib, json, os, shutil, sys, time, uuid
from pathlib import Path
from datetime import datetime, timezone
STARTED = time.monotonic()
DEADLINE = STARTED + JOB['timeout_seconds']
OUT = Path('/kaggle/working')/(JOB['run_prefix']+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:6])
OUT.mkdir()
HELPERS = OUT/'helpers'
HELPERS.mkdir()
for name, content in HELPER_FILES.items():
    (HELPERS/name).write_text(content)
    assert hashlib.sha256((HELPERS/name).read_bytes()).hexdigest() == SPEC['helpers_sha256'][name]
sys.path.insert(0, str(HELPERS))
from runtime import run, save
from artifacts import VENV, sha, read, find_inputs, extract_zip, probe_offline
from distribution import select_distribution
state = dict(status='preparing', campaign_id=SPEC['campaign_id'], job=JOB['job'], distribution_version='1.1.0',
    completed_matches=[], planned_matches=30, error_matches=0, active_match=None,
    auto_adopt=False, candidate_selected=False, old_environment_matches_added=0)
save(OUT/'campaign.json', SPEC)
save(OUT/'job.json', JOB)
save(OUT/'summary.json', state)
try:
    assert not VENV.exists(), '新しいCPUセッションが必要です'
    state['network_check'] = probe_offline()
    candidates = [p for p in find_inputs('/kaggle/input', 'bundle_manifest.json')
        if sha(p) == SPEC['bundle_manifest_sha256'] and (p.parent/'runtime.tar.gz').is_file()]
    assert len(candidates) == 1, 'defence-ai226保存版1の新版runtimeを一意に追加してください'
    BUNDLE = candidates[0].parent
    for name, expected in SPEC['bundle_files'].items():
        assert sha(BUNDLE/name) == expected, name
    save(OUT/'input_bundle_manifest.json', read(BUNDLE/'bundle_manifest.json'))
    DIST = select_distribution('/kaggle/input', SPEC['distribution'])
    save(OUT/'distribution_manifest.json', SPEC['distribution'])
    PAYLOAD = OUT/'payload'
    for name in SPEC['bundle_files']:
        if name.startswith('payload/'):
            dest = OUT/name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(BUNDLE/name, dest)
    REPO = PAYLOAD/'eval'
    extract_zip(BUNDLE/SPEC['zip_name'], REPO/'SubmissionAgent', SPEC['agent_files'], SPEC['zip_sha256'])
    state.update(status='inputs_checked', input_bundle=str(BUNDLE), distribution_directory=str(DIST))
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
print('新版基準評価の保存先:', OUT, '固定5 seed・30戦', flush=True)
'''
    first += '''
ORIGINAL_REPO = REPO
REPO = OUT/'work/eval'
shutil.copytree(ORIGINAL_REPO, REPO)
package = REPO/'SubmissionAgent'
shutil.copy2(HELPERS/'candidate_agent.py', package/'__init__.py')
shutil.copy2(HELPERS/'static_mask.py', package/'static_mask.py')
assert sha(package/'__init__.py') == SPEC['variants_sha256']['candidate_agent.py']
assert sha(package/'static_mask.py') == SPEC['variants_sha256']['static_mask.py']
'''
    second = '''assert state['status'] == 'inputs_checked'
try:
    run([sys.executable, str(HELPERS/'restore_runtime.py'), str(BUNDLE/'runtime.tar.gz'),
        str(OUT/'input_bundle_manifest.json')], OUT/'restore_runtime.log', timeout=45*60, deadline=DEADLINE)
    PY = str(VENV/'bin/python')
    env = dict(os.environ, MPLBACKEND='Agg', CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='1',
        MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1',
        PYTHONPATH=os.pathsep.join([str(REPO), str(HELPERS)]), PIP_NO_INDEX='1', PIP_DISABLE_PIP_VERSION_CHECK='1')
    env.pop('PIP_CONSTRAINT', None)
    env.pop('PIP_REQUIREMENT', None)
    run([PY, str(HELPERS/'check_runtime.py'), str(OUT/'environment.json'),
        str(OUT/'distribution_manifest.json'), str(DIST)], OUT/'environment.log',
        timeout=300, deadline=DEADLINE, cwd=REPO, env=env)
    state['environment'] = read(OUT/'environment.json')
    assert state['environment'] == SPEC['bundle_environment']
    state['status'] = 'ready_to_evaluate'
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
'''
    third = '''assert state['status'] == 'ready_to_evaluate' and not state['completed_matches']
try:
    for index, card in enumerate(JOB['schedule']):
        if time.monotonic()+20*60+90 >= DEADLINE:
            raise TimeoutError('時間予算不足。未完了として停止します')
        name = f"{index:02d}_{card['seed']}_{card['condition']}_{card['color']}"
        dest = OUT/'matches'/name
        dest.mkdir(parents=True)
        state.update(status='evaluating', active_match=name)
        save(OUT/'summary.json', state)
        save(dest/'card.json', card)
        run([PY, str(HELPERS/'validate_seeded.py'), str(dest/'metrics.json'), str(card['seed']),
            '--myagent-module-path', card['agent'], '--opponent-module-path', card['opponent'],
            '--color', card['color'], '--num-validation', '1', '--make-log', '0',
            '--time-out', '3.0', '--memory-limit', '7.5', '--result-dir', str(dest)],
            dest/'match.log', timeout=20*60, deadline=DEADLINE, cwd=REPO, env=env)
        run([PY, str(HELPERS/'check_result.py'), str(dest), str(dest/'card.json'), str(dest/'check.json')],
            dest/'check.log', timeout=90, deadline=DEADLINE, cwd=REPO, env=env)
        checked = read(dest/'check.json')
        assert checked['verification_python'][:2] == [3,10] and checked['verification_executable'] == PY
        checked['directory'] = str(dest.relative_to(OUT))
        state['completed_matches'].append(checked)
        state.update(active_match=None, status='evaluating')
        save(OUT/'summary.json', state)
        print(index+1, '/30 原票・制限検査合格', card, checked['scores'], flush=True)
    state['status'] = 'matches_complete'
except Exception as exc:
    state.update(status='failed', reason=str(exc), failed_matches=1)
    # 実行エラーか検査器エラーかは回収時に原票から確認する。
    raise
finally:
    save(OUT/'summary.json', state)
'''
    fourth = '''assert state['status'] == 'matches_complete' and len(state['completed_matches']) == 30
try:
    identities = {str(p.relative_to(OUT)): sha(p) for p in OUT.rglob('*')
        if p.is_file() and '__pycache__' not in p.parts and p.name != 'summary.json'}
    save(OUT/'output_sha256.json', identities)
    state.update(status='job_complete_pending_recovery', elapsed_seconds=time.monotonic()-STARTED,
        output_sha256_manifest=sha(OUT/'output_sha256.json'), runtime_sha256=SPEC['runtime_sha256'])
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
print('30戦完了・保存版回収と独立集計は未実施。自動採用なし。', flush=True)
'''
    cells = [first, second, third, fourth]
    notebook_hashes = {}
    for job in jobs:
        if job.get('reused_from'):
            notebook_hashes[job['notebook']] = sha(ROOT/job['notebook'])
            continue
        content = [f'SPEC = {campaign!r}\nJOB = {job!r}\nHELPER_FILES = {helpers!r}\n' + first, *cells[1:]]
        for source in content:
            ast.parse(source)
        nb = dict(nbformat=4, nbformat_minor=5,
            metadata=dict(kernelspec=dict(display_name='Python 3', language='python', name='python3'),
                language_info=dict(name='python', version='3.10')),
            cells=[dict(cell_type='code', id=f'cell-{i+1}', metadata={}, execution_count=None, outputs=[], source=source)
                   for i, source in enumerate(content)])
        destination = ROOT / job['notebook']
        save(destination, nb)
        notebook_hashes[job['notebook']] = sha(destination)
    save(HERE / 'build_manifest.json', dict(campaign_sha256=sha(HERE / 'campaign.json'),
        notebooks_sha256=notebook_hashes, source_bundle_manifest_sha256=campaign['bundle_manifest_sha256'],
        helper_sha256=helper_sha, sources_sha256={p.name: sha(p) for p in HERE.glob('*.py')},
        native_execution_performed=False, planned_matches=300))
    for job in jobs[:6]:
        save(directory(job)/'recovery_report.json', verify_reused(job))
    print('正式180戦参照＋残120戦の4 Notebookを生成（実対戦なし）')


if __name__ == '__main__':
    build()
