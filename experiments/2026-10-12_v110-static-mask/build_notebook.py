"""同じ新版runtimeで8冷状態→ゲート後8完走比較。元の実行版を保持する。"""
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
    for name in ('static_mask.py', 'original_agent.py', 'candidate_agent.py', 'test_mask.py', 'check_whole.py'):
        helpers[name] = (HERE / name).read_text()
    assert sha(HERE / 'original_agent.py') == campaign['agent_files']['__init__.py']
    source = ast.parse((baseline / 'build_notebooks.py').read_text())
    texts = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.walk(source)
             if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
             and n.targets[0].id in ('first', 'second') and isinstance(n.value, ast.Constant)}
    schedule = [dict(condition='L50_' + opponent, agent='SubmissionAgent',
                     opponent='Agents/BenchMark' if opponent == 'BenchMark' else 'H4',
                     color=color, seed=26101242, variant=variant)
                for opponent in ('BenchMark', 'H4') for color in ('Blue', 'Red')
                for variant in ('original', 'static_mask')]
    job = dict(job=1, name='job01', slug='defence-ai239', version=1, requires=[],
               run_prefix='v110_mask_j01_', timeout_seconds=7200,
               notebook='kaggle_nb/notebooks/v110_static_mask.ipynb', schedule=schedule)
    campaign.update(campaign_id='v110_static_mask_20261012', preimplementation_commit='07cdd18',
                    preregistration_commit='432a556', planned_matches=8, planned_actions=8,
                    jobs=[job], max_parallel=1, monitor_hours=4,
                    variants_sha256={name: sha(HERE / name) for name in ('original_agent.py', 'candidate_agent.py', 'static_mask.py')},
                    helpers_sha256={name: hashlib.sha256(text.encode()).hexdigest() for name, text in helpers.items()},
                    primary='exact cold and whole-game behavioral equivalence; no strength evaluation',
                    secondary='first action seconds and symbolic import avoided', independent_seed_units=0,
                    notebook_status='all diagnostic attempts recorded; gate evaluated after recovery')
    save(HERE / 'campaign.json', campaign)
    first = texts['first'].replace('planned_matches=30', 'planned_matches=8, planned_actions=8')
    first = first.replace('固定5 seed・30戦', '初回8診断→厳密ゲート後8完走比較・性能追加0')
    first += '''
# 元payloadは不変。候補配置用の別ディレクトリを使う。
ORIGINAL_REPO = REPO
REPO = OUT/'work/eval'
shutil.copytree(ORIGINAL_REPO, REPO)
state['completed_actions'] = []
save(OUT/'summary.json', state)
'''
    third = """assert state['status'] == 'ready_to_evaluate' and not state['completed_matches']
def install(card, dest):
    package = REPO/'SubmissionAgent'
    init = 'original_agent.py' if card['variant'] == 'original' else 'candidate_agent.py'
    shutil.copy2(HELPERS/init, package/'__init__.py')
    extra = package/'static_mask.py'
    if card['variant'] == 'static_mask':
        shutil.copy2(HELPERS/'static_mask.py', extra)
    else:
        extra.unlink(missing_ok=True)
    identities = {p.name: sha(p) for p in package.iterdir() if p.is_file()}
    expected = dict(SPEC['agent_files'])
    if card['variant'] == 'static_mask':
        expected['__init__.py'] = SPEC['variants_sha256']['candidate_agent.py']
        expected['static_mask.py'] = SPEC['variants_sha256']['static_mask.py']
    assert identities == expected
    save(dest/'agent_source.json', identities)
def attempt(index, card, kind):
    dest = OUT/('actions' if kind == 'cold' else 'matches')/f"{index:02d}_{card['condition']}_{card['color']}_{card['variant']}"
    dest.mkdir(parents=True)
    state.update(status='profiling' if kind == 'cold' else 'whole_game_diagnostics', active_match=str(dest.relative_to(OUT)))
    save(OUT/'summary.json', state)
    save(dest/'card.json', card)
    install(card, dest)
    run([PY, str(HELPERS/'profile_action.py'), str(dest/'profile.json'), str(dest/'card.json'), kind,
        '--myagent-module-path', card['agent'], '--opponent-module-path', card['opponent'],
        '--color', card['color'], '--num-validation', '1', '--make-log', '0',
        '--time-out', '3.0', '--memory-limit', '7.5', '--result-dir', str(dest)],
        dest/('action.log' if kind == 'cold' else 'match.log'),
        timeout=180 if kind == 'cold' else 1200, deadline=DEADLINE, cwd=REPO, env=env)
    profile = read(dest/'profile.json')
    assert profile['card'] == card and profile['target_attempted']
    row = dict(card=card, directory=str(dest.relative_to(OUT)), status=profile['status'])
    state['completed_actions' if kind == 'cold' else 'completed_matches'].append(row)
    state['active_match'] = None
    save(OUT/'summary.json', state)
    if kind == 'whole':
        save(dest/'metrics.json', profile)
        assert profile['status'] == 'whole_game_complete', '全試合診断の失敗を保持して停止'
        run([PY, str(HELPERS/'check_result.py'), str(dest), str(dest/'card.json'), str(dest/'check.json')],
            dest/'check.log', timeout=90, deadline=DEADLINE, cwd=REPO, env=env)
    print(index+1, '/8', kind, profile['status'], card, profile['team_action_seconds'][card['color']][:1], flush=True)
    return dest
try:
    # 境界検査は別process。以下の冷推論processへの事前importなし。
    run([PY, str(HELPERS/'test_mask.py'), str(OUT/'mask_boundary.json')], OUT/'mask_boundary.log',
        timeout=180, deadline=DEADLINE, cwd=REPO, env=env)
    for index, card in enumerate(JOB['schedule']):
        attempt(index, card, 'cold')
    run([PY, str(HELPERS/'check_profiles.py'), str(OUT)], OUT/'check_profiles.log',
        timeout=120, deadline=DEADLINE, cwd=REPO, env=env)
    check = read(OUT/'profiles_check.json')
    state['cold_gate_status'] = check['status']
    if check['status'] == 'static_mask_cold_gate_passed':
        state['whole_pairs'] = []
        for index in range(0, 8, 2):
            original = attempt(index, JOB['schedule'][index], 'whole')
            candidate = attempt(index+1, JOB['schedule'][index+1], 'whole')
            output = OUT/f'whole_pair_{index//2:02d}.json'
            run([PY, str(HELPERS/'check_whole.py'), str(original), str(candidate), str(output)],
                OUT/f'whole_pair_{index//2:02d}.log', timeout=120, deadline=DEADLINE, cwd=REPO, env=env)
            state['whole_pairs'].append(read(output))
            save(OUT/'summary.json', state)
        state['status'] = 'whole_game_diagnostics_complete'
    else:
        state['status'] = 'diagnostic_gate_not_passed'
except Exception as exc:
    state.update(status='failed', reason=str(exc), diagnostic_failure=True)
    raise
finally:
    save(OUT/'summary.json', state)
"""
    fourth = """assert state['status'] in ('whole_game_diagnostics_complete', 'diagnostic_gate_not_passed')
assert len(state['completed_actions']) == 8
try:
    assert len(state['completed_matches']) == (8 if state['cold_gate_status'] == 'static_mask_cold_gate_passed' else 0)
    identities = {str(p.relative_to(OUT)): sha(p) for p in OUT.rglob('*')
        if p.is_file() and '__pycache__' not in p.parts and p.name != 'summary.json'}
    save(OUT/'output_sha256.json', identities)
    state.update(status='diagnostics_complete_pending_recovery', gate_status=state['cold_gate_status'],
        elapsed_seconds=time.monotonic()-STARTED, output_sha256_manifest=sha(OUT/'output_sha256.json'),
        runtime_sha256=SPEC['runtime_sha256'], performance_samples_added=0)
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
print('診断保存済み・性能評価0。原本の回収検査は未実施。', flush=True)
"""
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
        planned_matches=8, planned_actions=8))
    print('初回8診断→ゲート後8完走比較の4セルNotebookを生成')


if __name__ == '__main__':
    build()
