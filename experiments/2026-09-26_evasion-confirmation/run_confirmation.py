"""4再現戦→80独立比較戦。設定と解析条件を事前固定し、全結果を逐次保存。"""
from analyze import analyze
from check_outputs import check_outputs,check_anchor,check_pair
assert state['status']=='ready_to_evaluate' and not state['matches']
state.update(anchor_checks=[],paired_checks=[])
try:
    for phase,seed,color,variant in DIAG_SPEC['schedule']:
        if phase=='evaluation':assert state['anchor_checks']==[True]*4
        if time.monotonic()+11*60>=DEADLINE:raise TimeoutError('残り時間不足。未完了結果は採用しません')
        name=f'{phase}_{variant}_{seed}_{color}'
        dest=OUT/'matches'/name;dest.mkdir(parents=True)
        state.update(status='evaluating',active_match=name);save(OUT/'summary.json',state)
        elapsed=run([PY,str(HELPERS/'compare_validate.py'),str(dest),str(seed),variant,
            '--myagent-module-path','SubmissionAgent','--opponent-module-path','H4',
            '--color',color,'--num-validation','1','--make-log','0','--time-out','3.0','--memory-limit','7.5',
            '--result-dir',str(dest)],dest/'match.log',timeout=600,deadline=DEADLINE,cwd=REPO,
            env=dict(env,PYTHONHASHSEED=str(seed)))
        result=check_result(dest,color)
        result.update(phase=phase,variant=variant,seed=seed,opponent='H4',elapsed_seconds=elapsed,directory='matches/'+name)
        result.update(check_outputs(dest,result))
        for filename,expected in SPEC['agent_files'].items():assert sha(REPO/'SubmissionAgent'/filename)==expected
        for filename,expected in SPEC['base_files'].items():assert sha(PAYLOAD/filename)==expected
        for filename,expected in DIAG_SPEC['helper_sha256'].items():assert sha(HELPERS/filename)==expected
        state['matches'].append(result);state['active_match']=None;save(OUT/'summary.json',state)
        if phase=='anchor':
            state['status']='checking_anchor'
            try:state['anchor_checks'].append(check_anchor(dest,DIAG_SPEC['baseline'][f'{variant}_{color}']))
            except Exception:
                state['status']='anchor_mismatch';raise
        else:
            pair=[r for r in state['matches'] if r['phase']=='evaluation' and r['seed']==seed and r['color']==color]
            if len(pair)==2:
                pair={r['variant']:OUT/r['directory'] for r in pair}
                state['status']='checking_pair'
                try:assert check_pair(pair['A'],pair['C'])
                except Exception:
                    state['status']='pair_mismatch';raise
                state['paired_checks'].append(dict(seed=seed,color=color,matched=True))
        state['status']='evaluating';save(OUT/'summary.json',state)
        print('完走:',len(state['matches']),'/ 84',name,flush=True)
    assert len(state['matches'])==84 and len(state['paired_checks'])==40 and state['anchor_checks']==[True]*4
    state['status']='evasion_complete_pending_recovery'
except Exception as exc:
    if state['status'] not in ('anchor_mismatch','pair_mismatch'):state['status']='failed'
    state['reason']=str(exc)
    if state.get('active_match'):state['error_matches']+=1
    raise
finally:
    state['elapsed_seconds']=time.monotonic()-STARTED
    save(OUT/'summary.json',state)
    report=analyze(state,DIAG_SPEC)
    save(OUT/'analysis.json',report)
    print('結果:',state['status'],'完走:',len(state['matches']),'保存先:',OUT)
    print('比較判定:',report['primary'])
