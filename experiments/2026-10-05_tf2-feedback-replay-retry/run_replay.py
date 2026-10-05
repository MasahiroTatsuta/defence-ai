"""Notebook final cell: frozen9 snapshots, first1 and remaining8 in separate jobs."""
from weight_inputs import activate
assert state['status'] == 'ready_to_evaluate' and not state['matches']
state.update(replay_results=[],performance_samples_added=0,auto_adopt=False)
try:
    agent = REPO/'SubmissionAgent'
    (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['original'])
    expected = activate('L50',WEIGHTS,agent,COMP_SPEC,SPEC)
    (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['eager_dependency'])
    expected['__init__.py'] = COMP_SPEC['agent_sha256']['eager_dependency']
    sources = {}
    for path in Path('/kaggle/input').rglob('summary.json'):
        try: summary = read(path)
        except (ValueError,OSError): continue
        if summary.get('execution_id') == RETRY_EXEC['original_execution_id'] and summary.get('job') in (1,2,3):
            assert summary['status'] == 'batch_complete_pending_recovery' and summary['error_matches'] == 0
            assert summary['job'] not in sources
            sources[summary['job']] = (path.parent,summary)
    assert set(sources) == {1,2,3}
    found = []
    for job,(root,summary) in sorted(sources.items()):
        assert len(summary['matches']) == (2 if job==1 else 4 if job==2 else 6)
        for row in summary['matches']:
            if not row['capture_enabled']: continue
            source = root/row['directory']
            manifest = read(source/'feedback_capture_manifest.json')
            assert manifest['completed'] and manifest['enabled'] and manifest['case'] == row['capture_case']
            assert sha(source/'feedback_capture_manifest.json') == row['files_sha256']['feedback_capture_manifest.json']
            for entry in manifest['snapshots']:
                assert sha(source/entry['file']) == entry['sha256'] == row['files_sha256'][entry['file']]
                found.append((job,root,row,source,entry))
    assert len(found) == 9
    for i,(_,_,row,source,entry) in enumerate(found):
        pin = RETRY_EXEC['snapshots'][i]
        assert entry['sha256'] == pin['sha256'] and entry['bytes'] == pin['bytes']
        assert entry['asset'] == pin['asset'] and entry['time_s'] == pin['time_s']
        assert row['seed'] == pin['seed'] and row['case'] == pin['case']
    for index in JOB_SPEC['snapshot_indices']:
        job,root,row,source,entry = found[index]
        name = f"snapshot{index:02d}_case{row['case']:02d}"
        dest = OUT/'replays'/name
        dest.mkdir(parents=True)
        shutil.copyfile(source/entry['file'],dest/'snapshot.pkl')
        shutil.copyfile(source/'feedback_capture_manifest.json',dest/'capture_manifest.json')
        run([PY,str(HELPERS/'replay_snapshots.py'),str(dest/'snapshot.pkl'),entry['sha256'],str(dest)],
            dest/'replay.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=dict(env,PYTHONHASHSEED=str(row['seed'])))
        result = read(dest/'replay_result.json')
        assert result['status'] == 'one_step_replay_verified' and result['performance_samples_added'] == 0
        state['replay_results'].append(dict(snapshot_index=index,source_job=job,source_run=root.name,
            source_match=row['directory'],source_entry=entry,directory='replays/'+name,result=result,
            files_sha256={str(p.relative_to(dest)):sha(p) for p in dest.iterdir() if p.is_file()}))
        save(OUT/'summary.json',state)
    assert len(state['replay_results']) == len(JOB_SPEC['snapshot_indices'])
    for n,h in expected.items(): assert sha(agent/n) == h,n
    for n,h in {**COMP_SPEC['helper_sha256'],**EXTRA_SHA}.items(): assert sha(HELPERS/n) == h,n
    state['status'] = 'batch_complete_pending_recovery'
except Exception as exc:
    state.update(failure_stage=state['status'],status='failed',reason=str(exc))
    raise
finally:
    state['elapsed_seconds'] = time.monotonic()-STARTED
    save(OUT/'summary.json',state)
    print('再推論診断:',state['status'],'記録:',len(state['replay_results']),flush=True)
