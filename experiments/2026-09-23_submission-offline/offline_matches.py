"""Notebook cell 4: 展開した提出ZIPを使い、両相手・両陣営を2戦ずつ検査。"""
assert state['status'] == 'ready_to_evaluate' and not state['matches']
try:
    state['status'] = 'evaluating'
    for repeat in range(2):
        for opponent, opponent_path in [('BenchMark', 'Agents/BenchMark'), ('H4', 'H4')]:
            for color in ('Red', 'Blue'):
                if time.monotonic()+11*60 >= DEADLINE:
                    raise TimeoutError('検査の時間予算が不足しています')
                name = f'{repeat}_{opponent}_{color}'
                dest = OUT/'matches'/name
                dest.mkdir(parents=True)
                state['active_match'] = name
                save(OUT/'summary.json', state)
                elapsed = run([PY, str(HELPERS/'validate_instrumented.py'), str(dest/'metrics.json'),
                    '--myagent-module-path', 'SubmissionAgent', '--opponent-module-path', opponent_path,
                    '--color', color, '--num-validation', '1', '--make-log', '0',
                    '--time-out', '3.0', '--memory-limit', '7.5', '--result-dir', str(dest)],
                    dest/'match.log', timeout=600, deadline=DEADLINE, cwd=REPO, env=env)
                result = check_result(dest, color)
                for filename, expected in SPEC['agent_files'].items():
                    assert sha(REPO/'SubmissionAgent'/filename) == expected
                result.update(opponent=opponent, repeat=repeat, elapsed_seconds=elapsed, directory='matches/'+name)
                state['matches'].append(result)
                state['active_match'] = None
                save(OUT/'summary.json', state)
                print('ZIP検査完走:', len(state['matches']), '/ 8', opponent, color, flush=True)
    assert len(state['matches']) == 8
    state.update(status='passed_pending_metadata_verification',
        note='8戦とZIP/時間/メモリ検査完了。回収時のInternet Off metadata確認が必須。既知依存不整合あり。')
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    if state.get('active_match'):
        state['error_matches'] += 1
    raise
finally:
    state['elapsed_seconds'] = time.monotonic()-STARTED
    save(OUT/'summary.json', state)
    print('結果:', state['status'], '完走:', len(state['matches']), '保存先:', OUT)
