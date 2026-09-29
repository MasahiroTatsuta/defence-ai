"""元の失敗は保持し、28回の新規プロセス初回行動診断を行う。"""
from weight_inputs import activate
assert state['status']=='ready_to_evaluate'
state.update(trials=[], full_matches=0, diagnostic_status='running')
try:
    for weight, color, seed, repeat, mode in DIAG_SPEC['schedule']:
        if time.monotonic()+4*60>=DEADLINE: raise TimeoutError('診断時間予算不足')
        name=f'{weight}_{color}_{seed}_{repeat}_{mode}'
        dest=OUT/'trials'/name;dest.mkdir(parents=True)
        state.update(status='diagnosing', active_trial=name);save(OUT/'summary.json',state)
        agent=REPO/'SubmissionAgent'
        (agent/'__init__.py').write_text(DIAG_SPEC['agent_text']['original'])
        expected=activate(weight, WEIGHTS, agent, COMP_SPEC, SPEC)
        (agent/'__init__.py').write_text(DIAG_SPEC['agent_text'][mode])
        expected['__init__.py']=DIAG_SPEC['agent_sha256'][mode]
        save(dest/'agent_manifest.json',expected)
        for n,h in expected.items(): assert sha(agent/n)==h,n
        for n,h in SPEC['base_files'].items(): assert sha(PAYLOAD/n)==h,n
        for n,h in COMP_SPEC['helper_sha256'].items(): assert sha(HELPERS/n)==h,n
        run([PY,str(HELPERS/'first_action_probe.py'),str(dest),str(seed),mode,
             '--myagent-module-path','SubmissionAgent','--opponent-module-path','Agents/BenchMark',
             '--color',color,'--num-validation','1','--make-log','0','--time-out','3.0',
             '--memory-limit','7.5','--result-dir',str(dest)],dest/'probe.log',timeout=180,
            deadline=DEADLINE,cwd=REPO,env=dict(env,PYTHONHASHSEED=str(seed)))
        row=read(dest/'first_action.json')
        assert row['status'] in ('first_action_completed','first_action_timeout')
        assert row['model_unloaded_before_action'] is True and row['full_match'] is False
        assert row['mode']==mode and row['seed']==seed and row['color']==color
        assert 0<len(row['cpu_affinity'])<=4 and 0<row['peak_rss_bytes']<7.5*1024**3
        assert len(row['team_action_seconds'][color])==1
        trace=read(dest/'trace_manifest.json');assert trace['steps']==0 and trace['frames']==1 and trace['completed'] is False
        reference=DIAG_SPEC['reference'][f'{weight}_{color}_{seed}']
        assert trace['initial_state_sha256']==reference['initial_state_sha256']
        assert trace['config_sha256']==reference['config_sha256']
        assert sha(dest/'rng_initial.json')==reference['rng_sha256']
        row.update(weight=weight, repeat=repeat, directory='trials/'+name, reference_action_checked=False)
        if row['status']=='first_action_completed':
            assert not row['action_failures'] and 0<=row['team_action_seconds'][color][0]<3.0
            if reference['actions'] is not None:
                assert row['actions']==reference['actions'], '初回行動が元の対戦と不一致'
                row['reference_action_checked']=True
            other=[r for r in state['trials'] if (r['weight'],r['color'],r['seed'])==(weight,color,seed) and r['status']=='first_action_completed']
            assert all(r['actions']==row['actions'] for r in other), '方式/反復で初回行動が不一致'
        else:
            assert len(row['action_failures'])==1 and row['action_failures'][0]['timeout']
            assert row['actions'] is None
        for n,h in expected.items(): assert sha(agent/n)==h,n
        for n,h in SPEC['base_files'].items(): assert sha(PAYLOAD/n)==h,n
        for n,h in COMP_SPEC['helper_sha256'].items(): assert sha(HELPERS/n)==h,n
        state['trials'].append(row);state['active_trial']=None;save(OUT/'summary.json',state)
        print('初回診断:',len(state['trials']),'/ 28',name,row['status'],flush=True)
    state.update(status='startup_diagnostics_complete_pending_recovery',diagnostic_status='complete')
except Exception as exc:
    state.update(status='failed',reason=str(exc),diagnostic_status='incomplete');raise
finally:
    report={'full_matches':0,'auto_adopt':False,'completed_trials':len(state['trials']), 'modes':{}}
    for mode in ('original','eager_dependency'):
        rows=[r for r in state['trials'] if r['mode']==mode]
        report['modes'][mode]=dict(trials=len(rows),first_action_completed=sum(r['status']=='first_action_completed' for r in rows),
            timeouts=sum(r['status']=='first_action_timeout' for r in rows),
            action_seconds=[r['team_action_seconds'][r['color']][0] for r in rows],
            agent_install_seconds=[r['agent_install_seconds'] for r in rows])
    report['status']=state['status']
    report['note']='タイムアウトを含む起動診断。既存81戦と合算しない。全対戦・提出適合・性能は未判定。'
    state['elapsed_seconds']=time.monotonic()-STARTED
    save(OUT/'summary.json',state);save(OUT/'startup_analysis.json',report)
    print('結果:',state['status'],'診断回数:',len(state['trials']),'保存先:',OUT)
