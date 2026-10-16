"""stdlib/stubのみ。実Generator/ReplayBufferのAST、同CPU/原票/API契約を検査。"""
import ast
import bz2
import collections
import copy
import gzip
import hashlib
import json
from pathlib import Path
import random
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT/'experiments/2026-10-16_nr1-behavior')]
from pool_data import read,save,sha,blocks,jobs,materialize,certificate
from frozen_policy import FrozenL50Policy
import training_adapter as adapter
from build_notebooks import inherited_helpers

helpers=inherited_helpers()
check_result_module=types.ModuleType('check_result')
exec(compile(helpers['check_result.py'],'#pinned-check-result','exec'),check_result_module.__dict__)
sys.modules['check_result']=check_result_module
from check_block import verify_block
from check_output import complete as complete_output
from recover import verify_api


class Policy:
    def __init__(self): self.hidden={};self.model=None;self.count=0;self.reset_count=0
    def reset(self): self.hidden={};self.reset_count+=1
    def step(self,o,r,d,i,n,obs_space,act_space):
        if d: return None
        self.model='loaded';self.count+=1;self.hidden[n]=self.hidden.get(n,0)+1
        random.random()
        return [dict(target=0,turn=self.hidden[n])]


class AdapterTests(unittest.TestCase):
    def test_generator_install_idempotent_only_for_identical_binding(self):
        path=ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample/handyrl/generation.py'
        mod=types.ModuleType('fixture_generator_module');mod.__file__=str(path)
        cls=type('Generator',(),{'__module__':mod.__name__})
        with patch.dict(sys.modules,{mod.__name__:mod}):
            self.assertTrue(adapter.install_generator(cls,dict(package='fixed',members={'x':'a'}),sha(path)))
            self.assertFalse(adapter.install_generator(cls,dict(package='fixed',members={'x':'a'}),sha(path)))
            with self.assertRaises(RuntimeError):adapter.install_generator(cls,dict(package='fixed',members={'x':'b'}),sha(path))
            with self.assertRaises(ValueError):adapter.install_generator(cls,{},'0'*64)
    def test_session_one_policy_four_hidden_reset_and_done(self):
        created=[]
        def factory(args): created.append(Policy());return created[-1]
        p=FrozenL50Policy(factory,allowed_names={'Red1','Red2','Red3','Red4'})
        with self.assertRaises(RuntimeError): p.step({},0,False,None,'Red1',None,None)
        p.reset()
        for _ in range(2):
            for n in sorted(p.allowed_names): p.step({},0,False,None,n,None,None)
        self.assertEqual(len(created),1);self.assertEqual(created[0].count,8)
        self.assertEqual(created[0].hidden,dict.fromkeys(sorted(p.allowed_names),2))
        with self.assertRaises(ValueError): p.step({},0,False,None,'Blue1',None,None)
        state=random.getstate();self.assertIsNone(p.step({},0,True,None,'Red1',None,None));self.assertEqual(state,random.getstate())
        p.reset();self.assertEqual(p.policy.hidden,{});self.assertEqual(p.policy.reset_count,2)

    def test_actual_generator_bypass_and_actual_replay_exclusion(self):
        source=(ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample/handyrl/generation.py').read_text()
        storage={}
        def dumps(value):
            key=str(len(storage)).encode();storage[key]=copy.deepcopy(value);return key
        fake_pickle=types.SimpleNamespace(dumps=dumps,loads=lambda b:copy.deepcopy(storage[b]))
        fake_ray=types.SimpleNamespace(put=lambda x:x,get=lambda x:x)
        torch_stub=types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda:False),get_num_threads=lambda:1)
        class Env:
            def __init__(self):
                self.policy_map=['Learner']*4+['FrozenL50']*4
                self.teams=['Blue']*4+['Red']*4
                self.player_list=[(f'{t}{i%4+1}:Model:Policy',0) for i,t in enumerate(self.teams)]
                self.rewards=dict.fromkeys(range(8),0.);self.dones=dict.fromkeys(range(8),False);self.tick=0
            def players(self): return list(range(8))
            def setMatch(self,m): pass
            def reset(self): return None
            def terminal(self): return self.tick==2
            def turns(self): return self.players()
            def observers(self): return []
            def observation(self,p): return dict(tick=self.tick,player=p)
            def observation_space(self,p): return 'obs'
            def action_space(self,p): return 'act'
            def legal_actions(self,p): return None
            def step(self,actions): self.tick+=1;return None
            def getImitationInfo(self): return {}
            def getAuxiliaryTaskTruth(self): return {}
            def reward(self): return self.rewards
            def outcome(self): return dict.fromkeys(range(8),0)
            def score(self): return dict.fromkeys(range(8),.5)
        counts=collections.Counter()
        class Learner:
            def init_hidden(self): counts['learner_init']+=1;return 0
            def inference(self,obs,hidden): counts['learner_forward']+=1;return dict(policy=0,hidden=hidden+1,value=0)
            def get_action_dist(self,*a):
                class Dist:
                    def sample(self,*a): counts['learner_sample']+=1;random.random();return [dict(target=0)]
                    def log_prob(self,a): return 0
                return Dist()
        class Trap:
            def __getattr__(self,name): raise AssertionError('outer frozen path called '+name)
        made=[]
        def frozen(*a,**kw):
            p=FrozenL50Policy(lambda args:Policy(),allowed_names=kw['allowed_names']);made.append(p);return p
        args=dict(policy_to_train='Learner',observation=False,gamma=.997,compress_steps=16,
            replay_buffer_config=dict(discard_untrainable_players=True,independent_replay_for_each_player=True))
        ns=dict(random=random,bz2=bz2,cloudpickle=fake_pickle,ray=fake_ray,collections=collections,
                np=types.SimpleNamespace(sum=sum),_pool_factory=lambda e,a,t,m:adapter.FrozenEpisode(e,a,t,m,dict(package='dummy',members={'x':'x'})))
        exec(compile(adapter.patched_tree(source),'#actual-generator','exec'),ns)
        gen=types.SimpleNamespace(env=Env(),args=args,match_monitor=types.SimpleNamespace(onEpisodeBegin=lambda:None,onEpisodeEnd=lambda x:{}))
        config=dict(match_info={},match_type='g',exploration={'Learner':None,'FrozenL50':None},deterministics={'Learner':False,'FrozenL50':False})
        random.seed(42)
        with patch.object(adapter,'make_frozen',frozen),patch.dict(sys.modules,torch=torch_stub):
            episode=ns['generate'](gen,{'Learner':Learner(),'FrozenL50':Trap()},config)
        end=random.getstate();random.seed(42)
        for _ in range(16):random.random()
        self.assertEqual(end,random.getstate());self.assertEqual(counts,dict(learner_init=4,learner_forward=8,learner_sample=8))
        self.assertEqual(len(made),1);self.assertEqual(made[0].calls,8);self.assertEqual(made[0].resets,1)
        moments=fake_pickle.loads(bz2.decompress(episode['moment'][0]))
        self.assertEqual(adapter.audit_moments(episode,moments)['replay_player_ids'],[0,1,2,3])
        replay_source=(ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample/handyrl/ReplayBuffer.py').read_text()
        cls=next(n for n in ast.parse(replay_source).body if isinstance(n,ast.ClassDef) and n.name=='ReplayBuffer')
        fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='add_episodes')
        ns2=dict(ray=fake_ray,bz2=bz2,cloudpickle=fake_pickle)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'#actual-replay','exec'),ns2)
        inserted=[]
        def add(ep,prio):adapter.guard_replay_episode(ep);inserted.append(ep)
        replay=types.SimpleNamespace(args=dict(args,replay_buffer_config=dict(args['replay_buffer_config'],ignore_noaction_timesteps=True)),calcPriority=lambda ep:None,add_episodes_sub=add)
        ns2['add_episodes'](replay,[episode])
        self.assertEqual(len(inserted),4)
        self.assertTrue(all(e['policy_map'].count('Learner')==1 and 'FrozenL50' not in e['policy_map'] for e in inserted))
        bad=copy.deepcopy(moments);bad[0]['observation'][4]={}
        with self.assertRaises(ValueError): adapter.audit_moments(episode,bad)
        with self.assertRaises(ValueError): adapter.guard_replay_episode(dict(policy_map=['Learner','FrozenL50']))

    def test_source_contract_and_wrong_team(self):
        source=(ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample/handyrl/generation.py').read_text()
        with self.assertRaises(ValueError): adapter.patched_tree(source.replace('obs = self.env.observation(player)','obs = None'))
        env=types.SimpleNamespace(players=lambda:list(range(8)),policy_map=['Learner']*4+['FrozenL50']*4,teams=['Blue']*8)
        args=dict(policy_to_train='Learner',observation=False,replay_buffer_config=dict(discard_untrainable_players=True,independent_replay_for_each_player=True))
        with self.assertRaises(ValueError): adapter.check_trainable(env,args)


def write_stream(path,lines):
    raw=b''.join(json.dumps(r,sort_keys=True,separators=(',',':')).encode()+b'\n' for r in lines)
    with gzip.open(path,'wb') as f:f.write(raw)
    return dict(file=path.name,rows=len(lines),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def fixture_match(dest,card,wall=1.):
    dest.mkdir(parents=True,exist_ok=True);save(dest/'card.json',card)
    policies=[dict(kind='policy',policy_kind='L50',agent=c+'1:Agent:Policy',time=0.,done=False,
        action_is_none=False,cold_model=True,action_sha256='a',forward=dict(valid=True,hidden_elements=512,counts=dict(valid=37))) for c in ('Red','Blue')]
    streams=[write_stream(dest/'common.jsonl.gz',[dict(kind='reset_rng',rng='r')]+policies),write_stream(dest/'decisions.jsonl.gz',[])]
    trace=write_stream(dest/'trace.jsonl.gz',[dict(kind='reset',state=dict(time=0.)),dict(kind='step',state=dict(time=3.))])
    save(dest/'trace_manifest.json',dict(completed=True,frames=2,steps=1,uncompressed_bytes=trace['bytes'],trace_sha256=trace['sha256'],initial_state_sha256='i',config_sha256='c'))
    events=write_stream(dest/'truth_events.jsonl.gz',[]);save(dest/'truth_manifest.json',dict(completed=True,events=events))
    save(dest/'track_ids_final.json',{})
    binding=read(HERE/'cpu_binding.json')
    meta=dict(card=card,completed=True,failure=None,distribution_version='1.1.0',seed=card['seed'],
        python_version=[3,10,12],python_executable=sys.executable,includes_first_model_load=True,model_warmup=False,
        peak_rss_bytes=100000000,cpu_affinity=[0,1,2,3],cpu_identity={'model name':['fixture'],'flags':['a']},
        worker_session='fixture',torch_config='fixture',torch_threads=1,torch_interop_threads=1,
        deterministic_algorithms=False,team_action_seconds={'Red':[.1],'Blue':[.1]},
        conservative_team_seconds={'Red':[.2],'Blue':[.2]},pending_deploy_records=0,
        streams=streams,initial_rng='r',final_rng='r',live_nr1=False,
        projection_sha256={'PoolFocal':binding['c0_members'],'PoolOpponent':binding['c0_members']})
    save(dest/'metrics.json',meta);(dest/'match.log').write_text('normal completion\n')
    detail=dict(error=False,red_error_message='',blue_error_message='',scores={'Red':.8,'Blue':.2},finishedTime=wall,
        endReason='ELIMINATION',numAlives={'Red':4,'Blue':4},step_count=1,
        diagnostics=dict(schema='v1.1.0-hit-events-v1',distribution_version='1.1.0',
            score_basis='hit_events/all_fighters_remaining_missiles',spent_time=900.,time_bonus=.1,
            hit_counts={'Red':1,'Blue':0},launched_missiles={'Red':3,'Blue':0},
            hit_rates={'Red':1/3,'Blue':0.},winner_hit_rate=1/3))
    save(dest/'0/validation_results.json',dict(status='success',own=card['color'],win=int(card['color']=='Red'),
        loss=int(card['color']=='Blue'),draw=0,details={'0':detail}))


class ComparatorTests(unittest.TestCase):
    def test_cpu_runner_without_site_packages_and_timeout(self):
        import os,subprocess,time
        from cpu_runtime import run
        standalone=subprocess.run([sys.executable,'-I','-S','-c',
            "import runpy,sys;runpy.run_path(sys.argv[1]);print('no site packages required')",
            str(HERE/'cpu_runtime.py')],capture_output=True,text=True,check=True)
        self.assertIn('no site packages required',standalone.stdout)
        with tempfile.TemporaryDirectory() as temporary:
            work=Path(temporary);log=work/'child.log'
            run([sys.executable,'-I','-S','-c',"print('stdlib child ok',flush=True)"],log,
                timeout=5,deadline=time.monotonic()+60,cwd=work,env=dict(os.environ))
            self.assertIn('stdlib child ok',log.read_text())
            with self.assertRaises(TimeoutError):
                run([sys.executable,'-I','-S','-c',"import time;print('started',flush=True);time.sleep(30)"],
                    work/'timeout.log',timeout=.3,deadline=time.monotonic()+60,cwd=work,env=dict(os.environ))
            self.assertIn('started',(work/'timeout.log').read_text())
            tree=ast.parse((HERE/'cpu_runtime.py').read_text())
            for node in ast.walk(tree):
                if isinstance(node,ast.Import):self.assertNotIn('psutil',[n.name for n in node.names])
                if isinstance(node,ast.ImportFrom):self.assertNotEqual(node.module,'psutil')

    def test_actual_notebook_preparation_and_launch_cells(self):
        import os,time
        spec=read(HERE/'campaign.json')
        for job in spec['jobs']:
            nb=read(ROOT/job['notebook']);calls=[];saved=[]
            scope=dict(state={'status':'inputs_checked','stage_started_utc':'2026-10-17T00:00:00+00:00'},
                run=lambda command,*args,**kwargs:calls.append(command),sys=sys,os=os,time=time,
                HELPERS=Path('/tmp/fixture_helpers'),BUNDLE=Path('/tmp/fixture_bundle'),
                OUT=Path('/tmp/fixture_output'),VENV=Path('/tmp/fixture_venv'),REPO=Path('/tmp/fixture_repo'),
                DIST=Path('/tmp/fixture_dist'),DEADLINE=time.monotonic()+14400,SPEC=spec,JOB=job,
                read=lambda path:spec['bundle_environment'],save=lambda *args:saved.append(args))
            for cell in nb['cells'][1:]:exec(compile(cell['source'],'actual Notebook cell','exec'),scope)
            self.assertEqual([Path(c[1]).name for c in calls],
                ['restore_runtime.py','check_runtime.py','check_output.py','compare_cpu.py','check_output.py'])
            self.assertEqual(calls[2][2],'prerequisites');self.assertEqual(calls[4][2],'complete')
            self.assertEqual(scope['state']['status'],'complete_pending_api_recovery')
            self.assertEqual('--first-recovery' in calls[3],bool(job['requires']))
            self.assertEqual(calls[3][0],'/tmp/fixture_venv/bin/python')

    def test_python_kernel_metadata_required(self):
        from recover import codes
        spec=read(HERE/'campaign.json')
        for job in spec['jobs']:
            nb=read(ROOT/job['notebook'])
            self.assertEqual(len(codes(nb)),4)
            for bad in ({},dict(language_info=dict(name='python'))):
                broken=dict(nb,metadata=bad)
                with self.assertRaises(ValueError):codes(broken)

    def test_saved_notebook_gate_and_checkpoint_identity(self):
        spec=read(HERE/'campaign.json')
        for job in spec['jobs']:
            nb=read(ROOT/job['notebook']);self.assertEqual(len(nb['cells']),4)
            tree=ast.parse(nb['cells'][0]['source'])
            gate=next(n for n in tree.body if isinstance(n,ast.Try))
            check=next(n for n in gate.body if isinstance(n,ast.Assert) and 'set(RECOVERY_GATES)' in ast.unparse(n))
            code=compile(ast.fix_missing_locations(ast.Module(body=[check],type_ignores=[])),'#recovery-gate','exec')
            ns=dict(RECOVERY_GATES={},JOB=job)
            if job['job']==1:exec(code,ns)
            else:
                with self.assertRaises(AssertionError):exec(code,ns)
        from analyze_cpu import model_identity
        a=dict(c0_members={'model.pth':'original'},trained={'A':dict(checkpoint={'sha256':'a'},certificate_sha256='c',checkpoint_path='/input/a')})
        b=copy.deepcopy(a);b['trained']['A']['checkpoint_path']='/another_mount/a'
        self.assertEqual(model_identity(a),model_identity(b))
        b['trained']['A']['checkpoint']['sha256']='changed'
        self.assertNotEqual(model_identity(a),model_identity(b))
    def test_full_card_matrix_complete_blocks_and_budget(self):
        path=ROOT/'experiments/2026-10-16_pool-and-training-plan/cards.csv'
        for track,variants in (('NR1',2),('T1',3)):
            group=blocks(path,track,'exploration')
            self.assertTrue(all(len(g)==variants for g in group))
            self.assertTrue(all(sum(map(len,j))<=6 for j in jobs(group)))
        from compare_cpu import prepare
        with tempfile.TemporaryDirectory() as t:
            b=read(HERE/'cpu_binding.json')
            self.assertEqual(prepare(path.parent,'T1','adapter_baseline',b,Path(t)/'jobs'),2)
            self.assertEqual(len(read(Path(t)/'jobs/job001.json')['blocks']),1)
            with self.assertRaises(ValueError):prepare(path.parent,'T1','exploration',b,Path(t)/'bad')

    def test_exact_adapter_and_bad_cpu_rng_time_score(self):
        spec=read(HERE/'campaign.json');cards=spec['jobs'][0]['blocks'][0]
        with tempfile.TemporaryDirectory() as t:
            dirs=[Path(t)/c['card_id'] for c in cards]
            for i,(d,c) in enumerate(zip(dirs,cards)):fixture_match(d,c,wall=i+1)
            self.assertEqual(verify_block(dirs,cards)['status'],'passed')
            for field,value in (('cpu_identity',{'model name':['different'],'flags':['a']}),('initial_rng','other'),('conservative_team_seconds',{'Red':[3.01],'Blue':[.2]})):
                original=read(dirs[1]/'metrics.json');bad=dict(original,**{field:value});save(dirs[1]/'metrics.json',bad)
                with self.assertRaises((ValueError,AssertionError)):verify_block(dirs,cards)
                save(dirs[1]/'metrics.json',original)
            result=read(dirs[1]/'0/validation_results.json');result['details']['0']['scores']['Red']=.7;save(dirs[1]/'0/validation_results.json',result)
            with self.assertRaises((ValueError,AssertionError)):verify_block(dirs,cards)

    def test_api_all_raw_receipt_and_tamper(self):
        spec=read(HERE/'campaign.json');job=spec['jobs'][0];cards=job['blocks'][0]
        with tempfile.TemporaryDirectory() as t:
            archive=Path(t);root=archive/'files'/(job['run_prefix']+'fixture');inner=root/'run';inner.mkdir(parents=True)
            save(root/'campaign.json',spec);save(root/'job.json',job);save(root/'environment.json',spec['bundle_environment'])
            h=inherited_helpers()
            for name in spec['helpers_sha256']:
                data=(HERE/name).read_text() if (HERE/name).exists() else h[name]
                p=root/'helpers'/name;p.parent.mkdir(exist_ok=True);p.write_text(data)
            save(inner/'job.json',job);save(inner/'binding.json',spec['cpu_binding'])
            dirs=[inner/'matches'/c['card_id'] for c in cards]
            for d,c in zip(dirs,cards):fixture_match(d,c)
            report=verify_block(dirs,cards);save(inner/'block_001.json',report)
            save(inner/'summary.json',dict(status='complete_pending_api_recovery',active_match=None,completed_blocks=[cards[0]['block_id']],native_verified_matches=2,stage_started_utc='2026-10-17T00:00:00+00:00'))
            complete_output(root)
            save(archive/'metadata.json',dict(ref='masahirotatsuta/fixture',id=1,currentVersionNumber=1,isPrivate=True,dockerImage=spec['docker_image'],enableGpu=False,enableTpu=False,enableInternet=False,language='python',kernelType='notebook',kernelDataSources=[spec['kernel_input']],datasetDataSources=[spec['dataset_input']]))
            save(archive/'status.json',dict(status='complete'))
            (archive/'notebook.ipynb').write_bytes((ROOT/job['notebook']).read_bytes())
            save(archive/'inventory.json',{str(p.relative_to(archive)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in archive.rglob('*') if p.is_file() and p.name!='inventory.json'})
            self.assertEqual(verify_api(archive,job,spec,ROOT/job['notebook'])['status'],'api_and_all_files_verified')
            (dirs[0]/'match.log').write_text('tampered')
            with self.assertRaises(ValueError):verify_api(archive,job,spec,ROOT/job['notebook'])


class ArtifactTests(unittest.TestCase):
    def test_isolated_cwd_resolves_actual_fight_mission_files(self):
        import os,shutil,zipfile
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);base=root/'base';base.mkdir()
            with zipfile.ZipFile(ROOT/'submissions/learner50_20261014_candidate.zip') as z:z.extractall(base/'FinalL50')
            for name in ('src','Agents','H4'):(base/name).mkdir()
            (base/'validate.py').write_text('')
            work=root/'work';work.mkdir()
            with self.assertRaises(FileNotFoundError):materialize(base,work,dict(variant='C0'),read(HERE/'cpu_binding.json'))
            shutil.rmtree(work);work.mkdir();shutil.copytree(ROOT/'common',base/'common')
            materialize(base,work,dict(variant='C0'),read(HERE/'cpu_binding.json'))
            tree=ast.parse((ROOT/'src/fight.py').read_text())
            cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Fight')
            ctor=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
            statement=next(n for n in ctor.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='configs' for t in n.targets))
            for division in ('open','youth'):
                configs=eval(compile(ast.Expression(statement.value),'actual Fight mission paths','eval'),
                    dict(os=os,division=division,match_config={'common_dir':'common','youth':division=='youth','visualize':False},loggerConfig={},seed=26101800))
                for relative in configs[:2]:
                    path=work/relative;self.assertTrue(path.is_file(),relative)
                    self.assertEqual(sha(path),sha(ROOT/relative));self.assertIsInstance(read(path),dict)
            self.assertEqual((work/'common').resolve(),(base/'common').resolve())

    def test_candidate_projection_immutable_c0_and_cert_rejection(self):
        binding=read(HERE/'cpu_binding.json')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);base=root/'base';base.mkdir()
            import zipfile
            with zipfile.ZipFile(ROOT/'submissions/learner50_20261014_candidate.zip') as z:z.extractall(base/'FinalL50')
            for name in ('src','Agents','H4','common'):(base/name).mkdir()
            (base/'validate.py').write_text('')
            work=root/'work';work.mkdir()
            projection=materialize(base,work,dict(variant='C0'),binding)
            self.assertEqual(projection['PoolFocal'],binding['c0_members']);self.assertEqual(projection['PoolOpponent'],binding['c0_members'])
            with self.assertRaises(ValueError):
                certificate(base/'FinalL50/checkpoint.json','A',read(ROOT/'experiments/2026-10-16_pool-and-training-plan/training_spec.json'),binding['plan_verification_sha256'],binding['c0_members'])
            self.assertEqual(sha(ROOT/'submissions/learner50_20261014_candidate.zip'),'e5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994')

    def test_triple_fresh_process_coordinator_projection_and_gates(self):
        from compare_cpu import run_job
        from pool_data import validate_job
        from datetime import datetime,timezone
        import time
        binding=read(HERE/'cpu_binding.json');spec=read(ROOT/'experiments/2026-10-16_pool-and-training-plan/training_spec.json')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);base=root/'base';base.mkdir()
            import zipfile
            with zipfile.ZipFile(ROOT/'submissions/learner50_20261014_candidate.zip') as z:z.extractall(base/'FinalL50')
            for name in ('src','Agents','H4','common'):(base/name).mkdir()
            (base/'validate.py').write_text('')
            for arm in ('A','B'):
                dest=root/arm;dest.mkdir();(dest/'chosen.pth').write_bytes(('fixture, never loaded '+arm).encode())
                c=dict(status='passed',arm=arm,distribution_version='1.1.0',initial_weight_sha256=spec['initial_weight_sha256'],
                    model_config_sha256=binding['c0_members']['model_config.json'],agent_config_sha256=binding['c0_members']['agent_config.json'],
                    plan_verification_sha256=binding['plan_verification_sha256'],selection='last_atomic_checkpoint_before_deadline',
                    full_state_dict_checked=True,cpu_load=True,all_finite=True,changed_from_initial=True,normal_shutdown=True,bound_before_cpu_scores=True,
                    elapsed_seconds=10801,selected_elapsed_seconds=10799,optimizer_updates=1001,epoch=3,completed_matches=16,
                    checkpoint='chosen.pth',sha256=sha(dest/'chosen.pth'))
                save(dest/'certificate.json',c)
                binding['trained'][arm]=certificate(dest/'certificate.json',arm,spec,binding['plan_verification_sha256'],binding['c0_members'])
            binding['authorized_stage']=['T1','exploration']
            binding['binding_sha256']=hashlib.sha256(json.dumps({k:v for k,v in binding.items() if k!='binding_sha256'},sort_keys=True).encode()).hexdigest()
            group=blocks(ROOT/'experiments/2026-10-16_pool-and-training-plan/cards.csv','T1','exploration')[0]
            job=dict(job=1,track='T1',stage='exploration',blocks=[group],binding_sha256=binding['binding_sha256'],requires_first_job_recovery=False,output_lease_bytes=64*1024**2)
            save(root/'job.json',job);commands=[]
            def fake_run(cmd,logfile,**kw):
                commands.append((cmd,kw));dest=Path(cmd[2]);card=read(cmd[3]);projection=read(cmd[4])['projection']
                fixture_match(dest,card);m=read(dest/'metrics.json');m['projection_sha256']=projection;save(dest/'metrics.json',m)
                self.assertEqual(projection['PoolOpponent'],binding['c0_members'])
                if card['variant'] in ('A','B'):
                    changed={k for k in projection['PoolFocal'] if projection['PoolFocal'][k]!=binding['c0_members'][k]}
                    self.assertEqual(changed,{'model.pth','checkpoint.json'})
            started=datetime.now(timezone.utc).isoformat()
            with patch.object(sys,'version_info',(3,10,12)),patch.object(sys,'platform','linux'),patch.dict(sys.modules,cpu_runtime=types.SimpleNamespace(run=fake_run)):
                state=run_job(root/'job.json',base,root/'run',binding,started,time.monotonic()+14400)
                self.assertEqual(state['native_verified_matches'],3)
                self.assertEqual([read(cmd[3])['variant'] for cmd,_ in commands],[c['variant'] for c in group])
                self.assertTrue(all(kw['env']['PYTHONHASHSEED']==str(group[0]['seed']) and kw['timeout']==1800 for _,kw in commands))
                job['job']=2;job['requires_first_job_recovery']=True;save(root/'job2.json',job)
                with self.assertRaises(ValueError):run_job(root/'job2.json',base,root/'not_started',binding,started,time.monotonic()+14400)
            bad=copy.deepcopy(job);bad['blocks'][0].pop()
            with self.assertRaises(ValueError):validate_job(bad)


if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():sys.exit(1)
    save(HERE/'verification.json',dict(status='passed',stub_test_groups=result.testsRun,
        methodology='stdlib + stubs; actual pinned Generator/ReplayBuffer AST executed without torch/NumPy/Ray/ASRC/pickle',
        native_runs=0,model_loads=0,training_runs=0,remote_api_calls=0,performance_samples_added=0,
        preimplementation_commit='eb90a52',build_manifest_sha256=sha(HERE/'build_manifest.json')))
