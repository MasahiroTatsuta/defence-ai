"""Notebook final cell: fresh processes, all raw streams, phase-specific checks."""
from weight_inputs import activate
from shared_verify import check_match,equal_full,candidate_pair

assert state['status']=='ready_to_evaluate' and not state['matches']
state.update(pair_checks=[],performance_samples_added=0,auto_adopt=False)
try:
    for index,card in enumerate(JOB_SPEC['schedule']):
        if time.monotonic()+1800+90>=DEADLINE:
            raise TimeoutError('remaining notebook time insufficient')
        seed,color,mode=card['seed'],card['color'],card['variant']
        opponent='H4' if card['opponent']=='H4' else 'Agents/BenchMark'
        name=f"{index:02d}_{seed}_{color}_{card['opponent']}_{mode}"
        dest=OUT/'matches'/name;dest.mkdir(parents=True)
        state.update(status='evaluating',active_match=name);save(OUT/'summary.json',state)
        agent=REPO/'SubmissionAgent'
        (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['original'])
        expected=activate('L50',WEIGHTS,agent,COMP_SPEC,SPEC)
        (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['eager_dependency'])
        expected['__init__.py']=COMP_SPEC['agent_sha256']['eager_dependency']
        save(dest/'agent_manifest.json',expected)
        shutil.copyfile(agent/'checkpoint.json',dest/'active_checkpoint.json')
        for n,h in expected.items():assert sha(agent/n)==h,n
        for n,h in SPEC['base_files'].items():assert sha(PAYLOAD/n)==h,n
        for n,h in {**COMP_SPEC['helper_sha256'],**EXTRA_SHA}.items():assert sha(HELPERS/n)==h,n
        elapsed=run([PY,str(HELPERS/'shared_validate.py'),str(dest),str(seed),mode,
            '--myagent-module-path','SubmissionAgent','--opponent-module-path',opponent,
            '--color',color,'--num-validation','1','--make-log','0','--time-out','3.0',
            '--memory-limit','7.5','--result-dir',str(dest)],dest/'match.log',
            timeout=1800,deadline=DEADLINE,cwd=REPO,env=dict(env,PYTHONHASHSEED=str(seed)))
        state['status']='checking_match'
        result=dict(check_result(dest,color),**card,candidate='L50',elapsed_seconds=elapsed,
            weight_sha256=expected['model.pth'],directory='matches/'+name,job=JOB,
            execution_id=EXEC_ID)
        result.update(check_match(dest,result))
        for n,h in expected.items():assert sha(agent/n)==h,n
        for n,h in SPEC['base_files'].items():assert sha(PAYLOAD/n)==h,n
        for n,h in {**COMP_SPEC['helper_sha256'],**EXTRA_SHA}.items():assert sha(HELPERS/n)==h,n
        if index%2:
            base=state['matches'][-1]
            assert all(base[k]==card[k] for k in ('phase','seed','color','opponent'))
            paths={base['variant']:OUT/base['directory'],mode:dest}
            checked=(equal_full(paths['TF1'],paths['TF1S']) if JOB_SPEC['phase']==1
                else candidate_pair(paths['A'],paths['TF2']))
            state['pair_checks'].append(dict(seed=seed,color=color,opponent=card['opponent'],**checked))
        result['files_sha256']={str(p.relative_to(dest)):sha(p) for p in sorted(dest.rglob('*')) if p.is_file()}
        state['matches'].append(result);state['active_match']=None;save(OUT/'summary.json',state)
        print('完走・原票検査:',len(state['matches']),'/',JOB_SPEC['planned_matches'],name,flush=True)
    assert len(state['matches'])==JOB_SPEC['planned_matches']
    assert len(state['pair_checks'])==JOB_SPEC['planned_matches']//2
    state['status']='batch_complete_pending_recovery'
except Exception as exc:
    state.update(failure_stage=state['status'],status='failed',reason=str(exc))
    if state.get('active_match'):state['error_matches']+=1
    raise
finally:
    state['elapsed_seconds']=time.monotonic()-STARTED;save(OUT/'summary.json',state)
    print('結果:',state['status'],'完走:',len(state['matches']),'保存先:',OUT,flush=True)
    print('段階遷移はローカル監視器の原票検査後。候補は自動採用しません。',flush=True)
