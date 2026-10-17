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

    def test_actual_first_cell_reads_all_prior_inputs_and_extracts_C0(self):
        import base64,io,zipfile,subprocess
        spec=read(HERE/'campaign.json');nb=read(ROOT/spec['notebook']);tree=ast.parse(nb['cells'][0]['source'])
        payload=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and n.targets[0].id=='ARCHIVE')
        gates=[read(ROOT/f'experiments/2026-10-17_pool-runtime-retry4/job{i:02d}/recovery_report.json') for i in (1,2)]
        prior=read(ROOT/'experiments/2026-10-17_gpu-pool-launcher-retry3/job01/recovery_report.json')
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);helpers=root/'fixture_helpers';helpers.mkdir()
            with zipfile.ZipFile(io.BytesIO(base64.b64decode(payload))) as z:
                for name in ('artifacts.py','check_output.py','pool_data.py'):(helpers/name).write_bytes(z.read('helpers/'+name))
            paths=list(sys.path);sys.path.insert(0,str(helpers))
            runtime=types.ModuleType('runtime');runtime.run=lambda *a,**k:None
            dist=types.ModuleType('distribution');dist.select_distribution=lambda *a:root/'dist'
            try:
                with patch.dict(sys.modules,runtime=runtime,distribution=dist),patch.object(subprocess,'check_output',return_value='Tesla T4, GPU-fixture\n'):
                    import artifacts
                    mapping={'smoke_verification.json':[Path(prior['run_root'])/'smoke_verification.json'],
                        'pool_receipt.json':[Path(g['run_root'])/'pool_receipt.json' for g in gates],
                        'learner50_20261014_candidate.zip':[ROOT/'submissions/learner50_20261014_candidate.zip']}
                    artifacts.find_inputs=lambda base,name:mapping[name]
                    for node in ast.walk(tree):
                        if isinstance(node,ast.Constant) and node.value=='/kaggle/working':node.value=str(root)
                    scope={};exec(compile(ast.fix_missing_locations(tree),'actual first cell','exec'),scope)
                    self.assertEqual(scope['state']['status'],'inputs_checked')
                    self.assertEqual(sha(scope['REPO']/'C0/model.pth'),read(HERE/'binding.json')['initial_weight_sha256'])
                    self.assertLessEqual(scope['DEADLINE']-scope['STARTED'],28800-2982.731-60)
                    self.assertEqual(scope['SPEC']['kernel_inputs'],['masahirotatsuta/defence-ai264','masahirotatsuta/defence-ai265','masahirotatsuta/defence-ai269'])
            finally:sys.path[:]=paths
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
            if path.name in ('selftest.json','smoke_verification.json','main_verification.json','candidate_pair.json'):return dict(status='passed')
            if path.name=='smoke_clock.json':return writes[path]
            raise AssertionError(path)
        scope=dict(state={'status':'inputs_checked'},Path=Path,os=os,time=time,OUT=out,REPO=out/'repo',HELPERS=out/'helpers',
                   GPU_UUID='GPU-fixture',DIST=out/'dist',DEADLINE=time.monotonic()+28800,STARTED=time.monotonic(),
                   SPEC=read(HERE/'campaign.json'),
                   run=lambda cmd,*a,**k:calls.append(cmd),read=read_fixture,save=lambda p,v:writes.update({p:copy.deepcopy(v)}))
        for source in (SECOND,THIRD,FOURTH):exec(compile(source,'actual GPU notebook cell','exec'),scope)
        self.assertEqual([Path(c[1]).name for c in calls],['setup_gpu.sh','environment_check.py','prepare.py','selftest_extra.py','run_pair.py','verify_training.py','run_pair.py','verify_training.py'])
        self.assertEqual(scope['state']['status'],'passed_pending_api_recovery');self.assertTrue(scope['state']['main_started'])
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

    def test_main_selected_checkpoint_minimum_and_deadline(self):
        from control_contract import select_checkpoint
        def item(n,sec=100,epoch=3,eligible=True):return dict(optimizer_updates=n,elapsed_seconds=sec,epoch=epoch,eligible=eligible)
        early=item(1000);late=item(2000,10800.001,4,False)
        self.assertIs(select_checkpoint([early,late],10800,'main'),early)
        self.assertEqual(select_checkpoint([item(1000,10800)],10800,'main')['optimizer_updates'],1000)
        for records in ([item(999)],[item(1000,epoch=2)],[late],[item(1000,-1)]):
            with self.assertRaises(ValueError):select_checkpoint(records,10800,'main')

    def test_clock_audit_rejects_late_work_gaps_and_undrained(self):
        from control_contract import verify_clock
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);clock=dict(t0=10,deadline=10810)
            def write(name,rows):(root/name).write_text(''.join(json.dumps(r)+'\n' for r in rows))
            write('optimizer_steps.jsonl',[dict(step=1,started=10,finished=11),dict(step=2,started=10809,finished=10811)])
            write('rollout_requests.jsonl',[dict(index=0,started=10)])
            report=dict(optimizer_updates=2,issued_matches=1,completed_matches=1,elapsed_seconds=10820)
            self.assertEqual(verify_clock(root,report,clock)['drain_seconds'],20)
            for field,value in [('completed_matches',0),('elapsed_seconds',11101),('optimizer_updates',3)]:
                with self.assertRaises(ValueError):verify_clock(root,dict(report,**{field:value}),clock)
            write('rollout_requests.jsonl',[dict(index=0,started=10810)])
            with self.assertRaises(ValueError):verify_clock(root,report,clock)

    def test_deadline_skips_publish_during_drain(self):
        hooks=ast.parse((HERE/'pool_hooks.py').read_text())
        allow=next(n for n in hooks.body if isinstance(n,ast.FunctionDef) and n.name=='allow_publish')
        now=[99.];scope=dict(time=types.SimpleNamespace(monotonic=lambda:now[0]))
        exec(compile(ast.Module(body=[allow],type_ignores=[]),'actual publish gate','exec'),scope)
        obj=types.SimpleNamespace(trainer=types.SimpleNamespace(pool_clock=dict(deadline=100),pool_stop=__import__('threading').Event()))
        self.assertTrue(scope['allow_publish'](obj));now[0]=100;self.assertFalse(scope['allow_publish'](obj))
        now[0]=99;obj.trainer.pool_stop.set();self.assertFalse(scope['allow_publish'](obj))
        # 実feed_episodesの末尾ifにguardが入り、同じ条件でupdate呼出しを抑止する。
        from patch_runtime import patch_sources
        original=ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample/handyrl'
        sys.path.insert(0,str(ROOT/'experiments/2026-09-29_h4-numeric-diagnostics'))
        with tempfile.TemporaryDirectory() as temp:
            sample=Path(temp);pins={}
            for name in ('train.py','worker.py','ReplayBuffer.py','envs/ASRC/ASRCAISim1.py'):
                p=sample/'handyrl'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((original/name).read_bytes());pins[name]=sha(p)
            patch_sources(sample,pins)
            tree=ast.parse((sample/'handyrl/train.py').read_text());cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Learner')
            feed=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='feed_episodes')
            branch=feed.body[-1];self.assertIsInstance(branch,ast.If)
            calls=[];obj.num_returned_episodes=4;obj.next_update_episodes=4;obj.args=dict(update_episodes=4,epochs=-1);obj.model_epoch=1;obj.update=lambda:calls.append('publish')
            scope['self']=obj
            exec(compile(ast.Module(body=[branch],type_ignores=[]),'actual final feed branch','exec'),scope);self.assertFalse(calls)
            obj.trainer.pool_stop.clear();exec(compile(ast.Module(body=[branch],type_ignores=[]),'actual final feed branch','exec'),scope);self.assertEqual(calls,['publish'])

    def test_update_start_boundary_uses_one_clock_read(self):
        tree=ast.parse((HERE/'pool_hooks.py').read_text());functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('begin_step','record_step')]
        now=[99.];rows=[];scope=dict(time=types.SimpleNamespace(monotonic=lambda:now[0]),arm_dir=lambda:Path('/unused'),append=lambda p,r:rows.append(r))
        exec(compile(ast.Module(body=functions,type_ignores=[]),'actual step gate','exec'),scope)
        obj=types.SimpleNamespace(pool_clock=dict(t0=1,deadline=100,mode='main'),pool_stop=__import__('threading').Event(),steps=1)
        started=scope['begin_step'](obj);self.assertEqual(started,99)
        now[0]=101;scope['record_step'](obj,started);self.assertEqual(rows[0]['started'],99);self.assertEqual(rows[0]['finished'],101)
        self.assertIsNone(scope['begin_step'](obj));now[0]=100;self.assertIsNone(scope['begin_step'](obj))
        now[0]=99;obj.pool_stop.set();self.assertIsNone(scope['begin_step'](obj))

    def test_waiting_snapshot_drains_if_deadline_crosses_after_request(self):
        import queue,threading
        tree=ast.parse((HERE/'pool_hooks.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='pool_update')
        stub=types.ModuleType('numeric_diagnostics');stub.checked_update=lambda t:'same-selftest';stub.raise_if_failed=lambda t:None
        scope=dict(queue=queue,time=types.SimpleNamespace(monotonic=lambda:100.))
        exec(compile(ast.Module(body=[fn],type_ignores=[]),'actual snapshot wait','exec'),scope)
        obj=types.SimpleNamespace(pool_clock=dict(deadline=100),pool_finished=threading.Event(),update_queue=queue.Queue(),update_count=0)
        with patch.dict(sys.modules,numeric_diagnostics=stub):
            obj.pool_finished.set();obj.update_queue.put(('snapshot',1234))
            self.assertEqual(scope['pool_update'](obj),('snapshot',1234));self.assertEqual(obj.update_count,1)
            self.assertIsNone(scope['pool_update'](obj));self.assertEqual(obj.update_count,1)
            obj.pool_clock=None;self.assertEqual(scope['pool_update'](obj),'same-selftest')

    def test_rollout_retention_keeps_witnesses_and_rejects_unreceipted_missing(self):
        from retention import prune_episodes,check_episode_blocks
        with tempfile.TemporaryDirectory() as temp:
            arm=Path(temp)
            for i in range(10):
                path=arm/'episodes'/f'{i:04d}';path.mkdir(parents=True);blob=path/'0000.bz2';blob.write_bytes(b'fixture')
                save(path/'episode.json',dict(blocks=[dict(file=blob.name,bytes=7,sha256=sha(blob),steps=1,audit_passed=True)],steps=1,policy_map={},adapter={}))
            prune_episodes(arm)
            for i in range(10):
                file=arm/'episodes'/f'{i:04d}'/'episode.json';ep=read(file)
                checks=check_episode_blocks(file,ep,lambda *a:None,lambda raw:[{}])
                self.assertEqual(checks['retained_blocks'],int(i in (0,1,2,3,8,9)))
            file=arm/'episodes/0000/episode.json';(file.parent/'0000.bz2').unlink()
            with self.assertRaises(ValueError):check_episode_blocks(file,read(file),lambda *a:None,lambda raw:[{}])
            bad=arm/'episodes/0004/retention.json';receipt=read(bad);receipt['episode_sha256']='wrong';save(bad,receipt)
            with self.assertRaises(ValueError):check_episode_blocks(bad.parent/'episode.json',read(bad.parent/'episode.json'),lambda *a:None,lambda raw:[{}])

    def test_checkpoint_retention_protects_last_eligible_and_failure(self):
        from retention import prune_checkpoints
        with tempfile.TemporaryDirectory() as temp:
            arm=Path(temp);folder=arm/'training/policies/checkpoints';folder.mkdir(parents=True)
            for i in range(1,8):
                p=folder/f'Learner-{i}.pth';p.write_bytes(str(i).encode());save(p.with_suffix('.json'),dict(path=str(p),epoch=i,optimizer_updates=i*400,sha256=sha(p),eligible=i<=4))
            (arm/'initial.pt').write_bytes(b'initial');prune_checkpoints(arm)
            self.assertEqual(sorted(p.stem for p in folder.glob('*.pth')),['Learner-4','Learner-5','Learner-6','Learner-7'])
            self.assertEqual(len(list(folder.glob('*.json'))),7);self.assertTrue((arm/'initial.pt').exists())
            p=folder/'Learner-1.pth';p.write_bytes(b'1');save(arm/'numeric_diagnostics/case/failure.json',{'failed':True});prune_checkpoints(arm);self.assertTrue(p.exists())

    def test_storage_cap_stops_without_deleting_evidence(self):
        from retention import check_budget,CAP,RESERVE
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);p=root/'error.log';p.write_text('keep')
            self.assertEqual(check_budget(root),4)
            with self.assertRaises(RuntimeError):check_budget(root,CAP-RESERVE)
            self.assertEqual(p.read_text(),'keep')

    def test_parent_watchdog_uses_actual_barrier_and_keeps_notebook_limit(self):
        from arm_runner import hard_limit
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'clock.json'
            self.assertEqual(hard_limit(100,11700,99999,p),220)
            save(p,dict(t0=120,deadline=10920))
            self.assertEqual(hard_limit(100,11700,99999,p),11220)
            self.assertEqual(hard_limit(100,11700,11000,p),10970)

    def test_previous_gpu_input_all_bytes_and_main_gate(self):
        from input_gate import verify_smoke_input
        gate=read(ROOT/'experiments/2026-10-17_gpu-pool-launcher-retry3/job01/recovery_report.json')
        result=verify_smoke_input(Path(gate['run_root']),gate)
        self.assertEqual(result['status'],'passed')
        for changed in (dict(gate,verified_matches=7),dict(gate,main_started=True),dict(gate,receipt_sha256='bad')):
            with self.assertRaises(ValueError):verify_smoke_input(Path(gate['run_root']),changed)

    def test_recovery_reproduces_actual_main_patch_and_rejects_tampering(self):
        import base64,io,zipfile
        from audit_output import source_audit
        from patch_runtime import patch_sources
        spec=read(HERE/'campaign.json');nb=ROOT/spec['notebook'];tree=ast.parse(read(nb)['cells'][0]['source'])
        payload=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and n.targets[0].id=='ARCHIVE')
        sys.path.insert(0,str(ROOT/'experiments/2026-09-29_h4-numeric-diagnostics'))
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            with zipfile.ZipFile(io.BytesIO(base64.b64decode(payload))) as z:z.extractall(root)
            with zipfile.ZipFile(ROOT/'submissions/learner50_20261014_candidate.zip') as z:z.extractall(root/'repo/C0')
            patch_sources(root/'repo',read(root/'binding.json')['handyrl_original_sha256'])
            source_audit(root,nb)
            path=root/'repo/handyrl/train.py';path.write_text(path.read_text()+'\n# tampered\n')
            with self.assertRaises(ValueError):source_audit(root,nb)

    def test_cumulative_gpu_and_smoke_budgets_not_reset(self):
        spec=read(HERE/'campaign.json');budget=spec['gpu_budget']
        self.assertAlmostEqual(budget['already_used_seconds'],2982.731)
        self.assertLessEqual(budget['already_used_seconds']+spec['execution_budget_seconds'],28800)
        self.assertLessEqual(budget['prior_smoke_seconds']+budget['smoke_remaining_seconds'],1800)
        self.assertGreater(budget['prior_smoke_seconds'],756)
        self.assertGreater(spec['execution_budget_seconds'],2*(120+10800+300)+1200)
        for name,pin in budget['smoke_timing_sources'].items():self.assertEqual(sha(ROOT/name),pin)

    def test_main_notebook_stops_before_training_on_failed_smoke(self):
        from build_notebooks import FOURTH
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp);calls=[]
            scope=dict(state={'status':'ready','main_started':False},OUT=out,HELPERS=out/'helpers',REPO=out/'repo',time=time,
                SPEC=read(HERE/'campaign.json'),
                DEADLINE=time.monotonic()+28800,STARTED=time.monotonic(),PY='python',env={},run=lambda c,*a,**kw:calls.append(c),
                read=lambda p:dict(t0=time.monotonic()) if p.name=='smoke_clock.json' else dict(status='failed'),save=lambda *a:None,sha=sha)
            with self.assertRaises(AssertionError):exec(compile(FOURTH,'actual last cell','exec'),scope)
            self.assertFalse(scope['state']['main_started']);self.assertEqual(len(calls),2)

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    if not result.wasSuccessful():sys.exit(1)
    if any(name.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for name in sys.modules):raise AssertionError('local test imported native/ML stack')
    save(HERE/'verification.json',dict(status='passed',stdlib_test_groups=result.testsRun,native_runs=0,model_loads=0,
        build_manifest_sha256=sha(HERE/'build_manifest.json'),method='stdlib/stubs; actual notebook/MatchMaker/HandyRL AST; no torch/NumPy/Ray/ASRC imported locally'))
