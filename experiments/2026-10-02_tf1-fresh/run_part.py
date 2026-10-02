"""Notebook cell 4: one frozen 40-match exploration part."""
from weight_inputs import activate
from fallback_verify import check_match, pair_check
from export_fallback import export

assert state['status'] == 'ready_to_evaluate' and not state['matches']
PART_SPEC = COMP_SPEC['parts'][PART-1]
assert PART_SPEC['part'] == PART and state['part'] == PART
state.update(pair_checks=[], performance_samples_added=0, auto_adopt=False)
try:
    for index, card in enumerate(PART_SPEC['schedule']):
        if time.monotonic()+11*60 >= DEADLINE:
            raise TimeoutError('残り時間不足。未完了として原票を保存します')
        seed, color, variant = card['seed'], card['color'], card['variant']
        opponent = 'H4' if card['opponent']=='H4' else 'Agents/BenchMark'
        name = f"{index:02d}_{seed}_{color}_{card['opponent']}_{variant}"
        dest = OUT/'matches'/name
        dest.mkdir(parents=True)
        state.update(status='evaluating', active_match=name)
        save(OUT/'summary.json',state)
        agent = REPO/'SubmissionAgent'
        (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['original'])
        expected = activate('L50', WEIGHTS, agent, COMP_SPEC, SPEC)
        (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['eager_dependency'])
        expected['__init__.py'] = COMP_SPEC['agent_sha256']['eager_dependency']
        save(dest/'agent_manifest.json',expected)
        shutil.copyfile(agent/'checkpoint.json',dest/'active_checkpoint.json')
        for n,h in expected.items(): assert sha(agent/n)==h,n
        for n,h in SPEC['base_files'].items(): assert sha(PAYLOAD/n)==h,n
        for n,h in COMP_SPEC['helper_sha256'].items(): assert sha(HELPERS/n)==h,n
        elapsed = run([PY,str(HELPERS/'fallback_validate.py'),str(dest),str(seed),variant,
            '--myagent-module-path','SubmissionAgent','--opponent-module-path',opponent,
            '--color',color,'--num-validation','1','--make-log','0','--time-out','3.0',
            '--memory-limit','7.5','--result-dir',str(dest)], dest/'match.log',
            timeout=600,deadline=DEADLINE,cwd=REPO,env=dict(env,PYTHONHASHSEED=str(seed)))
        state['status'] = 'checking_match'
        result = dict(check_result(dest,color), **card, candidate='L50',elapsed_seconds=elapsed,
            weight_sha256=expected['model.pth'],directory='matches/'+name)
        result.update(check_match(dest,result,None))
        result['exported_csv'] = export(dest,result)
        for n,h in expected.items(): assert sha(agent/n)==h,n
        for n,h in SPEC['base_files'].items(): assert sha(PAYLOAD/n)==h,n
        for n,h in COMP_SPEC['helper_sha256'].items(): assert sha(HELPERS/n)==h,n
        if index % 2 == 1:
            base = state['matches'][-1]
            assert {base['variant'],variant} == {'A','TF1'}
            assert all(base[k]==card[k] for k in ('phase','seed','color','opponent'))
            paths = {base['variant']:OUT/base['directory'],variant:dest}
            checked = pair_check(paths['A'],paths['TF1'])
            state['pair_checks'].append(dict(seed=seed,color=color,opponent=card['opponent'],**checked))
        result['files_sha256'] = {str(p.relative_to(dest)):sha(p) for p in sorted(dest.rglob('*')) if p.is_file()}
        state['matches'].append(result)
        state['active_match'] = None
        save(OUT/'summary.json',state)
        print('完走・検査:',len(state['matches']),'/',PART_SPEC['planned_matches'],name,flush=True)
    assert len(state['pair_checks'])==20 and len(state['matches'])==40
    state['status'] = 'part_complete_pending_recovery'
except Exception as exc:
    state.update(failure_stage=state['status'],status='failed',reason=str(exc))
    if state.get('active_match'): state['error_matches'] += 1
    raise
finally:
    state['elapsed_seconds'] = time.monotonic()-STARTED
    save(OUT/'summary.json',state)
    print('結果:',state['status'],'完走:',len(state['matches']),'保存先:',OUT,flush=True)
    print('全4回160試合の回収照合前は性能未判定。候補採用・次回開始は自動で行いません。',flush=True)
