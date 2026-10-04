"""Stdlib/stub safety checks, not a local NN or simulator compatibility test."""
import ast
import copy
import importlib
import random
import sys
import tempfile
from types import SimpleNamespace
from campaign_common import *


def main():
    p = plan()
    spec = read(RESUME/'manifest.json')
    sys.path.append(str(FROZEN/'helpers'))
    for path in HERE.glob('*.py'): ast.parse(path.read_text())
    for job in p['jobs']:
        nb = read(ROOT/job['notebook'])
        cells = codes(nb)
        assert len(cells) == 4
        for code in cells: ast.parse(code)
        values = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(cells[0]).body
            if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in
            ('COMP_SPEC','HELPER_FILES','COMP_FILES','EXTRA_FILES','EXTRA_SHA','JOB_SPEC','EXEC_ID','FEEDBACK_EXEC')}
        assert values['COMP_SPEC'] == spec and values['EXTRA_SHA'] == p['extra_helper_sha256']
        assert values['EXEC_ID'] == p['execution_id'] and values['FEEDBACK_EXEC'] == read(HERE/'execution.json')
        assert values['JOB_SPEC']['schedule'] == job['schedule']
        helpers = {**values['HELPER_FILES'],**values['COMP_FILES']}
        assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in helpers.items()} == p['core_helper_sha256']
        assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in values['EXTRA_FILES'].items()} == p['extra_helper_sha256']
        assert cells[-1] == (HERE/('run_batch.py' if job['phase']==1 else 'run_replay.py')).read_text()
        assert 'planned_matches='+str(job['planned_matches']) in cells[0]
        assert job['kernel_inputs'][:2] == ['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11']
    import capture_runtime as runtime
    from snapshot_core import pack, unpack_checked, sha_bytes, fingerprint
    # No installed NumPy/torch is imported in these fixtures.
    class ArrayStub: pass
    class ScalarStub: pass
    sys.modules['numpy'] = SimpleNamespace(ndarray=ArrayStub, generic=ScalarStub)
    runtime.rng_state = lambda: {'python':random.getstate()}
    class Base: pass
    class Policy(Base):
        def __init__(self):
            self.model = object();self.hidden = {'own':{'h':[0.0]}}
            self.model_config = {'use_lstm':True};self.isDeterministic = False
        def step(self, observation,reward,done,info,name,observation_space,action_space):
            value = random.random()
            self.hidden[name] = {'h':[value]}
            return [{'turn':int(value*10),'target':0}]
    module = SimpleNamespace(CpuPolicy=Policy)
    sys.modules['SubmissionAgent'] = module
    case = dict(capture_time_s=174.,capture_assets=['Blue/BlueF1'])
    dummy = SimpleNamespace(views={'own':dict(time=174.,parent='Blue/BlueF1')})
    original_step = Policy.step
    with tempfile.TemporaryDirectory() as temporary:
        dest = Path(temporary)
        recorder = runtime.Capture(dest,dummy,case,True)
        recorder.install()
        observation = {'parent':[[0.,0.,0.,1.,0.,0.,0.,0.,0.]]}
        random.seed(42);base = Policy()
        expected_action = original_step(base,copy.deepcopy(observation),0.,False,None,'own',None,None)
        expected_rng = random.getstate()
        random.seed(42);instrumented = Policy()
        before_obs = fingerprint(observation)
        action = instrumented.step(observation,0.,False,None,'own',None,None)
        assert action == expected_action and random.getstate() == expected_rng and instrumented.hidden == base.hidden
        assert fingerprint(observation) == before_obs
        recorder.flush(174.);recorder.close(True)
        assert len(recorder.entries) == 1
        entry = recorder.entries[0]
        snapshot = unpack_checked((dest/entry['file']).read_bytes(),entry['sha256'])
        assert snapshot['action'] == expected_action and snapshot['rng_after']['python'] == expected_rng
        assert snapshot['hidden'] == {'h':[0.0]} and snapshot['hidden_after'] == base.hidden['own']
        assert random.getstate() == expected_rng
        try: unpack_checked(pack({'tampered':True}),entry['sha256'])
        except AssertionError: pass
        else: raise AssertionError('modified snapshot was accepted')
        Policy.step = original_step
        disabled = runtime.Capture(dest,dummy,case,False)
        disabled.install()
        random.seed(42)
        assert Policy().step(observation,0.,False,None,'own',None,None) == expected_action
        assert not disabled.pending and random.getstate() == expected_rng
        Policy.step = original_step
        outside = runtime.Capture(dest,dummy,dict(case,capture_time_s=177.),True)
        outside.install()
        random.seed(42)
        Policy().step(observation,0.,False,None,'own',None,None)
        assert not outside.pending and random.getstate() == expected_rng
        Policy.step = original_step
        # Mutating deepcopy is rejected before inference, rather than silently kept.
        recorder = runtime.Capture(dest,dummy,case,True);recorder.install()
        deepcopy = runtime.copy.deepcopy
        def bad_copy(value):
            answer = deepcopy(value)
            if isinstance(answer,dict) and 'rng_before' in answer: random.random()
            return answer
        runtime.copy.deepcopy = bad_copy
        try: Policy().step(observation,0.,False,None,'own',None,None)
        except AssertionError as exc: assert 'RNG' in str(exc)
        else: raise AssertionError('RNG-mutating capture was accepted')
        runtime.copy.deepcopy = deepcopy;Policy.step = original_step
    sys.modules.pop('numpy');sys.modules.pop('SubmissionAgent')
    # Exercise actual scheduling, including failure and full12 prerequisite.
    from controller import ready_jobs
    assert [j['job'] for j in ready_jobs(p,set(),[],set(),False)] == [1]
    assert [j['job'] for j in ready_jobs(p,{1},[],{1},False)] == [2,3]
    assert not ready_jobs(p,{1,2},[],{1,2,3},False)
    assert [j['job'] for j in ready_jobs(p,{1,2,3},[],{1,2,3},False)] == [4]
    assert not ready_jobs(p,{1},[],{1},True)
    # AST insertion anchors checked without executing shared_validate.main.
    source = (HERE/'shared_validate.py').read_text()
    assert source.count('runtime.flush(action_time, saved_actions)') == source.count('runtime.close(completed)') == 1
    assert source.count("save(dest/'instrumentation.json'") == 1
    assert not any(n == 'torch' or n == 'ray' or n.startswith('ASRCAISim1') for n in sys.modules)
    implementation = {f.name:sha(f) for f in HERE.glob('*.py')}
    checked = dict(status='passed',campaign_id=p['campaign_id'],groups=9,
        checks=['all4_notebook_AST_and_frozen_payload_SHA','source_and_design_pins','capture_action_hidden_observation_RNG_neutral',
            'snapshot_roundtrip','tamper_rejection','disabled_and_other_time_no_capture','RNG_mutation_rejection',
            'first_pair_remaining10_all12_replay_failure_gates','insertion_anchors'],
        implementation_sha256=implementation,notebook_sha256={str(j['job']):j['notebook_sha256'] for j in p['jobs']},
        local_ray_torch_simulator_started=False,kaggle_full_model_compatibility='not_yet_verified')
    save(HERE/'verification.json',checked)
    print('軽量・スタブ9群合格。Kaggle実環境の確認は未実行。')


if __name__ == '__main__': main()
