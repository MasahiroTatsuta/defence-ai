"""Notebook cell 4: H4のみ、2seed×赤青×同条件2回。差が出たら停止。"""
assert state['status'] == 'ready_to_evaluate' and not state['matches']
state['reproducibility'] = []
try:
    state['status'] = 'diagnosing'
    for seed in DIAG_SPEC['seeds']:
        for color in ('Red','Blue'):
            pair = []
            for repeat in range(2):
                if time.monotonic()+11*60 >= DEADLINE:
                    raise TimeoutError('診断の時間予算が不足しています')
                name = f'{seed}_{color}_{repeat}'
                dest = OUT/'matches'/name
                dest.mkdir(parents=True)
                state['active_match'] = name
                save(OUT/'summary.json',state)
                diag_env = dict(env,PYTHONHASHSEED=str(seed))
                elapsed = run([PY,str(HELPERS/'trace_validate.py'),str(dest),str(seed),
                    '--myagent-module-path','SubmissionAgent','--opponent-module-path','H4',
                    '--color',color,'--num-validation','1','--make-log','0',
                    '--time-out','3.0','--memory-limit','7.5','--result-dir',str(dest)],
                    dest/'match.log',timeout=600,deadline=DEADLINE,cwd=REPO,env=diag_env)
                result = check_result(dest,color)
                trace = read(dest/'trace_manifest.json')
                assert trace['completed'] and trace['frames'] == trace['steps']+1 and trace['steps'] > 0
                assert trace['uncompressed_bytes'] <= 128*1024**2
                for filename,expected in SPEC['agent_files'].items():
                    assert sha(REPO/'SubmissionAgent'/filename) == expected
                for filename,expected in SPEC['base_files'].items():
                    assert sha(PAYLOAD/filename) == expected
                for filename,expected in DIAG_SPEC['helper_sha256'].items():
                    assert sha(HELPERS/filename) == expected
                result.update(opponent='H4',seed=seed,repeat=repeat,elapsed_seconds=elapsed,
                    directory='matches/'+name,trace=trace)
                state['matches'].append(result)
                state['active_match'] = None
                save(OUT/'summary.json',state)
                pair.append(dest)
                print('診断完走:',len(state['matches']),'/ 8',name,flush=True)
            from compare_trace import compare
            comparison = compare(*pair)
            comparison.update(first=str(pair[0].relative_to(OUT)),second=str(pair[1].relative_to(OUT)),seed=seed,color=color)
            state['reproducibility'].append(comparison)
            save(OUT/'summary.json',state)
            if not comparison['matched']:
                state['status'] = 'reproducibility_failed'
                raise RuntimeError('同条件2回が一致しません。追加seedを実行せず回収して差を確認してください。')
    assert len(state['matches']) == 8 and len(state['reproducibility']) == 4
    state.update(status='trace_complete_pending_recovery',
        note='時系列診断8戦完了。Internet Off metadata・全traceと再現性を回収照合。強さの採否には使わない。')
except Exception as exc:
    if state['status'] != 'reproducibility_failed':
        state['status'] = 'failed'
    state['reason'] = str(exc)
    if state.get('active_match'):
        state['error_matches'] += 1
    raise
finally:
    state['elapsed_seconds'] = time.monotonic()-STARTED
    save(OUT/'summary.json',state)
    print('診断結果:',state['status'],'完走:',len(state['matches']),'保存先:',OUT)
