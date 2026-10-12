"""同じ新版runtimeで8冷状態診断。旧300戦の実行版は変更しない。"""
import ast
from common import *


def build():
    baseline = ROOT / 'experiments/2026-10-12_v110-baseline'
    campaign = read(baseline / 'campaign.json')
    frozen = read(FROZEN / 'bundle_manifest.json')
    assert sha(FROZEN / 'bundle_manifest.json') == campaign['bundle_manifest_sha256']
    for name, digest in frozen['files'].items():
        assert sha(FROZEN / name) == digest, name
    helpers = {Path(n).name: (FROZEN / n).read_text() for n in frozen['files'] if n.startswith('helpers/')}
    helpers['profile_action.py'] = (HERE / 'profile_action.py').read_text()
    helpers['check_profiles.py'] = (HERE / 'check_profiles.py').read_text()
    source = ast.parse((baseline / 'build_notebooks.py').read_text())
    texts = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.walk(source)
             if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
             and n.targets[0].id in ('first', 'second') and isinstance(n.value, ast.Constant)}
    schedule = [dict(condition='L50_' + opponent, agent='SubmissionAgent',
                     opponent='Agents/BenchMark' if opponent == 'BenchMark' else 'H4',
                     color=color, seed=26101242, mode=mode)
                for opponent in ('BenchMark', 'H4') for color in ('Blue', 'Red')
                for mode in ('capture_only', 'phase_timing')]
    job = dict(job=1, name='job01', slug='defence-ai238', version=1, requires=[],
               run_prefix='v110_forward_j01_', timeout_seconds=3600,
               notebook='kaggle_nb/notebooks/v110_forward_detail.ipynb', schedule=schedule)
    campaign.update(campaign_id='v110_forward_detail_20261012', preimplementation_commit='14ec28d',
                    preregistration_commit='a2a6c18', planned_matches=0, planned_actions=8,
                    jobs=[job], max_parallel=1, monitor_hours=4,
                    helpers_sha256={name: hashlib.sha256(text.encode()).hexdigest() for name, text in helpers.items()},
                    primary='first root forward nested module/cProfile seconds; no strength evaluation',
                    secondary='capture_only vs phase_timing strict hashes', independent_seed_units=0,
                    notebook_status='all diagnostic attempts recorded; gate evaluated after recovery')
    save(HERE / 'campaign.json', campaign)
    first = texts['first'].replace('planned_matches=30', 'planned_matches=0, planned_actions=8')
    first = first.replace('固定5 seed・30戦', '冷状態の初回行動8診断・性能追加0')
    third = '''assert state['status'] == 'ready_to_evaluate' and not state['completed_matches']
try:
    for index, card in enumerate(JOB['schedule']):
        dest = OUT/'actions'/f"{index:02d}_{card['condition']}_{card['color']}_{card['mode']}"
        dest.mkdir(parents=True)
        state.update(status='profiling', active_match=str(dest.relative_to(OUT)))
        save(OUT/'summary.json', state)
        save(dest/'card.json', card)
        run([PY, str(HELPERS/'profile_action.py'), str(dest/'profile.json'), str(dest/'card.json'), card['mode'],
            '--myagent-module-path', card['agent'], '--opponent-module-path', card['opponent'],
            '--color', card['color'], '--num-validation', '1', '--make-log', '0',
            '--time-out', '3.0', '--memory-limit', '7.5', '--result-dir', str(dest)],
            dest/'action.log', timeout=180, deadline=DEADLINE, cwd=REPO, env=env)
        profile = read(dest/'profile.json')
        assert profile['card'] == card and profile['target_attempted']
        state['completed_matches'].append(dict(card=card, directory=str(dest.relative_to(OUT)), status=profile['status']))
        state.update(active_match=None)
        save(OUT/'summary.json', state)
        print(index+1, '/8 初回行動', profile['status'], card, profile['team_action_seconds'], flush=True)
    state['status'] = 'diagnostics_recorded'
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
'''
    fourth = '''assert state['status'] == 'diagnostics_recorded' and len(state['completed_matches']) == 8
try:
    run([PY, str(HELPERS/'check_profiles.py'), str(OUT)], OUT/'check_profiles.log',
        timeout=120, deadline=DEADLINE, cwd=REPO, env=env)
    check = read(OUT/'profiles_check.json')
    identities = {str(p.relative_to(OUT)): sha(p) for p in OUT.rglob('*')
        if p.is_file() and '__pycache__' not in p.parts and p.name != 'summary.json'}
    save(OUT/'output_sha256.json', identities)
    state.update(status='diagnostics_complete_pending_recovery', gate_status=check['status'],
        elapsed_seconds=time.monotonic()-STARTED, output_sha256_manifest=sha(OUT/'output_sha256.json'),
        runtime_sha256=SPEC['runtime_sha256'], performance_samples_added=0)
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
print('8診断保存済み。実完走・性能評価0。原本の回収検査は未実施。', flush=True)
'''
    content = [f'SPEC = {campaign!r}\nJOB = {job!r}\nHELPER_FILES = {helpers!r}\n' + first,
               texts['second'], third, fourth]
    for cell in content:
        ast.parse(cell)
    notebook = dict(nbformat=4, nbformat_minor=5,
                    metadata=dict(kernelspec=dict(display_name='Python 3', language='python', name='python3'),
                                  language_info=dict(name='python', version='3.10')),
                    cells=[dict(cell_type='code', id=f'cell-{i+1}', metadata={}, execution_count=None,
                                outputs=[], source=text) for i, text in enumerate(content)])
    save(ROOT / job['notebook'], notebook)
    save(HERE / 'build_manifest.json', dict(campaign_sha256=sha(HERE / 'campaign.json'),
        notebooks_sha256={job['notebook']: sha(ROOT / job['notebook'])},
        helper_sha256=campaign['helpers_sha256'], native_execution_performed=False,
        planned_matches=0, planned_actions=8))
    print('初回8診断の4セルNotebookを生成')


if __name__ == '__main__':
    build()
