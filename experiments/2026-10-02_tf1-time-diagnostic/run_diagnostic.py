"""Notebook cell 4: two complete time diagnostics, never performance samples."""
from weight_inputs import activate
from time_diag_verify import check_trial, check_replay
from export_fallback import export

assert state['status']=='ready_to_evaluate' and not state['matches']
state.update(performance_samples_added=0,auto_adopt=False,replay_check=None)
try:
    for index,card in enumerate(COMP_SPEC['schedule']):
        if time.monotonic()+COMP_SPEC['match_timeout_seconds']+90>=DEADLINE:
            raise TimeoutError('次の診断に必要な時間が不足。原票を保存して停止')
        dest=OUT/'matches'/f"{index:02d}_{card['mode']}"
        dest.mkdir(parents=True)
        state.update(status='diagnosing',active_match=dest.name)
        save(OUT/'summary.json',state)
        agent=REPO/'SubmissionAgent'
        (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['original'])
        expected=activate('L50',WEIGHTS,agent,COMP_SPEC,SPEC)
        (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['eager_dependency'])
        expected['__init__.py']=COMP_SPEC['agent_sha256']['eager_dependency']
        save(dest/'agent_manifest.json',expected)
        shutil.copyfile(agent/'checkpoint.json',dest/'active_checkpoint.json')
        for n,h in expected.items():assert sha(agent/n)==h,n
        for n,h in SPEC['base_files'].items():assert sha(PAYLOAD/n)==h,n
        for n,h in COMP_SPEC['helper_sha256'].items():assert sha(HELPERS/n)==h,n
        script='profile_validate.py' if card['mode']=='profiled_full' else 'fallback_validate.py'
        elapsed=run([PY,str(HELPERS/script),str(dest),str(card['seed']),card['variant'],
            '--myagent-module-path','SubmissionAgent','--opponent-module-path','Agents/BenchMark',
            '--color',card['color'],'--num-validation','1','--make-log','0','--time-out','3.0',
            '--memory-limit','7.5','--result-dir',str(dest)],dest/'match.log',
            timeout=COMP_SPEC['match_timeout_seconds'],deadline=DEADLINE,cwd=REPO,
            env=dict(env,PYTHONHASHSEED=str(card['seed'])))
        state['status']='checking_diagnostic'
        result=dict(**card,candidate='L50',weight_sha256=expected['model.pth'],
            elapsed_seconds=elapsed,directory=str(dest.relative_to(OUT)))
        result.update(check_trial(dest,card,COMP_SPEC))
        result['exported_csv']=export(dest,result)
        for n,h in expected.items():assert sha(agent/n)==h,n
        for n,h in SPEC['base_files'].items():assert sha(PAYLOAD/n)==h,n
        for n,h in COMP_SPEC['helper_sha256'].items():assert sha(HELPERS/n)==h,n
        if index:
            state['replay_check']=check_replay(OUT/state['matches'][0]['directory'],dest)
        result['files_sha256']={str(p.relative_to(dest)):sha(p) for p in dest.rglob('*') if p.is_file()}
        state['matches'].append(result);state['active_match']=None
        save(OUT/'summary.json',state)
        print('完走・診断検査:',len(state['matches']),'/ 2',card['mode'],flush=True)
    assert state['replay_check']['exact_complete_replay']
    state['status']='time_diagnostic_complete_pending_recovery'
except Exception as exc:
    state.update(failure_stage=state['status'],status='failed',reason=str(exc))
    if state.get('active_match'):state['error_matches']+=1
    raise
finally:
    state['elapsed_seconds']=time.monotonic()-STARTED
    save(OUT/'summary.json',state)
    print('時間診断:',state['status'],'保存先:',OUT,flush=True)
    print('診断は本評価へ追加しません。回収・全検査後に残り148カードの再開計画を決めます。',flush=True)
