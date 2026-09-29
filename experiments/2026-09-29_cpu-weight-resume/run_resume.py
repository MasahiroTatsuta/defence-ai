"""疎通12戦→固定重み120戦。失敗時は即停止し、未完了として保存する。"""
from analyze_weights import analyze
from check_outputs import check_outputs, check_pair
from weight_inputs import activate
from resume_state import restore_prefix
from replay_check import check_replay

assert state['status'] == 'ready_to_evaluate' and not state['matches']
state.update(paired_checks=[])
try:
    FAILED_REPLAY = restore_prefix('/kaggle/input', OUT, state, COMP_SPEC)
    save(OUT/'summary.json', state)
    print('検証済み33戦を引継ぎ。失敗カードの再現確認から残り99戦を実行します', flush=True)
    for phase, seed, color, opponent, candidate in COMP_SPEC['schedule'][33:]:
        if len(state['matches']) > 33:
            assert state['replay_verified'], '失敗カードの再現確認が未完了です'
        if phase == 'evaluation':
            assert sum(r['phase'] == 'smoke' for r in state['matches']) == 12
            assert sum(p['phase'] == 'smoke' for p in state['paired_checks']) == 4
        if time.monotonic() + 11*60 >= DEADLINE:
            raise TimeoutError('残り時間不足。未完了結果は候補選定に使いません')
        name = f'{phase}_{opponent}_{seed}_{color}_{candidate}'
        dest = OUT/'matches'/name
        dest.mkdir(parents=True)
        state.update(status='evaluating', active_match=name)
        save(OUT/'summary.json', state)
        agent_files = activate(candidate, WEIGHTS, REPO/'SubmissionAgent', COMP_SPEC, SPEC)
        save(dest/'agent_manifest.json', agent_files)
        shutil.copyfile(REPO/'SubmissionAgent/checkpoint.json', dest/'active_checkpoint.json')
        for filename, expected in SPEC['base_files'].items():
            assert sha(PAYLOAD/filename) == expected, filename
        for filename, expected in COMP_SPEC['helper_sha256'].items():
            assert sha(HELPERS/filename) == expected, filename
        module = 'H4' if opponent == 'H4' else 'Agents/BenchMark'
        elapsed = run([PY, str(HELPERS/'compare_validate.py'), str(dest), str(seed), 'A',
            '--myagent-module-path', 'SubmissionAgent', '--opponent-module-path', module,
            '--color', color, '--num-validation', '1', '--make-log', '0',
            '--time-out', '3.0', '--memory-limit', '7.5', '--result-dir', str(dest)],
            dest/'match.log', timeout=COMP_SPEC['match_timeout_seconds'], deadline=DEADLINE,
            cwd=REPO, env=dict(env, PYTHONHASHSEED=str(seed)))
        result = check_result(dest, color)
        assert 0 <= result['score'] <= 1, 'スコアが想定範囲外です'
        result.update(phase=phase, variant='A', candidate=candidate, seed=seed, opponent=opponent,
                      weight_sha256=agent_files['model.pth'], elapsed_seconds=elapsed, directory='matches/'+name)
        result.update(check_outputs(dest, result))
        if len(state['matches']) == 33:
            assert name == COMP_SPEC['resume']['failed_card']
            replay = check_replay(FAILED_REPLAY, dest)
            save(OUT/'replay_check.json', replay)
            state['replay_verified'] = True
        for filename, expected in agent_files.items():
            assert sha(REPO/'SubmissionAgent'/filename) == expected, filename
        for filename, expected in SPEC['base_files'].items():
            assert sha(PAYLOAD/filename) == expected, filename
        for filename, expected in COMP_SPEC['helper_sha256'].items():
            assert sha(HELPERS/filename) == expected, filename
        state['matches'].append(result)
        state['active_match'] = None
        save(OUT/'summary.json', state)
        group = [r for r in state['matches'] if (r['phase'], r['seed'], r['color'], r['opponent']) == (phase, seed, color, opponent)]
        if len(group) == 3:
            paths = {r['candidate']: OUT/r['directory'] for r in group}
            state['status'] = 'checking_pair'
            for other in ('A26', 'B42'):
                assert check_pair(paths['L50'], paths[other])
            state['paired_checks'].append(dict(phase=phase, seed=seed, color=color, opponent=opponent,
                                               matched=True, candidates=COMP_SPEC['candidates']))
        state['status'] = 'evaluating'
        save(OUT/'summary.json', state)
        print('完走:', len(state['matches']), '/', COMP_SPEC['planned_matches'], name, flush=True)
    assert len(state['matches']) == COMP_SPEC['planned_matches'] and len(state['paired_checks']) == 44
    state['status'] = 'weights_complete_pending_recovery'
    assert analyze(state, COMP_SPEC)['status'] == 'complete_pending_recovery', '集計の完全性検査に失敗しました'
except Exception as exc:
    state.update(status='failed', reason=str(exc), failure_stage=state['status'])
    if state.get('active_match'):
        state['error_matches'] += 1
    raise
finally:
    state['elapsed_seconds'] = time.monotonic() - STARTED
    save(OUT/'summary.json', state)
    report = analyze(state, COMP_SPEC)
    save(OUT/'analysis.json', report)
    print('結果:', state['status'], '完走:', len(state['matches']), '保存先:', OUT)
    print('探索的比較:', report['primary'], '独立追試候補:', report['selection_candidates'])
