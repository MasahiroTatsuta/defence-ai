"""Meaningful stdlib/stub provenance, mutation, capture-neutrality and gate checks."""
import ast
import copy
import math
import random
import struct
import tempfile
from types import SimpleNamespace
from campaign_common import *


def reject(function):
    try:function()
    except (AssertionError,ValueError,KeyError):return
    raise AssertionError('invalid fixture accepted')


class Array:
    def __init__(self,values,shape=(1,30)):
        self.values=list(values);self.shape=shape;self.size=len(values)
        self.dtype=SimpleNamespace(str='<f4',kind='f')
    def __getitem__(self,key):
        return self.values[key[1]] if isinstance(key,tuple) else self.values[key]
    def __setitem__(self,key,value):self.values[key[1] if isinstance(key,tuple) else key]=value
    def tobytes(self,order='C'):return struct.pack('<'+'f'*self.size,*self.values)


class Scalar:pass
class PolicyBase:pass
class Policy(PolicyBase):
    def step(self,observation,reward,done,info,name,observation_space,action_space):
        self.hidden[name]=Array([random.random()],(1,))
        return [dict(target=int(random.random()*6))]


def main():
    p=plan();sys.path.append(str(FROZEN/'helpers'))
    for f in HERE.glob('*.py'):ast.parse(f.read_text())
    for j in p['jobs']:
        cells=codes(read(ROOT/j['notebook']));assert len(cells)==4
        for c in cells:ast.parse(c)
        ns={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(cells[0]).body
            if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in
            ('COMP_SPEC','HELPER_FILES','COMP_FILES','EXTRA_FILES','EXTRA_SHA','JOB_SPEC','AMMO_EXEC')}
        assert ns['COMP_SPEC']==read(RESUME/'manifest.json')
        assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in {**ns['HELPER_FILES'],**ns['COMP_FILES']}.items()}==p['core_helper_sha256']
        assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in ns['EXTRA_FILES'].items()}==p['extra_helper_sha256']
        assert ns['AMMO_EXEC']==read(HERE/'execution.json') and ns['JOB_SPEC']['condition_indices']==j['condition_indices']
        assert cells[3]==(HERE/('run_capture.py' if j['kind']=='capture' else 'run_replay.py')).read_text()
    # Compile the actual AST-transformed simulator main, without executing it.
    wrapper=ast.parse((HERE/'ammo_validate.py').read_text())
    main_node=next(n for n in wrapper.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    insertion=next(n for n in main_node.body if isinstance(n,ast.ClassDef) and n.name=='Insert')
    counts=dict(imports=0,init=0,flush=0,close=0,install=0,metrics=0)
    ns=dict(ast=ast,counts=counts)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[insertion],type_ignores=[])),'stub_AST','exec'),ns)
    original=next(n for n in ast.parse((HERE/'shared_validate.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='main')
    transformed=ns['Insert']().visit(original)
    assert counts==dict(imports=1,init=1,flush=1,close=1,install=1,metrics=1)
    compile(ast.fix_missing_locations(ast.Module(body=[transformed],type_ignores=[])),'simulator_not_executed','exec')
    # Exercise the real input function with ndarray stubs, no local NumPy.
    sys.modules['numpy']=SimpleNamespace(ndarray=Array,generic=Scalar)
    from ammo_core import tree,tree_hash,verify_tree,intervene,verify_intervention,parent_values,field
    observation=dict(parent=Array([0.]*17+[1.]+[0.]*12),other=Array([.25,.5],(2,)),
        observation_mask=dict(enemy=Array([1,0,1,0,1],(5,))),action_mask=(dict(turn=Array([1]*11,(11,))),))
    encoded=tree(observation);before_rng=random.getstate()
    result=intervene(observation,2.)
    assert random.getstate()==before_rng and tree(observation)==encoded
    assert verify_intervention(encoded,tree(result),2.) and parent_values(tree(result))[17]==2.
    assert result is not observation and result['parent'] is not observation['parent']
    assert result['other'] is not observation['other']
    control=intervene(observation,1.)
    assert tree(control)==encoded and not verify_intervention(encoded,tree(control),1.)
    bad=tree(result);field(bad,'parent')[3]=Array([.5]+result['parent'].values[1:]).tobytes().hex()
    reject(lambda:verify_intervention(encoded,bad,2.))
    bad=tree(result);field(field(bad,'observation_mask'),'enemy')[3]=Array([1]*5,(5,)).tobytes().hex()
    reject(lambda:verify_intervention(encoded,bad,2.))
    reject(lambda:intervene(observation,math.nan));reject(lambda:intervene(observation,2.5))
    reject(lambda:verify_tree(['array','<f4',[1],struct.pack('<f',math.inf).hex()]))
    # Actual selected capture wrapper: preserve action, hidden advance and RNG.
    import capture_runtime
    sys.modules['SubmissionAgent']=SimpleNamespace(CpuPolicy=Policy)
    original_step=Policy.step
    original_rng=capture_runtime.rng_state
    capture_runtime.rng_state=lambda:dict(python=random.getstate())
    try:
        with tempfile.TemporaryDirectory() as temporary:
            runtime=SimpleNamespace(views={'actor':dict(time=300.,parent='asset')})
            case=dict(capture_time_s=300.,capture_assets=['asset'])
            capture=capture_runtime.Capture(temporary,runtime,case,True)
            calls=[]
            capture.before_infer=lambda:calls.append('before')
            capture.after_infer=lambda state:calls.append('after')
            policy=Policy();policy.model=object();policy.hidden={'actor':Array([.125],(1,))}
            policy.model_config={};policy.isDeterministic=False
            rng=random.getstate();saved_hidden=copy.deepcopy(policy.hidden)
            expected=original_step(policy,observation,0.,False,{},'actor',None,None)
            expected_hidden=tree(policy.hidden);expected_rng=random.getstate()
            random.setstate(rng);policy.hidden=copy.deepcopy(saved_hidden)
            capture.install()
            actual=policy.step(observation,0.,False,{},'actor',None,None)
            assert actual==expected and tree(policy.hidden)==expected_hidden and random.getstate()==expected_rng
            assert calls==['before','after'] and len(capture.pending)==1
            snap=capture.pending[0]
            assert tree(snap['observation'])==encoded and tree(snap['hidden'])==tree(saved_hidden['actor'])
            assert tree_hash(tree(snap['rng_before']))==snap['rng_before_sha256']
            runtime.views['actor']['time']=303.
            policy.step(observation,0.,False,{},'actor',None,None)
            assert len(capture.pending)==1 and calls==['before','after']
    finally:
        Policy.step=original_step;capture_runtime.rng_state=original_rng
        sys.modules.pop('SubmissionAgent');sys.modules.pop('numpy')
    # Frozen mask gate must accept intentional -inf and reject legal -inf/NaN/+inf.
    from logits_check import inspect
    mapping=dict(forbidden=[False,True],slots=[dict(head='target',slot=0),dict(head='target',slot=1)])
    assert inspect([0.,-math.inf],mapping,[0.])['valid']
    for logits,hidden in (([-math.inf,-math.inf],[0.]),([math.nan,-math.inf],[0.]),
                          ([math.inf,-math.inf],[0.]),([0.,-math.inf],[math.nan])):
        assert not inspect(logits,mapping,hidden)['valid']
    # Exact negative controls are mandatory independently of intervention outcome.
    from controller import ready_jobs
    assert [j['job'] for j in ready_jobs(p,set(),[],set(),False)]==[1]
    assert [j['job'] for j in ready_jobs(p,{1},[],{1},False)]==[2]
    assert [j['job'] for j in ready_jobs(p,{1,2},[],{1,2},False)]==[3,4]
    assert not ready_jobs(p,{1,2,3},[],{1,2,3,4},False)
    assert [j['job'] for j in ready_jobs(p,{1,2,3,4},[],{1,2,3,4},False)]==[5]
    assert not ready_jobs(p,{1,2},[],{1,2},True)
    from verify_campaign import aggregate
    reports=[dict(status='job_complete_raw_verified',job=j['job'],campaign_id=p['campaign_id'],error_matches=0,
        completed_matches_verified=j['planned_matches'],replay_snapshots_verified=j['planned_inferences'],
        replay_results=[dict(condition_index=i,check=dict(sampled_action_changed=False)) for i in j['condition_indices']] if j['kind']=='replay' else []) for j in p['jobs']]
    a=aggregate(reports,p)
    assert a['status']=='complete_raw_verified' and a['diagnostic_matches_verified']==6 and a['replay_snapshots_verified']==12
    assert a['primary']=='no_candidate_selected' and a['performance_samples_added']==0 and not a['selection_candidates']
    assert aggregate(reports[:-1],p)['status']=='incomplete'
    reports[-1]['error_matches']=1;reject(lambda:aggregate(reports,p))
    # Independently decode nine actual prior mask/logit/hidden exports (no pickle).
    from ammo_verify import validate_nn
    proof=read(ROOT/'experiments/2026-10-05_tf2-feedback-replay-retry/final_recovery_verification.json')
    config=read(ROOT/p['conditions'][0]['anchors']['A']['path']/'../../payload/eval/SubmissionAgent/model_config.json')
    def encoded_array(encoded):
        import base64
        return ['array',encoded['dtype'],encoded['shape'],base64.b64decode(encoded['bytes_base64']).hex()]
    def float_mask(values):return ['array','<f4',[len(values)],struct.pack('<'+'f'*len(values),*values).hex()]
    for old in proof['rows']:
        result=read(ROOT/old['source_result'])['original'];inputs=result['mask_inputs']
        masks=['list',[['dict',[[key,float_mask(values)] for key,values in sorted(parent.items())]] for parent in inputs['action_mask']]]
        observation=['dict',sorted([['parent',encoded_array(result['parent_array'])],['enemy',['array','<f4',[5,1],struct.pack('<5f',*([0.]*5)).hex()]],
            ['action_mask',masks],['observation_mask',['dict',[['enemy',float_mask(inputs['enemy_observation_mask'])]]]]])]
        logits_sha,hidden_sha,checked=validate_nn(result['policy_logits'],result['hidden_tree'],observation,config)
        assert logits_sha==result['policy_logits_sha256'] and hidden_sha==result['hidden_after_sha256']
        assert checked==result['logits_validation']
    # One actual inference per process: no warm-up step and no simulator process.
    replay=ast.parse((HERE/'replay_one.py').read_text())
    step_calls=[n for n in ast.walk(replay) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='step']
    assert len(step_calls)==1
    assert not any(n=='torch' or n=='ray' or n=='numpy' or n.startswith('ASRCAISim1') for n in sys.modules)
    save(HERE/'verification.json',dict(status='passed',campaign_id=p['campaign_id'],groups=11,
        checks=['five_notebook_AST_and_all_helper_SHA','actual_simulator_AST_insertions','one_float32_scalar_only_and_no_aliases',
            'identical_ammo_byte_control','invalid_multiple_scalar_mask_nonfinite_inputs_rejected',
            'actual_selected_capture_wrapper_action_hidden_RNG_neutral','unselected_capture_unchanged',
            'frozen_mask_inf_and_hidden_checks','staged_two_lane_failure_gate_no_selection','one_forward_no_warmup',
            'nine_actual_prior_logit_hidden_mask_exports_independently_decoded'],
        implementation_sha256={f.name:sha(f) for f in HERE.glob('*.py')},
        local_model_started=False,local_pickle_loaded=False,kaggle_full_model_compatibility='not_yet_verified'))
    print('軽量・スタブ11群成功。実NN/対戦はKaggle検証待ち。')


if __name__=='__main__':main()
