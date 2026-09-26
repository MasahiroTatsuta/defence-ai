"""Notebook cell 4: Aを保存版4と照合後、B/Cへ。全24戦。"""
from compare_results import baseline_check,pair_check
assert state['status']=='ready_to_evaluate' and not state['matches']
state['reproducibility']=[];state['baseline_checks']=[]
try:
    state['status']='comparing'
    for variant in ('A','B','C'):
        if variant!='A':assert len(state['baseline_checks'])==8 and all(state['baseline_checks'])
        for seed in DIAG_SPEC['seeds']:
            for color in ('Red','Blue'):
                pair=[]
                for repeat in range(2):
                    if time.monotonic()+11*60>=DEADLINE:raise TimeoutError('比較の時間予算が不足しています')
                    name=f'{variant}_{seed}_{color}_{repeat}'
                    dest=OUT/'matches'/name;dest.mkdir(parents=True)
                    state['active_match']=name;save(OUT/'summary.json',state)
                    diag_env=dict(env,PYTHONHASHSEED=str(seed))
                    elapsed=run([PY,str(HELPERS/'compare_validate.py'),str(dest),str(seed),variant,
                        '--myagent-module-path','SubmissionAgent','--opponent-module-path','H4',
                        '--color',color,'--num-validation','1','--make-log','0',
                        '--time-out','3.0','--memory-limit','7.5','--result-dir',str(dest)],
                        dest/'match.log',timeout=600,deadline=DEADLINE,cwd=REPO,env=diag_env)
                    result=check_result(dest,color);trace=read(dest/'trace_manifest.json');decision=read(dest/'decision_manifest.json')
                    assert trace['completed'] and trace['frames']==trace['steps']+1 and trace['steps']>0
                    assert decision['completed'] and decision['frames']==trace['steps'] and decision['variant']==variant
                    assert trace['uncompressed_bytes']<=128*1024**2 and decision['uncompressed_bytes']<=128*1024**2
                    if variant!='B':assert decision['changed_actions']==decision['return_actions']==0
                    for filename,expected in SPEC['agent_files'].items():assert sha(REPO/'SubmissionAgent'/filename)==expected
                    for filename,expected in SPEC['base_files'].items():assert sha(PAYLOAD/filename)==expected
                    for filename,expected in DIAG_SPEC['helper_sha256'].items():assert sha(HELPERS/filename)==expected
                    result.update(variant=variant,opponent='H4',seed=seed,repeat=repeat,elapsed_seconds=elapsed,
                        directory='matches/'+name,trace=trace,decision=decision)
                    state['matches'].append(result);state['active_match']=None
                    save(OUT/'summary.json',state)
                    if variant=='A':
                        state['status']='checking_baseline'
                        try:state['baseline_checks'].append(baseline_check(dest,DIAG_SPEC['baseline'][f'{seed}_{color}']))
                        except Exception:
                            state['status']='baseline_mismatch';raise
                        state['status']='comparing'
                    pair.append(dest);save(OUT/'summary.json',state)
                    print('比較完走:',len(state['matches']),'/ 24',name,flush=True)
                comparison=pair_check(*pair)
                comparison.update(first=str(pair[0].relative_to(OUT)),second=str(pair[1].relative_to(OUT)),variant=variant,seed=seed,color=color)
                state['reproducibility'].append(comparison);save(OUT/'summary.json',state)
                if not comparison['matched']:
                    state['status']='reproducibility_failed';raise RuntimeError('同条件反復が不一致。追加条件を停止し回収してください。')
    assert len(state['matches'])==24 and len(state['reproducibility'])==12
    guard_rows=[r for r in state['matches'] if r['variant']=='B']
    state.update(status='comparison_complete_pending_recovery',
        guard_changed_actions=sum(r['decision']['changed_actions'] for r in guard_rows),
        guard_effect_exercised=any(r['decision']['changed_actions']>0 for r in guard_rows),
        note='24戦は4条件×3案×2反復。性能採否/24独立標本とは扱わない。原本照合と護衛/射撃診断は回収後。')
except Exception as exc:
    if state['status'] not in ('baseline_mismatch','reproducibility_failed'):state['status']='failed'
    state['reason']=str(exc)
    if state.get('active_match'):state['error_matches']+=1
    raise
finally:
    state['elapsed_seconds']=time.monotonic()-STARTED
    save(OUT/'summary.json',state)
    print('比較結果:',state['status'],'完走:',len(state['matches']),'保存先:',OUT)
