"""Notebook final cell: identical TF2 with/without capture, fresh processes."""
from weight_inputs import activate
from capture_verify import check_capture, equal_shared
from shared_verify import check_match

assert state['status'] == 'ready_to_evaluate' and not state['matches']
state.update(pair_checks=[], performance_samples_added=0, auto_adopt=False)
try:
    for index,card in enumerate(JOB_SPEC['schedule']):
        if time.monotonic()+1800+90 >= DEADLINE: raise TimeoutError('remaining notebook time insufficient')
        seed,color,mode = card['seed'],card['color'],card['variant']
        opponent = 'H4' if card['opponent'] == 'H4' else 'Agents/BenchMark'
        name = f"{index:02d}_{seed}_{color}_{card['opponent']}_{mode}_{int(card['capture_enabled'])}"
        dest = OUT/'matches'/name
        dest.mkdir(parents=True)
        state.update(status='evaluating',active_match=name)
        save(OUT/'summary.json',state)
        agent = REPO/'SubmissionAgent'
        (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['original'])
        expected = activate('L50',WEIGHTS,agent,COMP_SPEC,SPEC)
        (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['eager_dependency'])
        expected['__init__.py'] = COMP_SPEC['agent_sha256']['eager_dependency']
        save(dest/'agent_manifest.json',expected)
        shutil.copyfile(agent/'checkpoint.json',dest/'active_checkpoint.json')
        save(dest/'capture_case.json',card['capture_case'])
        save(dest/'capture_enabled.json',card['capture_enabled'])
        for n,h in expected.items(): assert sha(agent/n) == h,n
        for n,h in SPEC['base_files'].items(): assert sha(PAYLOAD/n) == h,n
        for n,h in {**COMP_SPEC['helper_sha256'],**EXTRA_SHA}.items(): assert sha(HELPERS/n) == h,n
        elapsed = run([PY,str(HELPERS/'capture_validate.py'),str(dest),str(seed),mode,
            '--myagent-module-path','SubmissionAgent','--opponent-module-path',opponent,
            '--color',color,'--num-validation','1','--make-log','0','--time-out','3.0',
            '--memory-limit','7.5','--result-dir',str(dest)],dest/'match.log',
            timeout=1800,deadline=DEADLINE,cwd=REPO,env=dict(env,PYTHONHASHSEED=str(seed)))
        state['status'] = 'checking_match'
        result = dict(check_result(dest,color),**card,candidate='L50',elapsed_seconds=elapsed,
            weight_sha256=expected['model.pth'],directory='matches/'+name,job=JOB,execution_id=EXEC_ID)
        result.update(check_match(dest,result))
        result.update(check_capture(dest,result))
        for n,h in expected.items(): assert sha(agent/n) == h,n
        for n,h in {**COMP_SPEC['helper_sha256'],**EXTRA_SHA}.items(): assert sha(HELPERS/n) == h,n
        if index%2:
            base = state['matches'][-1]
            assert not base['capture_enabled'] and card['capture_enabled']
            assert base['capture_case'] == card['capture_case']
            state['pair_checks'].append(dict(case=card['case'],**equal_shared(OUT/base['directory'],dest)))
        result['files_sha256'] = {str(p.relative_to(dest)):sha(p) for p in sorted(dest.rglob('*')) if p.is_file()}
        state['matches'].append(result)
        state['active_match'] = None
        save(OUT/'summary.json',state)
        print('完走・原票検査:',len(state['matches']),'/',JOB_SPEC['planned_matches'],name,flush=True)
    assert len(state['matches']) == JOB_SPEC['planned_matches']
    assert len(state['pair_checks']) == JOB_SPEC['planned_matches']//2
    state['status'] = 'batch_complete_pending_recovery'
except Exception as exc:
    state.update(failure_stage=state['status'],status='failed',reason=str(exc))
    if state.get('active_match'): state['error_matches'] += 1
    raise
finally:
    state['elapsed_seconds'] = time.monotonic()-STARTED
    save(OUT/'summary.json',state)
    print('結果:',state['status'],'完走:',len(state['matches']),'保存先:',OUT,flush=True)
