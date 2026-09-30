"""12カードの全経路一致後に前回タイムアウトカードを完走検査する。"""
from weight_inputs import activate
from replay_inputs import prepare_references
from full_replay_check import check_full_replay
from check_outputs import check_outputs,check_pair

assert state['status']=='ready_to_evaluate' and not state['matches']
state.update(replay_checks=[],error_matches=0,original_comparison_matches=81,remaining_original_comparison_matches=51)
try:
    state['status']='checking_references'
    REFERENCES=prepare_references('/kaggle/input',OUT,REPLAY_SPEC)
    for card in REPLAY_SPEC['schedule'][:12]:
        original=REFERENCES/'matches'/card['name']
        row=check_result(original,card['color'])
        row.update(variant='A',seed=card['seed'])
        check_outputs(original,row)
    state['references_verified']=12;save(OUT/'summary.json',state)
    for card in REPLAY_SPEC['schedule']:
        if time.monotonic()+11*60>=DEADLINE:raise TimeoutError('残り時間不足。再現確認は未完了です')
        if card['kind']=='previous_timeout':assert len(state['replay_checks'])==12
        name=card['name'];dest=OUT/'matches'/name;dest.mkdir(parents=True)
        state.update(status='evaluating',active_match=name);save(OUT/'summary.json',state)
        agent=REPO/'SubmissionAgent'
        (agent/'__init__.py').write_text(REPLAY_SPEC['agent_text']['original'])
        expected=activate(card['candidate'],WEIGHTS,agent,COMP_SPEC,SPEC)
        (agent/'__init__.py').write_text(REPLAY_SPEC['agent_text']['eager_dependency'])
        expected['__init__.py']=REPLAY_SPEC['agent_sha256']['eager_dependency']
        save(dest/'agent_manifest.json',expected)
        shutil.copyfile(agent/'checkpoint.json',dest/'active_checkpoint.json')
        for n,h in expected.items():assert sha(agent/n)==h,n
        for n,h in SPEC['base_files'].items():assert sha(PAYLOAD/n)==h,n
        for n,h in COMP_SPEC['helper_sha256'].items():assert sha(HELPERS/n)==h,n
        opponent='H4' if card['opponent']=='H4' else 'Agents/BenchMark'
        elapsed=run([PY,str(HELPERS/'compare_validate.py'),str(dest),str(card['seed']),'A',
            '--myagent-module-path','SubmissionAgent','--opponent-module-path',opponent,
            '--color',card['color'],'--num-validation','1','--make-log','0',
            '--time-out','3.0','--memory-limit','7.5','--result-dir',str(dest)],
            dest/'match.log',timeout=600,deadline=DEADLINE,cwd=REPO,
            env=dict(env,PYTHONHASHSEED=str(card['seed'])))
        state['status']='checking_match'
        result=check_result(dest,card['color'])
        assert 0<=result['score']<=1
        result.update(variant='A',candidate=card['candidate'],seed=card['seed'],opponent=card['opponent'],
            kind=card['kind'],weight_sha256=expected['model.pth'],directory='matches/'+name,elapsed_seconds=elapsed)
        result.update(check_outputs(dest,result))
        assert read(dest/'metrics.json')['cold_model_verified'] is True
        original=REFERENCES/'matches'/name
        assert check_pair(original,dest)
        if card['kind']=='replay':
            proof=check_full_replay(original,dest);save(dest/'replay_check.json',proof)
        else:
            assert read(original/'trace_manifest.json')['completed'] is False
            assert read(original/'metrics.json')['action_failures'][0]['timeout'] is True
        for n,h in expected.items():assert sha(agent/n)==h,n
        for n,h in SPEC['base_files'].items():assert sha(PAYLOAD/n)==h,n
        for n,h in COMP_SPEC['helper_sha256'].items():assert sha(HELPERS/n)==h,n
        if card['kind']=='replay':state['replay_checks'].append(dict(name=name,**proof))
        else:state['previous_timeout_completed']=True
        state['matches'].append(result);state['active_match']=None;save(OUT/'summary.json',state)
        print('完走・検査:',len(state['matches']),'/ 13',name,flush=True)
    assert len(state['matches'])==13 and len(state['replay_checks'])==12 and state['previous_timeout_completed']
    state['status']='full_replays_complete_pending_recovery'
except Exception as exc:
    state.update(failure_stage=state['status'],status='failed',reason=str(exc))
    if state.get('active_match'):state['error_matches']+=1
    raise
finally:
    state['elapsed_seconds']=time.monotonic()-STARTED
    save(OUT/'summary.json',state)
    save(OUT/'replay_analysis.json',dict(status=state['status'],completed_matches=len(state['matches']),
        full_replays_verified=len(state['replay_checks']),previous_timeout_completed=state.get('previous_timeout_completed',False),
        error_matches=state['error_matches'],auto_adopt=False,performance='not_evaluable',
        original_comparison_matches=81,remaining_original_comparison_matches=51,
        note='再現12戦は独立標本に数えない。既存81戦と自動合算せず、回収後に再開条件を判断する。'))
    print('結果:',state['status'],'完走・検査:',len(state['matches']),'保存先:',OUT,flush=True)
