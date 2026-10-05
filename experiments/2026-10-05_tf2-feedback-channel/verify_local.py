"""Stdlib/stub checks only; actual simulator/NN validation must run on Kaggle."""
import ast
import copy
import random
import struct
from types import SimpleNamespace
from campaign_common import *


def reject(call):
    try: call()
    except (AssertionError,ValueError,KeyError): return
    raise AssertionError('invalid fixture accepted')


def main():
    p=plan();sys.path.append(str(FROZEN/'helpers'))
    for f in HERE.glob('*.py'): ast.parse(f.read_text())
    for j in p['jobs']:
        cells=codes(read(ROOT/j['notebook']));assert len(cells)==4
        for c in cells:ast.parse(c)
        values={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(cells[0]).body
            if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in
            ('COMP_SPEC','HELPER_FILES','COMP_FILES','EXTRA_FILES','EXTRA_SHA','JOB_SPEC','CHANNEL_EXEC')}
        assert values['COMP_SPEC']==read(RESUME/'manifest.json')
        assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in {**values['HELPER_FILES'],**values['COMP_FILES']}.items()}==p['core_helper_sha256']
        assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in values['EXTRA_FILES'].items()}==p['extra_helper_sha256']
        assert values['JOB_SPEC']['schedule']==j['schedule'] and values['CHANNEL_EXEC']==read(HERE/'execution.json')
        assert cells[3]==(HERE/'run_batch.py').read_text()
    # Exercise the actual AST insertion class without executing simulator main.
    wrapper=ast.parse((HERE/'channel_validate.py').read_text())
    wrapper_main=next(n for n in wrapper.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    insertion=next(n for n in wrapper_main.body if isinstance(n,ast.ClassDef) and n.name=='Insert')
    counts=dict(imports=0,init=0,flush=0,close=0,install=0,metrics=0)
    ns=dict(ast=ast,counts=counts)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[insertion],type_ignores=[])),'local_AST_fixture','exec'),ns)
    source=ast.parse((HERE/'shared_validate.py').read_text())
    function=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    changed=ns['Insert']().visit(function)
    assert counts==dict(imports=1,init=1,flush=1,close=1,install=1,metrics=1)
    compile(ast.fix_missing_locations(ast.Module(body=[changed],type_ignores=[])),'transformed_main_not_executed','exec')
    from channel_core import selected_history,feedback
    row=dict(time=0.,changed=True,raw_nn_action=[dict(target=3)],effective_deploy_action=[dict(target=1)],
             candidates=[dict(selected=True,gates=dict(range_ok=False,launchable=True,simultaneous_ok=True))],
             decision=dict(trigger=True,chosen_target=1))
    history=selected_history(row);actual=[.2,.1,1.,0.,1.,0.,0.,0.,0.]+[.5]*21
    changed,enabled=feedback(actual,history,True)
    assert enabled and changed[3:9]==[1,0,0,0,0,0] and actual[3:9]==[0.,1.,0.,0.,0.,0.]
    assert feedback(actual,history,False)==(actual,False)
    assert feedback(actual,None,True)==(actual,False)
    invalid=copy.deepcopy(row);invalid['candidates'][0]['gates']['range_ok']=True
    reject(lambda:selected_history(invalid))
    reject(lambda:feedback([0.]*30,history,True))
    reject(lambda:feedback(actual[:-1],history,True))
    # Real callback with ndarray and Agent stubs: no local NumPy/model imports.
    class Array:
        def __init__(self,values):
            self.values=list(values);self.shape=(len(values),);self.size=len(values)
            self.dtype=SimpleNamespace(str='<f4',kind='f')
        def __len__(self):return len(self.values)
        def __getitem__(self,key):return self.values[key]
        def __setitem__(self,key,value):self.values[key]=value
        def copy(self):return Array(self.values)
        def tobytes(self,order='C'):return struct.pack('<'+'f'*len(self.values),*self.values)
        def tolist(self):return list(self.values)
    class Scalar: pass
    sys.modules['numpy']=SimpleNamespace(ndarray=Array,generic=Scalar)
    from channel_runtime import SharedRuntime,OriginalRuntime
    runtime=SharedRuntime.__new__(SharedRuntime)
    runtime.channel_mode='TF2F';runtime.channel_pending={};runtime.channel_history={'actor':history}
    runtime.channel_step_seconds=0.;runtime.channel_seconds=[];runtime.channel_changes=0;runtime.channel_first_change=None
    runtime.rng_digest=lambda:hashlib.sha256(repr(random.getstate()).encode()).hexdigest()
    buffer=Array(actual[:9]);info=SimpleNamespace(launchFlag=True,target=SimpleNamespace(to_json=lambda:lambda:{'truth':'own-target'}),lastShotTimes={'own-target':0.})
    agent=SimpleNamespace(getFullName=lambda:'actor',use_parent_last_action=True,last_action_dim=9,parent_dim=30,
        parents={'own':object()},manager=SimpleNamespace(getElapsedTime=lambda:3.,getTime=lambda:3.),
        actionInfos={'asset':info},last_action_obs={'asset':buffer})
    parent=SimpleNamespace(isAlive=lambda:True,getFullName=lambda:'asset')
    rng=random.getstate();answer=Array(actual);before=answer.tobytes();buffer_before=buffer.tobytes()
    result=runtime.parent_observation(agent,parent,answer)
    assert result[3:9]==[1,0,0,0,0,0] and answer.tobytes()==before and buffer.tobytes()==buffer_before
    assert info.lastShotTimes=={'own-target':0.} and info.launchFlag and random.getstate()==rng
    dead=SimpleNamespace(isAlive=lambda:False)
    assert runtime.parent_observation(agent,dead,answer) is answer
    # env.step can construct next observations before flushing the current action.
    future=copy.deepcopy(runtime.channel_pending[(3.,'actor')]);future['time']=4.
    runtime.channel_pending[(4.,'actor')]=future
    recorded=[];runtime.channel_stream=SimpleNamespace(write=lambda r:recorded.append(copy.deepcopy(r)))
    runtime.pending={'actor':{'original_action':[dict(target=1)]}}
    original_flush=OriginalRuntime.flush
    OriginalRuntime.flush=lambda self,*args:setattr(self,'pending',{})
    try:runtime.flush(3.,{})
    finally:OriginalRuntime.flush=original_flush
    assert len(recorded)==1 and recorded[0]['time']==3. and list(runtime.channel_pending)==[(4.,'actor')]
    assert runtime.channel_changes==1 and runtime.channel_first_change==3.
    sys.modules.pop('numpy')
    from controller import ready_jobs
    assert [j['job'] for j in ready_jobs(p,set(),[],set(),False)]==[1]
    assert [j['job'] for j in ready_jobs(p,{1},[],{1},False)]==[2,3]
    assert not ready_jobs(p,{1,2},[],{1,2,3},False)
    assert [j['job'] for j in ready_jobs(p,{1,2,3},[],{1,2,3},False)]==[4,5]
    assert not ready_jobs(p,{1,2,3},[],{1,2,3},True)
    from verify_campaign import aggregate
    reports=[]
    for j in p['jobs']:
        cards=[]
        for card in j['schedule']:
            r=dict(card)
            if j['phase']==2:
                index=card['seed']-26100510
                r['score']=.4+(.05 if card['color']=='Red' else -.05)+(0.1+0.02*(index%3-1) if card['variant']=='TF2F' else 0.)
            cards.append(r)
        reports.append(dict(status='job_complete_raw_verified',job=j['job'],phase=j['phase'],campaign_id=p['campaign_id'],
                            error_matches=0,completed_matches_verified=len(cards),matches=cards))
    result=aggregate(reports,p)
    differences=[.1+.02*(i%3-1) for i in range(20)];mean=sum(differences)/20
    import math
    se=math.sqrt(sum((d-mean)**2 for d in differences)/(19*20))
    assert abs(result['statistics']['H4']['paired_difference']-mean)<1e-12
    assert abs(result['statistics']['H4']['paired_se']-se)<1e-12
    assert result['independent_confirmation_eligible'] and result['primary']=='no_candidate_selected'
    assert aggregate(reports[:-1],p)['statistics_status']=='not_evaluable'
    for report in reports:
        for r in report['matches']:
            if r['phase']==2 and r['opponent']=='BenchMark' and r['variant']=='TF2F':r['score']=.1
    assert not aggregate(reports,p)['independent_confirmation_eligible']
    assert not any(n=='torch' or n=='ray' or n=='numpy' or n.startswith('ASRCAISim1') for n in sys.modules)
    save(HERE/'verification.json',dict(status='passed',campaign_id=p['campaign_id'],groups=12,
        checks=['all23_notebook_AST_and_frozen_payload_SHA','actual_validate_AST_insertion_anchors','single_six_feature_delta','disabled_and_initial_unchanged',
                'raw_range_rejection_gate_required','invalid_length_or_actual_shot_rejection','physical_Agent_buffer_and_RNG_neutral_callback',
                'dead_parent_unchanged','next_observation_before_flush_preserved','first_pair_all12_fresh160_failure_gates',
                'seed_level_paired_SE_independent_arithmetic','incomplete_and_negative2SE_no_selection'],
        implementation_sha256={f.name:sha(f) for f in HERE.glob('*.py')},
        notebook_sha256={str(j['job']):j['notebook_sha256'] for j in p['jobs']},local_model_started=False,
        kaggle_full_model_compatibility='not_yet_verified'))
    print('軽量・スタブ12群合格。Kaggle実NN/対戦は未確認。')


if __name__=='__main__':main()
