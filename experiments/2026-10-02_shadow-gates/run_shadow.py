"""Notebook cell 4: nine diagnostic matches, fixed L50, fail closed."""
from weight_inputs import activate
from shadow_verify import check_match, summarize
from compare_results import pair_check
from export_shadow import export

assert state['status'] == 'ready_to_evaluate' and not state['matches']
state.update(replay_checks=[])
try:
    for case, mode, replicate in COMP_SPEC['schedule']:
        if time.monotonic()+11*60 >= DEADLINE:
            raise TimeoutError('残り時間不足。計測未完了として保存します')
        condition = COMP_SPEC['cases'][case]
        seed, color = condition['seed'], condition['color']
        name = f'{case}_{mode}_r{replicate}'
        dest = OUT/'matches'/name
        dest.mkdir(parents=True)
        state.update(status='measuring', active_match=name)
        save(OUT/'summary.json',state)
        agent = REPO/'SubmissionAgent'
        (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['original'])
        expected = activate('L50',WEIGHTS,agent,COMP_SPEC,SPEC)
        (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['eager_dependency'])
        expected['__init__.py'] = COMP_SPEC['agent_sha256']['eager_dependency']
        save(dest/'agent_manifest.json',expected)
        shutil.copyfile(agent/'checkpoint.json',dest/'active_checkpoint.json')
        for n,h in expected.items(): assert sha(agent/n) == h,n
        for n,h in SPEC['base_files'].items(): assert sha(PAYLOAD/n) == h,n
        for n,h in COMP_SPEC['helper_sha256'].items(): assert sha(HELPERS/n) == h,n
        elapsed = run([PY,str(HELPERS/'shadow_validate.py'),str(dest),str(seed),mode,
            '--myagent-module-path','SubmissionAgent','--opponent-module-path','H4',
            '--color',color,'--num-validation','1','--make-log','0','--time-out','3.0',
            '--memory-limit','7.5','--result-dir',str(dest)], dest/'match.log',
            timeout=600,deadline=DEADLINE,cwd=REPO,env=dict(env,PYTHONHASHSEED=str(seed)))
        state['status'] = 'checking_measurement'
        result = check_result(dest,color)
        result.update(case=case,mode=mode,replicate=replicate,seed=seed,color=color,
            variant='A',candidate='L50',opponent='H4',elapsed_seconds=elapsed,
            weight_sha256=expected['model.pth'],directory='matches/'+name)
        result.update(check_match(dest,result,COMP_SPEC['anchors'][case]))
        result['exported_csv'] = export(dest,result)
        for n,h in expected.items(): assert sha(agent/n) == h,n
        for n,h in SPEC['base_files'].items(): assert sha(PAYLOAD/n) == h,n
        for n,h in COMP_SPEC['helper_sha256'].items(): assert sha(HELPERS/n) == h,n
        if mode == 'shadow' or replicate == 2:
            base = next(r for r in state['matches'] if r['case']==case and r['mode']=='baseline' and r['replicate']==1)
            replay = pair_check(OUT/base['directory'],dest)
            assert replay['matched'], replay['differences']
            state['replay_checks'].append(dict(case=case,mode=mode,replicate=replicate,matched=True))
        result['files_sha256'] = {str(p.relative_to(dest)):sha(p) for p in sorted(dest.rglob('*')) if p.is_file()}
        state['matches'].append(result)
        state['active_match'] = None
        save(OUT/'summary.json',state)
        print('完走・計測検査:',len(state['matches']),'/',len(COMP_SPEC['schedule']),name,flush=True)
    state['status'] = 'measurement_complete_pending_recovery'
except Exception as exc:
    state.update(failure_stage=state['status'],status='failed',reason=str(exc))
    if state.get('active_match'): state['error_matches'] += 1
    raise
finally:
    state['elapsed_seconds'] = time.monotonic()-STARTED
    save(OUT/'summary.json',state)
    save(OUT/'measurement_analysis.json',summarize(state['matches'],len(COMP_SPEC['schedule']),
        completed=state['status']=='measurement_complete_pending_recovery' and state['error_matches']==0))
    print('結果:',state['status'],'完走:',len(state['matches']),'保存先:',OUT,flush=True)
    print('これは計測診断です。候補採用・GPU学習へ自動続行しません。出力を回収して確認します。',flush=True)
