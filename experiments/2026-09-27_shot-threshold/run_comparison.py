"""A8戦を保存版6へ照合後、D8戦。全16戦は診断だけで採用しない。"""
from check_outputs import check_outputs,check_anchor,check_pair
from compare_results import pair_check
from analyze import analyze
assert state['status']=='ready_to_evaluate' and not state['matches']
state.update(baseline_checks=[],reproducibility=[],initial_pairs=[])
try:
    for variant in ('A','D'):
        if variant=='D':assert state['baseline_checks']==[True]*8
        for seed in DIAG_SPEC['seeds']:
            for color in ('Red','Blue'):
                pair=[]
                for repeat in (0,1):
                    if time.monotonic()+11*60>=DEADLINE:raise TimeoutError('残り時間不足。未完了診断は採用しません')
                    name=f'{variant}_{seed}_{color}_{repeat}'
                    dest=OUT/'matches'/name;dest.mkdir(parents=True)
                    state.update(status='comparing',active_match=name);save(OUT/'summary.json',state)
                    elapsed=run([PY,str(HELPERS/'compare_validate.py'),str(dest),str(seed),variant,
                        '--myagent-module-path','SubmissionAgent','--opponent-module-path','H4','--color',color,
                        '--num-validation','1','--make-log','0','--time-out','3.0','--memory-limit','7.5','--result-dir',str(dest)],
                        dest/'match.log',timeout=600,deadline=DEADLINE,cwd=REPO,env=dict(env,PYTHONHASHSEED=str(seed)))
                    result=check_result(dest,color)
                    result.update(variant=variant,seed=seed,repeat=repeat,opponent='H4',elapsed_seconds=elapsed,directory='matches/'+name)
                    result.update(check_outputs(dest,result))
                    for filename,expected in SPEC['agent_files'].items():assert sha(REPO/'SubmissionAgent'/filename)==expected
                    for filename,expected in SPEC['base_files'].items():assert sha(PAYLOAD/filename)==expected
                    for filename,expected in DIAG_SPEC['helper_sha256'].items():assert sha(HELPERS/filename)==expected
                    state['matches'].append(result);state['active_match']=None;save(OUT/'summary.json',state)
                    if variant=='A':
                        state['status']='checking_baseline'
                        try:state['baseline_checks'].append(check_anchor(dest,DIAG_SPEC['baseline'][f'{seed}_{color}']))
                        except Exception:
                            state['status']='baseline_mismatch';raise
                    else:
                        state['status']='checking_initial_pair'
                        try:assert check_pair(OUT/f'matches/A_{seed}_{color}_{repeat}',dest)
                        except Exception:
                            state['status']='initial_pair_mismatch';raise
                        state['initial_pairs'].append(dict(seed=seed,color=color,repeat=repeat,matched=True))
                    state['status']='comparing';pair.append(dest);save(OUT/'summary.json',state)
                    print('完走:',len(state['matches']),'/16',name,flush=True)
                compared=pair_check(*pair)
                compared.update(variant=variant,seed=seed,color=color,first=str(pair[0].relative_to(OUT)),second=str(pair[1].relative_to(OUT)))
                state['reproducibility'].append(compared);save(OUT/'summary.json',state)
                if not compared['matched']:
                    state['status']='reproducibility_failed';raise RuntimeError('反復の物理/観測ログ不一致。追加条件を停止します')
    assert len(state['matches'])==16 and len(state['reproducibility'])==8 and len(state['initial_pairs'])==8
    state['status']='shot_complete_pending_recovery'
except Exception as exc:
    if state['status'] not in ('baseline_mismatch','initial_pair_mismatch','reproducibility_failed'):state['status']='failed'
    state['reason']=str(exc)
    if state.get('active_match'):state['error_matches']+=1
    raise
finally:
    state['elapsed_seconds']=time.monotonic()-STARTED
    save(OUT/'summary.json',state)
    report=analyze(state,DIAG_SPEC);save(OUT/'analysis.json',report)
    print('診断結果:',state['status'],'完走:',len(state['matches']),'保存先:',OUT)
    print('記述集計:',report)
