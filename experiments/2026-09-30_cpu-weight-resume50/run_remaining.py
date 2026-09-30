"""検証済み82カードを引継ぎ、元の計画順で未実行50カードだけを追加する。"""
from resume_verified import restore,provenance
from analyze_resume import analyze
from weight_inputs import activate
from check_outputs import check_outputs,check_pair

assert state['status']=='ready_to_evaluate' and not state['matches']
state.update(paired_checks=[])
try:
    state['status']='checking_inherited'
    restore('/kaggle/input',OUT,state,COMP_SPEC,SPEC)
    save(OUT/'summary.json',state)
    print('検証済み82戦を引継ぎ。残り50戦を実行します',flush=True)
    for phase,seed,color,opponent,candidate in COMP_SPEC['schedule'][82:]:
        assert state['resume_verified'] and len(state['matches'])>=82
        if time.monotonic()+11*60>=DEADLINE:raise TimeoutError('残り時間不足。比較は未完了として保存します')
        name=f'{phase}_{opponent}_{seed}_{color}_{candidate}'
        dest=OUT/'matches'/name;dest.mkdir(parents=True)
        state.update(status='evaluating',active_match=name);save(OUT/'summary.json',state)
        agent=REPO/'SubmissionAgent'
        (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['original'])
        expected=activate(candidate,WEIGHTS,agent,COMP_SPEC,SPEC)
        (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['eager_dependency'])
        expected['__init__.py']=COMP_SPEC['agent_sha256']['eager_dependency']
        save(dest/'agent_manifest.json',expected);shutil.copyfile(agent/'checkpoint.json',dest/'active_checkpoint.json')
        for n,h in expected.items():assert sha(agent/n)==h,n
        for n,h in SPEC['base_files'].items():assert sha(PAYLOAD/n)==h,n
        for n,h in COMP_SPEC['helper_sha256'].items():assert sha(HELPERS/n)==h,n
        module='H4' if opponent=='H4' else 'Agents/BenchMark'
        elapsed=run([PY,str(HELPERS/'compare_validate.py'),str(dest),str(seed),'A',
            '--myagent-module-path','SubmissionAgent','--opponent-module-path',module,
            '--color',color,'--num-validation','1','--make-log','0','--time-out','3.0','--memory-limit','7.5',
            '--result-dir',str(dest)],dest/'match.log',timeout=600,deadline=DEADLINE,cwd=REPO,
            env=dict(env,PYTHONHASHSEED=str(seed)))
        state['status']='checking_match'
        result=check_result(dest,color)
        assert 0<=result['score']<=1
        result.update(phase=phase,variant='A',candidate=candidate,seed=seed,opponent=opponent,
            weight_sha256=expected['model.pth'],elapsed_seconds=elapsed,directory='matches/'+name)
        result.update(check_outputs(dest,result))
        assert read(dest/'metrics.json')['cold_model_verified'] is True
        result['provenance']=provenance(dest,'current',OUT.name,state['origins']['current'],False)
        for n,h in expected.items():assert sha(agent/n)==h,n
        for n,h in SPEC['base_files'].items():assert sha(PAYLOAD/n)==h,n
        for n,h in COMP_SPEC['helper_sha256'].items():assert sha(HELPERS/n)==h,n
        group=[r for r in state['matches'] if (r['phase'],r['seed'],r['color'],r['opponent'])==(phase,seed,color,opponent)]+[result]
        if len(group)==3:
            state['status']='checking_pair'
            paths={r['candidate']:OUT/r['directory'] for r in group}
            assert set(paths)==set(COMP_SPEC['candidates'])
            for other in ('A26','B42'):assert check_pair(paths['L50'],paths[other])
            state['paired_checks'].append(dict(phase=phase,seed=seed,color=color,opponent=opponent,
                matched=True,candidates=COMP_SPEC['candidates']))
        state['matches'].append(result);state['active_match']=None;save(OUT/'summary.json',state)
        print('完走・検査:',len(state['matches']),'/ 132（今回',len(state['matches'])-82,'/ 50）',name,flush=True)
    assert len(state['matches'])==132 and len(state['paired_checks'])==44
    state['status']='weights_complete_pending_recovery'
    assert analyze(state,COMP_SPEC)['status']=='complete_pending_recovery'
except Exception as exc:
    state.update(failure_stage=state['status'],status='failed',reason=str(exc))
    if state.get('active_match'):state['error_matches']+=1
    raise
finally:
    state['elapsed_seconds']=time.monotonic()-STARTED
    save(OUT/'summary.json',state)
    report=analyze(state,COMP_SPEC);save(OUT/'analysis.json',report)
    print('結果:',state['status'],'完走:',len(state['matches']),'保存先:',OUT,flush=True)
    print('探索比較:',report['primary'],'独立追試候補:',report['selection_candidates'],flush=True)
