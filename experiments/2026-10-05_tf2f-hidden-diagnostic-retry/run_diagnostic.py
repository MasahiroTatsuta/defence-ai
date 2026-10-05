"""Notebook last cell: two pinned snapshots, six neutral one-step inferences."""
from weight_inputs import activate
import base64
assert state['status'] == 'ready_to_evaluate' and not state['matches']
state.update(performance_samples_added=0,auto_adopt=False)
try:
    agent = REPO/'SubmissionAgent'
    (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['original'])
    expected = activate('L50',WEIGHTS,agent,COMP_SPEC,SPEC)
    (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['eager_dependency'])
    expected['__init__.py'] = COMP_SPEC['agent_sha256']['eager_dependency']
    snapshots = []
    for pin in DIAG_EXEC['snapshots']:
        copied = OUT/(pin['label']+'_snapshot.pkl')
        if pin['label'] == 'new':
            copied.write_bytes(base64.b64decode(EMBEDDED_SNAPSHOT,validate=True))
        else:
            matches = [f for f in Path('/kaggle/input').rglob(pin['file']) if f.parent.name == pin['source_match']
                       and f.parents[2].name == pin['source_run']]
            path, = matches
            shutil.copyfile(path,copied)
        assert sha(copied) == pin['sha256'] and copied.stat().st_size == pin['bytes']
        snapshots.append(dict(path=str(copied),sha256=pin['sha256']))
    save(OUT/'diagnostic_config.json',dict(snapshots=snapshots))
    run([PY,str(HELPERS/'diagnose_hidden.py'),str(OUT/'diagnostic_config.json'),str(OUT)],
        OUT/'diagnostic.log',timeout=600,deadline=DEADLINE,cwd=REPO,env=dict(env,PYTHONHASHSEED='26100410'))
    result = read(OUT/'hidden_diagnostic.json')
    assert result['status'] == 'hidden_diagnostic_recorded'
    for n,h in expected.items():assert sha(agent/n) == h,n
    for n,h in {**COMP_SPEC['helper_sha256'],**EXTRA_SHA}.items():assert sha(HELPERS/n) == h,n
    state['status'] = 'batch_complete_pending_recovery'
except Exception as exc:
    state.update(failure_stage=state['status'],status='failed',reason=str(exc))
    raise
finally:
    state['elapsed_seconds'] = time.monotonic()-STARTED
    save(OUT/'summary.json',state)
    print('hidden診断:',state['status'],flush=True)
