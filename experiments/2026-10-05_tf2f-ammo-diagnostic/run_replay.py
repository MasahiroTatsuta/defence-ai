"""Notebook final cell: four separate processes per fixed condition, no warm-up."""
from weight_inputs import activate
from ammo_verify import verify_condition
assert state['status']=='ready_to_evaluate' and not state['matches']
state.update(replay_results=[],performance_samples_added=0,auto_adopt=False)
try:
    agent=REPO/'SubmissionAgent'
    (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['original'])
    expected=activate('L50',WEIGHTS,agent,COMP_SPEC,SPEC)
    (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['eager_dependency'])
    expected['__init__.py']=COMP_SPEC['agent_sha256']['eager_dependency']
    captures={}
    for path in Path('/kaggle/input').rglob('summary.json'):
        try:summary=read(path)
        except (ValueError,OSError):continue
        if summary.get('execution_id')!=EXEC_ID:continue
        assert summary['phase']==1 and summary['status']=='batch_complete_pending_recovery' and summary['error_matches']==0
        assert summary['planned_matches']==len(summary['matches'])==2
        for row in summary['matches']:
            source=path.parent/row['directory']
            for n,h in row['files_sha256'].items():assert sha(source/n)==h,n
            manifest=read(source/'feedback_capture_manifest.json')
            assert manifest['completed'] and manifest['enabled'] and len(manifest['snapshots'])==1
            entry=manifest['snapshots'][0]
            assert sha(source/entry['file'])==entry['sha256']
            assert sha(source/entry['full_input_file'])==entry['full_input_sha256']
            key=row['case'],row['variant'];assert key not in captures
            captures[key]=(source,entry,read(source/entry['full_input_file']),row,summary['job'])
    assert set(captures)=={(i,m) for i in JOB_SPEC['condition_indices'] for m in ('A','TF2F')}
    for index in JOB_SPEC['condition_indices']:
        condition=AMMO_EXEC['conditions'][index]
        dest=OUT/'replays'/f'condition{index:02d}';dest.mkdir(parents=True)
        source_records={}
        for label in ('A_original','TF2F_original','TF2F_repeat','TF2F_restored'):
            mode='A' if label.startswith('A_') else 'TF2F'
            source,entry,encoded,row,source_job=captures[(index,mode)]
            assert entry['asset']==condition['asset'] and entry['time_s']==condition['capture_time_s']
            source_records[mode]=dict(source_job=source_job,source_run=source.parts[-3],source_match=row['directory'],entry=entry)
            call=dest/label;call.mkdir()
            restore=str(condition['A_remaining']) if label=='TF2F_restored' else '-'
            run([PY,str(HELPERS/'replay_one.py'),str(source/entry['file']),entry['sha256'],str(call),restore],
                call/'replay.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=dict(env,PYTHONHASHSEED=str(row['seed'])))
        checked=verify_condition(dest,{m:(captures[(index,m)][1],captures[(index,m)][2]) for m in ('A','TF2F')},
            condition,read(agent/'model_config.json'))
        state['replay_results'].append(dict(condition_index=index,sources=source_records,check=checked,directory=str(dest.relative_to(OUT)),
            files_sha256={str(p.relative_to(dest)):sha(p) for p in dest.rglob('*') if p.is_file()}))
        save(OUT/'summary.json',state)
        print('4推論・元再現/陰性対照成功:',condition['condition'],flush=True)
    assert len(state['replay_results'])*4==JOB_SPEC['planned_inferences']
    for n,h in expected.items():assert sha(agent/n)==h,n
    for n,h in {**COMP_SPEC['helper_sha256'],**EXTRA_SHA}.items():assert sha(HELPERS/n)==h,n
    state['status']='batch_complete_pending_recovery'
except Exception as exc:
    state.update(failure_stage=state['status'],status='failed',reason=str(exc));raise
finally:
    state['elapsed_seconds']=time.monotonic()-STARTED
    save(OUT/'summary.json',state)
    print('再推論診断:',state['status'],'条件:',len(state['replay_results']),flush=True)
