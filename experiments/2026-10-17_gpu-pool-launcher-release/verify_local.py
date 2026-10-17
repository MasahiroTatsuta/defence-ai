"""stdlib/stubのみ。実cell/MatchMaker/patch/期限契約を実行しnativeは起動しない。"""
import ast
import copy
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch
from io_utils import read,save,sha
from configure import make_config,normalized

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PLAN=ROOT/'experiments/2026-10-16_pool-and-training-plan'

class Tests(unittest.TestCase):
    def test_payload_archive_and_pins(self):
        import base64,io,hashlib,zipfile
        spec=read(HERE/'campaign.json');nb=read(ROOT/spec['notebook']);self.assertEqual(nb['metadata']['kernelspec']['name'],'python3')
        tree=ast.parse(nb['cells'][0]['source']);archive=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and n.targets[0].id=='ARCHIVE'))
        raw=base64.b64decode(archive);self.assertEqual(hashlib.sha256(raw).hexdigest(),spec['archive_sha256'])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            binding=json.loads(z.read('binding.json'))
            for name,pin in binding['payload_sha256'].items():self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(),pin,name)
            self.assertEqual(z.read('helpers/training_adapter.py'),(ROOT/'experiments/2026-10-17_pool-runtime-retry4/training_adapter.py').read_bytes())
        for cell in nb['cells']:ast.parse(cell['source'])
    def test_configuration_only_opponent_mode_diff(self):
        spec=read(PLAN/'training_spec.json')
        # YAMLをローカルimportせず、構成に必要な既存キーだけをfixtureで与える。
        base=dict(env_args=dict(env_config=dict(config=[])),policy_config=dict(Learner={},Initial={}),match_maker_args=dict(match_config={}))
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);save(root/'H4/config.json',{'fixture':True})
            for mode in ('smoke','main'):
                a=make_config(base,spec,root/'A',mode,'A',root/'C0');b=make_config(base,spec,root/'B',mode,'B',root/'C0')
                self.assertEqual(normalized(a),normalized(b));self.assertEqual(a['train_args']['Learner'],spec['train_args'])
                self.assertEqual(a['pool']['max_issued'],4 if mode=='smoke' else 2048)
    def test_actual_notebook_setup_and_prepare_cells(self):
        from build_notebooks import SECOND,THIRD,FOURTH
        calls=[];writes={};out=Path('/tmp/fixture_gpu_output')
        def read_fixture(path):
            if path.name=='selftest.json' or path.name=='smoke_verification.json':return dict(status='passed')
            if path.name=='smoke_clock.json':return writes[path]
            raise AssertionError(path)
        scope=dict(state={'status':'inputs_checked'},Path=Path,os=os,time=time,OUT=out,REPO=out/'repo',HELPERS=out/'helpers',
                   GPU_UUID='GPU-fixture',DIST=out/'dist',DEADLINE=time.monotonic()+7200,STARTED=time.monotonic(),
                   run=lambda cmd,*a,**k:calls.append(cmd),read=read_fixture,save=lambda p,v:writes.update({p:copy.deepcopy(v)}))
        for source in (SECOND,THIRD,FOURTH):exec(compile(source,'actual GPU notebook cell','exec'),scope)
        self.assertEqual([Path(c[1]).name for c in calls],['setup_gpu.sh','environment_check.py','prepare.py','selftest_extra.py','run_pair.py','verify_training.py'])
        self.assertEqual(scope['state']['status'],'passed_pending_api_recovery');self.assertFalse(scope['state']['main_started'])
        self.assertEqual(scope['env']['CUDA_VISIBLE_DEVICES'],'GPU-fixture')
    def test_matchmaker_forced_cases_and_base_call(self):
        tree=ast.parse((HERE/'pool_models.py').read_text());cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='PoolMatchMaker')
        method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='setAgent')
        cls.body=[method]
        class Base:
            def setAgent(self,ret,*args):
                self.called+=1
                return dict(Blue=dict(Policy='Learner',Weight=-1,Suffix='',MultiPort=False),Red=dict(Policy='Initial',Weight=-1,Suffix='',MultiPort=False))
        scope=dict(R8ContestTwoTeamCombatMatchMaker=Base,copy=copy)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[])),'actual setAgent','exec'),scope)
        for arm,expected in [('A',['Initial','Initial','Learner','Learner']),('B',['H4','H4','FrozenL50','FrozenL50'])]:
            obj=scope['PoolMatchMaker']();obj.config=dict(pool=dict(mode='smoke',arm=arm));obj.teams=['Blue','Red'];obj.called=0
            for i,opponent in enumerate(expected):
                obj.pool_index=i;result=obj.setAgent({},None,None);own='Blue' if i%2==0 else 'Red'
                self.assertEqual(result[own]['Policy'],'Learner');self.assertEqual(result[own]['Weight'],-1)
                enemy='Red' if own=='Blue' else 'Blue';self.assertEqual(result[enemy]['Policy'],opponent)
                if opponent=='Learner':self.assertEqual(result[enemy]['Suffix'],'_Past_'+enemy)
            self.assertEqual(obj.called,4)
    def test_patch_real_handyrl_and_guard_sites(self):
        from patch_runtime import patch_sources
        old=ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample/handyrl'
        spec=importlib.util.spec_from_file_location('patch_training',ROOT/'experiments/2026-09-29_h4-numeric-diagnostics/patch_training.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as temp,patch.dict(sys.modules,patch_training=mod):
            root=Path(temp)/'sample';(root/'handyrl').mkdir(parents=True);expected={}
            for name in ('train.py','worker.py','ReplayBuffer.py','envs/ASRC/ASRCAISim1.py'):
                (root/'handyrl'/name).parent.mkdir(parents=True,exist_ok=True)
                (root/'handyrl'/name).write_bytes((old/name).read_bytes());expected[name]=sha(old/name)
            result=patch_sources(root,expected);self.assertEqual(set(result),set(expected))
            t=(root/'handyrl/train.py').read_text();self.assertIn('if not can_step(self):',t);self.assertIn('return trainer_loop(self)',t)
            self.assertIn('record_weight(self, policyName, weight_id, model)',(root/'handyrl/worker.py').read_text())
            self.assertNotIn('ray.actor.exit_actor()', (root/'handyrl/worker.py').read_text())
            self.assertEqual((root/'handyrl/ReplayBuffer.py').read_text().count('replay_note(self, ep)'),2)
            with self.assertRaises(ValueError):patch_sources(root,expected)
    def test_step_gate_and_smoke_rollout_independent_of_update_cap(self):
        tree=ast.parse((HERE/'pool_hooks.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='can_step')
        namespace=dict(time=types.SimpleNamespace(monotonic=lambda:100.))
        exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'actual gate','exec'),namespace)
        t=types.SimpleNamespace(pool_clock=dict(t0=1,deadline=200,mode='smoke'),pool_stop=types.SimpleNamespace(is_set=lambda:False),steps=31)
        self.assertTrue(namespace['can_step'](t));t.steps=32;self.assertFalse(namespace['can_step'](t))
        t.pool_clock['mode']='main';self.assertTrue(namespace['can_step'](t));t.pool_clock['deadline']=99;self.assertFalse(namespace['can_step'](t))
        runtime=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='runtime_classes')
        learner=next(n for n in runtime.body if isinstance(n,ast.ClassDef))
        make=next(n for n in learner.body if isinstance(n,ast.FunctionDef) and n.name=='make_match')
        self.assertNotIn('can_step',ast.unparse(make))
    def test_model_numeric_mask_contract_and_no_training_hooks(self):
        class Flag:
            def __init__(self,value):self.value=value
            def item(self):return self.value
        class Vector:
            def __init__(self,values):self.values=list(values);self.shape=(len(self.values),)
            def __getitem__(self,key):
                if isinstance(key,tuple):key=key[-1]
                if isinstance(key,Vector):return Vector([x for x,ok in zip(self.values,key.values) if ok])
                return Vector(self.values[key])
            def __eq__(self,value):return Vector([v==value for v in self.values])
            def reshape(self,shape):
                assert shape==self.shape
                return self
            def sum(self,**kwargs):return Vector([sum(self.values)])
            def all(self):return Flag(all(self.values))
            def any(self):return Flag(any(self.values))
        torch=types.SimpleNamespace(Tensor=Vector,bool=bool,
            isfinite=lambda v:Vector([math.isfinite(x) for x in v.values]),
            isnan=lambda v:Vector([math.isnan(x) for x in v.values]),
            isposinf=lambda v:Vector([x==math.inf for x in v.values]),
            cat=lambda vectors,**kw:Vector([x for v in vectors for x in v.values]),
            ones_like=lambda v,**kw:Vector([1]*len(v.values)),
            where=lambda cond,a,b:a if cond.values[0] else b)
        tree=ast.parse((HERE/'pool_models.py').read_text());functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('finite','checked_outputs')]
        scope={'torch':torch};exec(compile(ast.Module(body=functions,type_ignores=[]),'actual output guards','exec'),scope)
        model=types.SimpleNamespace(action_space=types.SimpleNamespace(spaces=[types.SimpleNamespace(spaces={'turn':types.SimpleNamespace(n=2),'target':types.SimpleNamespace(n=2)})]))
        obs={'action_mask':[{'turn':Vector([1,0])}],'observation_mask':{'enemy':Vector([0])}}
        scope['checked_outputs'](model,obs,dict(policy=Vector([1,-math.inf,1,-math.inf]),hidden=Vector([0])))
        for bad in (math.nan,math.inf,-math.inf):
            with self.assertRaises(ValueError):scope['checked_outputs'](model,obs,dict(policy=Vector([bad,-math.inf,1,-math.inf])))
        with self.assertRaises(ValueError):scope['checked_outputs'](model,obs,dict(policy=Vector([1,-math.inf,1,-math.inf]),hidden=Vector([math.nan])))
        zero=copy.deepcopy(obs);zero['action_mask'][0]['turn']=Vector([0,0])
        with self.assertRaises(ValueError):scope['checked_outputs'](model,zero,dict(policy=Vector([1,-math.inf,1,-math.inf])))
        for name in ('pool_models.py','pool_hooks.py','launch_arm.py'):
            tree=ast.parse((HERE/name).read_text())
            for node in ast.walk(tree):
                if isinstance(node,ast.ImportFrom):self.assertNotIn(node.module,('native_hooks','shadow','candidate_agent'))
    def test_each_actor_initializes_before_native_environment(self):
        import tempfile,shutil
        with tempfile.TemporaryDirectory() as temp:
            sample=Path(temp)/'sample';(sample/'handyrl').mkdir(parents=True)
            original=ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample'
            expected={}
            for name in ('train.py','worker.py','ReplayBuffer.py','envs/ASRC/ASRCAISim1.py'):
                (sample/'handyrl'/name).parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(original/'handyrl'/name,sample/'handyrl'/name);expected[name]=sha(sample/'handyrl'/name)
            sys.path.insert(0,str(ROOT/'experiments/2026-09-29_h4-numeric-diagnostics'))
            from patch_runtime import patch_sources
            patch_sources(sample,expected)
            envtree=ast.parse((sample/'handyrl/envs/ASRC/ASRCAISim1.py').read_text())
            envcls=next(n for n in envtree.body if isinstance(n,ast.ClassDef) and n.name=='Environment')
            envinit=next(n for n in envcls.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
            override=next(n for n in envinit.body if isinstance(n,ast.FunctionDef) and n.name=='overrider')
            class FakeNljson:
                def __init__(self,value):self.value=value
                def __call__(self):return copy.deepcopy(self.value)
                def __contains__(self,key):return key in self.value
                def __getitem__(self,key):return FakeNljson(self.value[key])
            overrides={'nljson':FakeNljson,'original_overrider':lambda c,w,v:c}
            exec(compile(ast.fix_missing_locations(ast.Module(body=[override],type_ignores=[])),'actual native overrider','exec'),overrides)
            hooks=ast.parse((HERE/'pool_hooks.py').read_text())
            binding=(ROOT/'simulator/src/SimulationManager.cpp').read_text()
            for prop in ('worker_index','vector_index'):
                self.assertIn('.def_property_readonly("'+prop+'"',binding)
                self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr==prop for n in ast.walk(hooks)))
            outer=next(n for n in hooks.body if isinstance(n,ast.FunctionDef) and n.name=='install_environment_and_generation')
            setter=next(n for n in outer.body if isinstance(n,ast.FunctionDef) and n.name=='set_match')
            module=types.ModuleType('ASRCAISim1.plugins.MatchMaker.TwoTeamCombatMatchMaker')
            module.managerConfigReplacer=lambda config,info:copy.deepcopy(config)
            module.factoryConfigReplacer=lambda config,info:copy.deepcopy(config)
            scope={'original_set':lambda obj,info:None}
            with patch.dict(sys.modules,{'ASRCAISim1.plugins.MatchMaker.TwoTeamCombatMatchMaker':module}):
                exec(compile(ast.fix_missing_locations(ast.Module(body=[setter],type_ignores=[])),'actual match seed setter','exec'),scope)
                for wid,vector in [(2,0),(3,0),(0,-2),(-1,-1)]:
                    captured=[]
                    manager=types.SimpleNamespace(getManagerConfig=lambda:lambda:{'seed':7},getFactoryModelConfig=lambda *a:lambda:{})
                    target=26101900
                    obj=types.SimpleNamespace(env=types.SimpleNamespace(manager=manager,worker_index=wid,vector_index=vector,
                        requestReconfigure=lambda cfg,fac:captured.append((cfg,fac))))
                    scope['set_match'](obj,{'pool':{'seed':target}})
                    cfg=FakeNljson(dict(Manager=captured[0][0],Factory=captured[0][1]))
                    for native_worker in (wid,-1,99):
                        self.assertEqual(overrides['overrider'](cfg,native_worker,vector)['Manager']['seed'],target)
            tree=ast.parse((sample/'handyrl/worker.py').read_text())
            worker=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Worker')
            init=next(n for n in worker.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
            # コンストラクタを実行し、native環境の構築時にFactory登録が済んでいることを要求。
            env_index=next(i for i,n in enumerate(init.body) if isinstance(n,ast.Assign) and ast.unparse(n).startswith('self.env = make_env('))
            init.body=init.body[:env_index+1]
            events=[]
            def register(classes):events.append('registered')
            def make_env(args):
                if events!=['registered']:raise AssertionError('Factory registration missing before native environment')
                events.append('environment');return object()
            scope=dict(initialize=register,make_env=make_env,ray=types.SimpleNamespace(get_actor=lambda *a:None))
            exec(compile(ast.fix_missing_locations(ast.Module(body=[init],type_ignores=[])),'actual Worker constructor','exec'),scope)
            obj=types.SimpleNamespace();scope['__init__'](obj,dict(custom_classes={},learner_name='Learner',env={}),1)
            self.assertEqual(events,['registered','environment'])
        tree=ast.parse((HERE/'pool_hooks.py').read_text())
        runtime=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='runtime_classes')
        cls=next(n for n in runtime.body if isinstance(n,ast.ClassDef))
        init=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
        events=[]
        class Parent:
            def __init__(self,args,**kwargs):
                if events!=['registered']:raise AssertionError('Learner native construction preceded registration')
                events.append('environment')
        child=ast.ClassDef(name='Child',bases=[ast.Name(id='Parent',ctx=ast.Load())],keywords=[],body=[init],decorator_list=[])
        scope=dict(Parent=Parent,initialize=lambda args:events.append('registered'),threading=__import__('threading'))
        exec(compile(ast.fix_missing_locations(ast.Module(body=[child],type_ignores=[])),'actual Learner constructor','exec'),scope)
        scope['Child'](dict(pool={},custom_classes={}))
        self.assertEqual(events,['registered','environment'])

    def test_real_worker_weight_cache_variants(self):
        import hashlib
        tree=ast.parse((HERE/'pool_hooks.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='record_weight')
        # 実Worker.load_weightはid=0へtuple、正IDへModelWrapperを保持する。
        worker_tree=ast.parse((ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample/handyrl/worker.py').read_text())
        source=ast.unparse(worker_tree)
        self.assertIn('self.model_pool[policyName][0] = (count, model)',source)
        self.assertIn('self.model_pool[policyName][weight_id] = model',source)
        model=types.SimpleNamespace(model=types.SimpleNamespace(state_dict=lambda:{}))
        events=[];scope=dict(hashlib=hashlib,arm_dir=lambda:Path('/tmp/pool_test'),os=types.SimpleNamespace(getpid=lambda:17),append=lambda p,item:events.append(item))
        exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'actual weight audit','exec'),scope)
        worker=types.SimpleNamespace(worker_id=1,model_epoch=0,model_pool={'Learner':{0:(9,model),3:model}})
        for weight_id,expected in [(-1,9),(0,9),(3,3)]:
            self.assertIs(scope['record_weight'](worker,'Learner',weight_id,model),model)
            self.assertEqual(events[-1]['copied_version'],expected)
            self.assertFalse(events[-1]['outer_optimizer'])

    def test_smoke_completion_waits_for_real_update_threshold(self):
        tree=ast.parse((HERE/'pool_hooks.py').read_text())
        factory=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='runtime_classes')
        cls=next(n for n in factory.body if isinstance(n,ast.ClassDef))
        method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='feed_episodes')
        class Parent:
            def feed_episodes(self,episodes):self.num_returned_episodes=4
        child=ast.ClassDef(name='Child',bases=[ast.Name(id='Parent',ctx=ast.Load())],keywords=[],body=[method],decorator_list=[])
        slept=[];now=[10.]
        def sleep(seconds):slept.append(seconds);obj.trainer.steps=32
        scope=dict(Parent=Parent,raise_if_failed=lambda *a:None,time=types.SimpleNamespace(monotonic=lambda:now[0],sleep=sleep))
        exec(compile(ast.fix_missing_locations(ast.Module(body=[child],type_ignores=[])),'actual completion handler','exec'),scope)
        obj=scope['Child']();obj.pool_mutex=__import__('threading').RLock();obj.pool={'mode':'smoke'};updates=[]
        obj.trainer=types.SimpleNamespace(steps=31,pool_clock={'deadline':100},pool_stop=__import__('threading').Event(),pool_consumed=__import__('threading').Event())
        obj.update=lambda:updates.append(obj.trainer.steps)
        obj.feed_episodes([])
        self.assertEqual(updates,[32]);self.assertEqual(len(slept),1);self.assertTrue(obj.shutdown_flag)
        obj.trainer.steps=31;obj.trainer.pool_clock['deadline']=9;updates.clear()
        with self.assertRaises(TimeoutError):obj.feed_episodes([])
        self.assertFalse(updates)
        obj.pool['mode']='main';obj.feed_episodes([]);self.assertFalse(updates)

    def test_shell_syntax_and_no_cpu_torch(self):
        import subprocess
        subprocess.run(['bash','-n',str(HERE/'setup_gpu.sh')],check=True)
        text=(HERE/'setup_gpu.sh').read_text();self.assertIn('torch==2.7.0',text);self.assertNotIn('/whl/cpu',text)

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    if not result.wasSuccessful():sys.exit(1)
    save(HERE/'verification.json',dict(status='passed',stdlib_test_groups=result.testsRun,native_runs=0,model_loads=0,
        build_manifest_sha256=sha(HERE/'build_manifest.json'),method='stdlib/stubs; actual notebook/MatchMaker/HandyRL AST; no torch/NumPy/Ray/ASRC imported locally'))
