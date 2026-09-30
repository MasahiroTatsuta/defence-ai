"""同一初期化コードで固定された1分割を実行。異常停止し、部分成績から選定しない。"""
from fresh_analysis import validate_plan, validate_part, analyze
from weight_inputs import activate
from check_outputs import check_outputs, check_pair

assert state['status'] == 'ready_to_evaluate' and not state['matches']
validate_plan(COMP_SPEC)
part_plan = COMP_SPEC['parts'][PART-1]
assert part_plan['part'] == PART
state.update(paired_checks=[])
try:
    for phase, seed, color, opponent, candidate in part_plan['schedule']:
        if time.monotonic()+11*60 >= DEADLINE:
            raise TimeoutError('残り時間不足。未完了として保存し、回収後に再開を設計します')
        name = f'{phase}_{opponent}_{seed}_{color}_{candidate}'
        dest = OUT/'matches'/name
        dest.mkdir(parents=True)
        state.update(status='evaluating', active_match=name)
        save(OUT/'summary.json', state)
        agent = REPO/'SubmissionAgent'
        (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['original'])
        expected = activate(candidate, WEIGHTS, agent, COMP_SPEC, SPEC)
        (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['eager_dependency'])
        expected['__init__.py'] = COMP_SPEC['agent_sha256']['eager_dependency']
        save(dest/'agent_manifest.json', expected)
        shutil.copyfile(agent/'checkpoint.json', dest/'active_checkpoint.json')
        for n, h in expected.items(): assert sha(agent/n) == h, n
        for n, h in SPEC['base_files'].items(): assert sha(PAYLOAD/n) == h, n
        for n, h in COMP_SPEC['helper_sha256'].items(): assert sha(HELPERS/n) == h, n
        module = 'H4' if opponent == 'H4' else 'Agents/BenchMark'
        elapsed = run([PY, str(HELPERS/'compare_validate.py'), str(dest), str(seed), 'A',
            '--myagent-module-path', 'SubmissionAgent', '--opponent-module-path', module,
            '--color', color, '--num-validation', '1', '--make-log', '0', '--time-out', '3.0', '--memory-limit', '7.5',
            '--result-dir', str(dest)], dest/'match.log', timeout=600, deadline=DEADLINE, cwd=REPO,
            env=dict(env, PYTHONHASHSEED=str(seed)))
        state['status'] = 'checking_match'
        result = check_result(dest, color)
        assert 0 <= result['score'] <= 1
        result.update(phase=phase, variant='A', candidate=candidate, seed=seed, opponent=opponent,
            weight_sha256=expected['model.pth'], elapsed_seconds=elapsed, directory='matches/'+name)
        result.update(check_outputs(dest, result))
        metrics = read(dest/'metrics.json')
        assert metrics['cold_model_verified'] is True and metrics['includes_first_model_load'] is True
        for n, h in expected.items(): assert sha(agent/n) == h, n
        for n, h in SPEC['base_files'].items(): assert sha(PAYLOAD/n) == h, n
        for n, h in COMP_SPEC['helper_sha256'].items(): assert sha(HELPERS/n) == h, n
        result['provenance'] = dict(run_id=OUT.name, part=PART, plan_id=COMP_SPEC['plan_id'],
            initializer='eager_dependency', inherited=False, agent_files=expected,
            cold_model_verified=True, includes_first_model_load=True,
            files_sha256={str(p.relative_to(dest)): sha(p) for p in sorted(dest.rglob('*')) if p.is_file()})
        group = [r for r in state['matches'] if (r['phase'], r['seed'], r['color'], r['opponent']) == (phase, seed, color, opponent)]+[result]
        if len(group) == 2:
            state['status'] = 'checking_pair'
            paths = {r['candidate']: OUT/r['directory'] for r in group}
            assert set(paths) == set(COMP_SPEC['candidates'])
            assert check_pair(paths['L50'], paths['B42'])
            state['paired_checks'].append(dict(phase=phase, seed=seed, color=color, opponent=opponent,
                matched=True, candidates=COMP_SPEC['candidates']))
        state['matches'].append(result)
        state['active_match'] = None
        save(OUT/'summary.json', state)
        print('完走・検査:', len(state['matches']), '/', part_plan['planned_matches'], name, flush=True)
    state['status'] = 'part_complete_pending_recovery'
    validate_part(state, COMP_SPEC)
except Exception as exc:
    state.update(failure_stage=state['status'], status='failed', reason=str(exc))
    if state.get('active_match'): state['error_matches'] += 1
    raise
finally:
    state['elapsed_seconds'] = time.monotonic()-STARTED
    save(OUT/'summary.json', state)
    save(OUT/'analysis.json', analyze([state], COMP_SPEC))
    print('結果:', state['status'], '完走:', len(state['matches']), '保存先:', OUT, flush=True)
    print('性能判定は全4回・168戦の回収照合後。今回の結果を回収してください。', flush=True)
