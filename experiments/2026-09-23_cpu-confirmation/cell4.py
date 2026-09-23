"""Notebook cell 4: Learner-50 × 2 opponents × 2 colors × 40 repeats."""
from analyze_confirmation import MODEL, OPPONENTS, PLANNED_MATCHES, analyze, schedule

assert state['status'] == 'ready_to_evaluate'
assert state['planned_matches'] == PLANNED_MATCHES
assert not state['matches']  # セル4だけ再実行して既存結果を上書きしない。
state['status'] = 'evaluating'
save(OUT/'summary.json', state)

try:
    for repeat, opponent, color in schedule():
        if time.monotonic() + 11*60 >= DEADLINE:
            state.update(status='budget_exhausted', reason='8時間期限前に新規対戦を停止。未完了なので判定保留。')
            break
        dest = OUT/'matches'/f'{repeat}_{MODEL}_{opponent}_{color}'
        dest.mkdir(parents=True)
        state['active_match'] = str(dest.relative_to(OUT))
        save(OUT/'summary.json', state)
        elapsed = run([PY, str(PAYLOAD/'helpers/validate_instrumented.py'), str(dest/'metrics.json'),
            '--myagent-module-path', MODEL, '--opponent-module-path', OPPONENTS[opponent],
            '--color', color, '--num-validation', '1', '--make-log', '0',
            '--time-out', '3.0', '--memory-limit', '7.5', '--result-dir', str(dest)],
            dest/'match.log', timeout=10*60, deadline=DEADLINE, cwd=REPO, env=env)
        result = check_result(dest, color)
        result.update(model=MODEL, opponent=opponent, repeat=repeat,
                      elapsed_seconds=elapsed, directory=str(dest.relative_to(OUT)))
        state['matches'].append(result)
        state['active_match'] = None
        save(OUT/'summary.json', state)
        save(OUT/'aggregate.json', analyze(state))
        print('完走', len(state['matches']), '/', PLANNED_MATCHES, opponent, color,
              'score=', round(result['score'], 4), flush=True)
    else:
        assert len(state['matches']) == PLANNED_MATCHES
        state.update(status='passed', note='160戦の独立追試完了。採用は回収原本照合後。オフライン提出検査は未実施。')
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    if state.get('active_match'):
        state['error_matches'] += 1
    raise
finally:
    state['elapsed_seconds'] = time.monotonic()-STARTED
    save(OUT/'summary.json', state)
    report = analyze(state)
    save(OUT/'aggregate.json', report)
    print('結果:', state['status'], '完走:', len(state['matches']), '保存先:', OUT)
    print('対H4判定:', report['primary']['decision'])
