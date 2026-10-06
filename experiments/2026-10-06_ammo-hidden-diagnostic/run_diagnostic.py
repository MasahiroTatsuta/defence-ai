"""One Notebook allocation: full evidence -> independent strict gate -> remaining8."""
from weight_inputs import activate
from evidence_verify import diagnostic_results,resume_condition,verify_call
from ammo_core import parent_values
import socket
assert state['status']=='ready_to_evaluate' and not state['matches']
state.update(performance_samples_added=0,auto_adopt=False,diagnostic_results={},resume_results=[],resume_started=False)
try:
    agent=REPO/'SubmissionAgent'
    (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['original'])
    expected=activate('L50',WEIGHTS,agent,COMP_SPEC,SPEC)
    (agent/'__init__.py').write_text(COMP_SPEC['agent_text']['eager_dependency'])
    expected['__init__.py']=COMP_SPEC['agent_sha256']['eager_dependency']
    parent_pid=os.getpid();save(OUT/'notebook_parent.json',dict(pid=parent_pid,hostname=socket.gethostname()))
    inputs={}
    for path in Path('/kaggle/input').rglob('summary.json'):
        try:summary=read(path)
        except (ValueError,OSError):continue
        if summary.get('execution_id')!=DIAG_EXEC['source_execution_id']:continue
        assert summary['job'] in (1,3,4) and summary['status']=='batch_complete_pending_recovery' and summary['error_matches']==0
        assert len(summary['matches'])==2
        assert summary['job'] not in inputs;inputs[summary['job']]=(path.parent,summary)
    assert set(inputs)=={1,3,4}
    sources={}
    for pin in DIAG_EXEC['states']:
        root,summary=inputs[pin['source_job']]
        assert root.name==pin['source_run']
        row=next(r for r in summary['matches'] if r['case']==pin['condition_index'] and r['variant']==pin['variant'])
        assert row['directory']==pin['source_match'] and row['seed']==pin['seed']
        original=root/row['directory']
        for n,h in row['files_sha256'].items():assert sha(original/n)==h,n
        manifest=read(original/'feedback_capture_manifest.json')
        assert sha(original/'feedback_capture_manifest.json')==pin['manifest_sha256'] and manifest['snapshots']==[pin['entry']]
        dest=OUT/'sources'/pin['local_name'];dest.mkdir(parents=True)
        for source_name,new_name in ((pin['entry']['file'],'snapshot.pkl'),(pin['entry']['full_input_file'],'input.json'),
            ('feedback_capture_manifest.json','manifest.json'),('standalone_policy_source.py','standalone_policy_source.py'),
            ('cpu_model_environment.json','source_cpu.json')):
            shutil.copyfile(original/source_name,dest/new_name)
        assert sha(dest/'snapshot.pkl')==pin['entry']['sha256'] and sha(dest/'input.json')==pin['entry']['full_input_sha256']
        encoded=read(dest/'input.json')
        extended=dict(pin,encoded=encoded,native_remaining=parent_values(encoded['observation'])[17],notebook_parent_pid=parent_pid)
        sources[(pin['condition_index'],pin['variant'])]=extended
    config=read(agent/'model_config.json')
    call_env=dict(env,AMMO_DIAGNOSTIC_PARENT_PID=str(parent_pid))
    identity=None
    def call(pin,dest,remaining,monitored,strict):
        global identity
        dest.mkdir(parents=True)
        run([PY,str(HELPERS/'evidence_one.py'),str(OUT/'sources'/pin['local_name']/'snapshot.pkl'),pin['entry']['sha256'],
            str(dest),remaining,'on' if monitored else 'off','strict' if strict else 'diagnostic'],
            dest/'replay.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=dict(call_env,PYTHONHASHSEED=str(pin['seed'])))
        observed=read(dest/'cpu_identity.json')
        if identity is None:
            identity=observed;assert identity['hostname']==socket.gethostname();save(OUT/'cpu_identity.json',identity)
        assert observed==identity, 'same Notebook CPU identity changed'
    state['status']='diagnosing';save(OUT/'summary.json',state)
    diagnostic_pins=dict(success_state=sources[(0,'A')],failed_state=sources[(1,'A')])
    for label,pin in diagnostic_pins.items():
        for tag in DIAG_EXEC['diagnostic_order']:
            call(pin,OUT/'diagnostics'/label/tag,'-',tag.startswith('monitored'),False)
            print('側録:',label,tag,flush=True)
    rows,gate=diagnostic_results(OUT/'diagnostics',diagnostic_pins,config,identity,expected['model.pth'])
    save(OUT/'diagnostic_gate.json',gate)
    state.update(diagnostic_results=rows,diagnostic_gate=gate,diagnostic_forward_calls=8)
    save(OUT/'summary.json',state)
    if gate['resume_allowed']:
        state.update(status='resuming',resume_started=True);save(OUT/'summary.json',state)
        for index in DIAG_EXEC['conditional_resume_conditions']:
            condition=DIAG_EXEC['conditions'][index];dest=OUT/'replays'/f'condition{index:02d}'
            for label in DIAG_EXEC['resume_order']:
                mode='A' if label.startswith('A_') else 'TF2F'
                restore=str(condition['A_remaining']) if label=='TF2F_restored' else '-'
                call(sources[(index,mode)],dest/label,restore,False,True)
            checked=resume_condition(dest,{m:sources[(index,m)] for m in ('A','TF2F')},condition,config,identity,expected['model.pth'])
            state['resume_results'].append(dict(condition_index=index,check=checked))
            save(OUT/'summary.json',state)
            print('元厳密再現・同入力対照・残弾介入成功:',condition['condition'],flush=True)
        assert len(state['resume_results'])==2
        state['resume_status']='all_remaining8_strictly_verified'
    else:
        state['resume_status']='blocked_by_original_or_repeat_or_monitor_exact_checks'
        assert not state['resume_results'] and not state['resume_started']
    for n,h in expected.items():assert sha(agent/n)==h,n
    for n,h in {**COMP_SPEC['helper_sha256'],**EXTRA_SHA}.items():assert sha(HELPERS/n)==h,n
    state['status']='batch_complete_pending_recovery'
except Exception as exc:
    state.update(failure_stage=state['status'],status='failed',reason=str(exc));raise
finally:
    state['elapsed_seconds']=time.monotonic()-STARTED
    save(OUT/'summary.json',state)
    print('hidden証拠診断:',state['status'],'再開:',state.get('resume_status'),'残り推論検証:',4*len(state['resume_results']),flush=True)
