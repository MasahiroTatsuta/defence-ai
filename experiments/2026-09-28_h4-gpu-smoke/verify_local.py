"""実GPU/Ray/torch/ASRCなし。固定H4本体、HandyRL経路、Notebookを軽量検証。"""
import ast
import base64
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import random
import shutil
import sys
import tempfile
import types
from unittest.mock import patch
import zipfile
import numpy as np
import yaml
from build_notebook import build,HERE,ROOT,OLD,SEED_SOURCE,SEED_PATCH,INITIALIZER_PATCH
from episode_audit import check_moments,native


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path,submodule_search_locations=[str(path.parent)] if path.name=='__init__.py' else None)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m


def reject(fn,*args):
    try:fn(*args)
    except (AssertionError,ValueError,RuntimeError,FileNotFoundError,TimeoutError):return
    raise AssertionError('invalid input accepted')


def fake_modules():
    result={n:types.ModuleType(n) for n in ('ASRCAISim1','ASRCAISim1.policy','ASRCAISim1.common',
        'ASRCAISim1.plugins','ASRCAISim1.plugins.HandyRLUtility','ASRCAISim1.plugins.HandyRLUtility.model')}
    result['ASRCAISim1.policy'].StandalonePolicy=type('StandalonePolicy',(),{})
    result['ASRCAISim1.common'].addPythonClass=lambda *a:None
    class ModelBase:
        def __init__(self,obs,ac,dist,config):self.observation_space=obs;self.action_space=ac
    result['ASRCAISim1.plugins.HandyRLUtility.model'].ModelBase=ModelBase
    return result


def policy_tests():
    h4root=ROOT/'experiments/2026-09-26_evasion-confirmation/recovered/evasion_confirm_20260926T120911Z_cc2803/payload/eval/H4'
    h4=load('H4',h4root/'__init__.py');bridge=load('h4_bridge',HERE/'h4_bridge.py')
    # 既存Policyテストから観測fixture関数だけ利用する。
    source=ast.parse((ROOT/'tests/test_rulebased_v1_policy.py').read_text())
    node=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='make_obs')
    ns={'np':np};exec(compile(ast.Module(body=[node],type_ignores=[]),'fixture','exec'),ns);make_obs=ns['make_obs']
    class Space(dict):
        def contains(self,a):return isinstance(a,dict) and set(a)==set(self) and all(isinstance(v,(int,np.integer)) and 0<=v<self[k].n for k,v in a.items())
    ac=Space({k:types.SimpleNamespace(n=n) for k,n in dict(turn=24,speed=3,alt=7,target=6).items()})
    model=bridge.FrozenH4Model(None,ac,None,{})
    reference=h4.getUserPolicy(bridge.policy_args());hidden={i:model.init_hidden([]) for i in range(1,5)}
    assert len({id(v) for v in hidden.values()})==4
    rng=random.getstate();nrng=np.random.get_state()
    for t in range(30):
        for i in range(1,5):
            obs=make_obs(idx=i,x=-40 if t>5 else 0,y=(-90 if i==1 else 90) if t>5 else 0,
                threatAz=45 if t%7==0 else None,remMsls=max(0,6-t//5),
                enemy=(10.,60.,1,.1),escorted=(40.,70.,2,.2),marginSide=5 if t==15 else 150)
            obs['own'][10]=t*3
            before=copy.deepcopy(obs)
            result=model.inference(obs,hidden[i]);dist=model.get_action_dist(result['policy'])
            a=dist.sample(False,.9);b=reference.step(obs,0,False,None,f'Blue{i}',None,ac)
            assert a==b and all(np.array_equal(obs[k],before[k]) for k in obs)
            assert set(dist.log_prob(a))==set(a)
            a['turn']=(a['turn']+1)%24;assert dist.sample()==b # sampler does not expose mutable source
    assert random.getstate()==rng and np.array_equal(np.random.get_state()[1],nrng[1])
    fresh=model.init_hidden([]);assert fresh is not hidden[1] and not fresh.flanked and not fresh._tick
    reject(model.init_hidden,4);reject(model.inference,make_obs(),None);reject(model.forward,None)
    return h4


def match_tests():
    # 実setAgent本体を抽出して継承し、固定6カードとその後の選択を検査する。
    base_source=ast.parse((ROOT/'simulator/core_plugins/MatchMaker/MatchMaker/TwoTeamCombatMatchMaker.py').read_text())
    cls=next(n for n in base_source.body if isinstance(n,ast.ClassDef) and n.name=='TwoTeamCombatMatchMaker')
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='setAgent')
    ns={'np':np};exec(compile(ast.Module(body=[fn],type_ignores=[]),'original_setAgent','exec'),ns)
    base=type('Base',(),{'setAgent':ns['setAgent']})
    package=types.ModuleType('r8_contest_models');module=types.ModuleType('r8_contest_models.R8ContestTwoTeamCombatMatchMaker');module.R8ContestTwoTeamCombatMatchMaker=base
    with patch.dict(sys.modules,{'r8_contest_models':package,'r8_contest_models.R8ContestTwoTeamCombatMatchMaker':module}):
        mixed=load('mixed_matchmaker',HERE/'mixed_matchmaker.py');obj=mixed.H4SmokeMatchMaker()
        obj.teams=['Blue','Red'];obj.match_config={'warm_up_episodes':0};obj.random=np.random.RandomState(123)
        obj.policyInfo={'Learner':dict(numEpisodesForTrain=0,activePast=set())};obj.policy_config={n:{} for n in ('Learner','H4','Initial')}
        cards=[obj.setAgent({'Blue':{},'Red':{}},'test',0) for _ in range(30)]
        for i,c in enumerate(cards):
            own='Blue' if i%2==0 else 'Red';enemy='Red' if own=='Blue' else 'Blue'
            assert c[own]['Policy']=='Learner' and c[own]['Weight']==-1
            if i<6:assert c[enemy]['Policy']==('H4','H4','Initial','Initial','Learner','Learner')[i]
            if c[enemy]['Weight']>=0:assert c[enemy]['Suffix']=='_Past_'+enemy
            assert c[own]['Suffix']==''
        assert sum(any(x['Policy']=='H4' for x in c.values()) for c in cards[6:])==12
    good={k:{i:None for i in range(4)} for k in ('observation','action','hidden_in','selected_prob','legal_actions','value')}
    assert check_moments(['Learner']*4+['H4']*4,[good])==1
    bad=copy.deepcopy(good);bad['observation'][4]=None;reject(check_moments,['Learner']*4+['H4']*4,[bad])
    reject(check_moments,['H4']*8,[good])


def generator_tests(h4):
    # 実MatchMakerの護衛初期位置はndarrayであり、ログ保存時だけPython型へ変換する。
    source=ast.parse((ROOT/'simulator/user_plugins/r8_contest_models/r8_contest_models/R8ContestTwoTeamCombatMatchMaker.py').read_text())
    fn=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='getForEscort')
    ns={'np':np};exec(compile(ast.Module(body=[fn],type_ignores=[]),'escort_initial','exec'),ns)
    state=ns['getForEscort'](.3,np.array([60000,100000,-10000]),np.array([-60000,100000,-10000]),5000,250)
    before=copy.deepcopy(state);converted=json.loads(json.dumps(native(dict(state=state,count=np.int64(4))),allow_nan=False))
    assert converted['count']==4 and isinstance(converted['state']['pos'],list) and np.array_equal(state['pos'],before['pos'])
    import bz2,pickle,collections
    bridge=sys.modules['h4_bridge']
    make={};tree=ast.parse((ROOT/'tests/test_rulebased_v1_policy.py').read_text())
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='make_obs')
    make['np']=np;exec(compile(ast.Module(body=[fn],type_ignores=[]),'obs','exec'),make)
    class Space(dict):
        def contains(self,a):return all(0<=v<self[k].n for k,v in a.items())
    ac=Space({k:types.SimpleNamespace(n=n) for k,n in dict(turn=24,speed=3,alt=7,target=6).items()})
    frozen=bridge.FrozenH4Model(None,ac,None,{})
    # 実ModelWrapperの経路でも、H4のPython状態をTensorへ変換しないことを検査。
    msource=ast.parse((ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample/handyrl/model.py').read_text())
    wcls=next(n for n in msource.body if isinstance(n,ast.ClassDef) and n.name=='ModelWrapper')
    methods=[n for n in wcls.body if isinstance(n,ast.FunctionDef) and n.name in ('init_hidden','get_action_dist','inference')]
    util=ast.parse((ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample/handyrl/util.py').read_text())
    mapper=next(n for n in util.body if isinstance(n,ast.FunctionDef) and n.name=='map_r')
    wn={'torch':types.SimpleNamespace(Tensor=type('Tensor',(),{}))}
    wc=ast.ClassDef(name='Wrapper',bases=[],keywords=[],body=methods,decorator_list=[])
    exec(compile(ast.fix_missing_locations(ast.Module(body=[mapper,wc],type_ignores=[])),'real_model_wrapper','exec'),wn)
    wrapped=wn['Wrapper']();wrapped.model=frozen
    class Learner:
        def init_hidden(self):return np.zeros(1)
        def inference(self,obs,hidden):return dict(policy={'a':0},hidden=hidden,value=np.zeros(1))
        def get_action_dist(self,params,legal):return bridge.FixedAction(params)
    class Env:
        def __init__(self,reverse):self.policy_map=(['H4']*4+['Learner']*4) if reverse else (['Learner']*4+['H4']*4)
        def setMatch(self,args):pass
        def reset(self):self.tick=0;self.reference=h4.getUserPolicy(bridge.policy_args())
        def players(self):return list(range(8))
        def terminal(self):return self.tick==3
        def turns(self):return self.players()
        def observers(self):return []
        def observation(self,p):
            if self.policy_map[p]=='Learner':return {'x':np.zeros(1)}
            ob=make['make_obs'](idx=p%4+1,enemy=(10.,60.,1,.1));ob['own'][10]=self.tick*3;return ob
        def legal_actions(self,p):return None
        def step(self,actions):
            for p,a in actions.items():
                if self.policy_map[p]=='H4':assert a==self.reference.step(self.observation(p),0,False,None,str(p),None,ac)
            self.tick+=1
        def getImitationInfo(self):return {}
        def getAuxiliaryTaskTruth(self):return {}
        def reward(self):return {p:0. for p in self.players()}
        def outcome(self):return self.reward()
        def score(self):return self.reward()
    source=ast.parse((ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample/handyrl/generation.py').read_text())
    cls=next(n for n in source.body if isinstance(n,ast.ClassDef) and n.name=='Generator')
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='generate')
    ns=dict(np=np,random=random,collections=collections,bz2=bz2,cloudpickle=pickle,ray=types.SimpleNamespace(put=lambda x:x))
    exec(compile(ast.Module(body=[fn],type_ignores=[]),'real_generator','exec'),ns)
    for reverse in (False,True):
        env=Env(reverse)
        args=dict(observation=False,gamma=.997,policy_to_train='Learner',compress_steps=2,
            replay_buffer_config=dict(discard_untrainable_players=True),exploration_config={})
        obj=types.SimpleNamespace(env=env,args=args,match_monitor=types.SimpleNamespace(onEpisodeBegin=lambda:None,onEpisodeEnd=lambda a:{}))
        for _ in range(2):
            ep=ns['generate'](obj,{'Learner':Learner(),'H4':wrapped},dict(match_info={},exploration={'Learner':.4,'H4':None},deterministics={'Learner':False,'H4':True},match_type='test'))
            moments=[m for chunk in ep['moment'] for m in pickle.loads(bz2.decompress(chunk))]
            assert check_moments(ep['policy_map'],moments)==3
            assert all(set(m['observation'])=={p for p in range(8) if env.policy_map[p]=='Learner'} for m in moments)
    # 本体のstrict=False要求がstrict=Trueへ変換され、部分ロードを受理しない。
    m=types.ModuleType('r8_contest_sample.R8ContestTorchNNSampleForHandyRL')
    class Base:
        def load_state_dict(self,state_dict,strict=True,assign=False):
            assert strict and not assign
            if set(state_dict)!={'required'}:raise RuntimeError('missing key')
            return 'strict loaded'
    m.R8ContestTorchNNSampleForHandyRL=Base
    with patch.dict(sys.modules,{'r8_contest_sample.R8ContestTorchNNSampleForHandyRL':m}):
        strict=load('strict_start',HERE/'strict_start.py').StrictStartModel()
        assert strict.load_state_dict({'required':1},strict=False)=='strict loaded'
        reject(strict.load_state_dict,{},False)
    source=ast.parse((HERE/'verify_smoke.py').read_text());fn=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='coverage')
    ns={};exec(compile(ast.Module(body=[fn],type_ignores=[]),'coverage','exec'),ns)
    rows=[dict(Blue=a,Red=b) for a,b in (('H4*','Learner*'),('Learner*','H4*'),('Initial*','Learner*'),('Learner*','Learner'))]
    assert len(ns['coverage'](rows))==4
    reject(ns['coverage'],rows[1:])


def notebook_tests(h4):
    nb=build();codes=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
    old=json.loads((OLD/'defence-ai.ipynb').read_text());packed=None
    for cell in old['cells']:
        if cell['cell_type']!='code':continue
        for node in ast.parse(''.join(cell['source'])).body:
            if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='ARCHIVE_B64' for t in node.targets):packed=ast.literal_eval(node.value)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);source=tmp/'input/source'/OLD.name;payload=source/'payload';payload.mkdir(parents=True)
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(packed))) as z:z.extractall(payload)
        shutil.copy2(OLD/'summary.json',source/'summary.json')
        (tmp/'input/alias').symlink_to(source.parent);(tmp/'input/dist').symlink_to(ROOT/'dist')
        weight=tmp/'input/weights/Learner-50.pth';weight.parent.mkdir()
        # 現行提出ZIPの実重みをfixtureへ。torchロードはしない。
        with zipfile.ZipFile(ROOT/'submissions/learner50_20260923_candidate.zip') as z:weight.write_bytes(z.read('model.pth'))
        first=codes[0].replace("Path('/kaggle/working')",f'Path({str(tmp)!r})').replace("'/kaggle/input'",repr(str(tmp/'input')))
        ns={}
        runtime=types.ModuleType('runtime');runtime.run=lambda *a,**kw:None
        runtime.save=lambda p,d:p.write_text(json.dumps(d,allow_nan=False))
        sys.modules['runtime']=runtime
        with patch('subprocess.run'):exec(first,ns)
        assert ns['SMOKE_DEADLINE']-ns['SMOKE_STARTED']==10800
        seed_source=(ns['PAYLOAD']/SEED_SOURCE).read_text()
        assert seed_source==(payload/SEED_SOURCE).read_text().replace(*SEED_PATCH).replace(*INITIALIZER_PATCH)
        assert ns['state']['smoke_revision']==3
        changed=[n for n,h in ns['BASE_SOURCE_HASHES'].items() if ns['SOURCE_HASHES'][n]!=h]
        assert set(changed)=={SEED_SOURCE,'helpers/prepare_training.py','helpers/launch_training.py'}
        assert (ns['OUT']/'Learner-50.pth').read_bytes()==weight.read_bytes()
        sys.path.insert(0,str(ns['PAYLOAD']/'helpers'))
        from smoke_config import make_config
        prepare=load('prepare_training',HERE/'prepare_training.py')
        # getUserAgentModelConfig only reads JSON; H4 Agent class is not imported.
        calls=[]
        def fake(cmd,logfile,**kw):
            calls.append(cmd);logfile.write_text('fixture\n')
            if cmd[1].endswith('prepare_training.py'):
                config=prepare.prepare(ns['OUT'],ns['REPO']);base=yaml.safe_load((ns['REPO']/'R8_contest_open_sample_S_phase2.yaml').read_text())
                expected=make_config(base,ns['OUT']/'training');actual=copy.deepcopy(config)
                actual['policy_config']['Learner']['initial_weight']=None;actual['policy_config'].pop('H4')
                actual['match_maker_args']['match_maker_class']=expected['match_maker_args']['match_maker_class']
                actual['env_args']['env_config']['config'].pop();assert actual==expected
            if cmd[1].endswith('preflight.py'):
                assert kw['env']['CUDA_VISIBLE_DEVICES']=='' and kw['timeout']==600
                (ns['OUT']/('preflight_'+cmd[-1]+'.json')).write_text('{"status":"passed"}')
            if cmd[1].endswith('launch_training.py'):
                assert kw['timeout']==2700 and kw['deadline']==ns['SMOKE_DEADLINE']-300
                p=ns['OUT']/'training/fixture/policies/checkpoints/Learner-2.pth';p.parent.mkdir(parents=True);p.write_bytes(b'fixture')
            if cmd[1].endswith('verify_smoke.py'):
                assert kw['env']['CUDA_VISIBLE_DEVICES']==''
                (ns['OUT']/'checkpoint_check.json').write_text('{"status":"passed","reached_target":true}')
            return .1
        ns['run']=fake
        second=codes[1].replace("Path('/kaggle/input')",f'Path({str(tmp/"input")!r})')
        exec(second,ns);exec(codes[2],ns);exec(codes[3],ns)
        assert ns['state']['status']=='passed_pending_recovery' and len(calls)==9
        # 途中失敗の保存と、その後のGPU実行阻止。
        for cell,status in ((codes[2],'environment_prepared'),(codes[3],'ready_to_train')):
            ns['state']['status']=status
            def fail(*args,**kw):raise TimeoutError('fixture stop')
            ns['run']=fail;reject(exec,cell,ns)
            saved=json.loads((ns['OUT']/'summary.json').read_text());assert saved['status']=='failed' and 'fixture stop' in saved['reason']
        weight.write_bytes(b'wrong weight')
        with patch('subprocess.run'):reject(exec,first,{})
    md=(ROOT/'kaggle_nb/notebooks/gpu_h4_smoke_cells.md').read_text()
    for code in codes:assert '\n'+code.rstrip()+'\n```' in md


def main():
    from verify_seed import main as verify_seed
    verify_seed()
    from verify_initializer import main as verify_initializer
    verify_initializer()
    with patch.dict(sys.modules,fake_modules()),contextlib.redirect_stdout(io.StringIO()):
        h4=policy_tests();match_tests();generator_tests(h4);notebook_tests(h4)
    assert not any(m in sys.modules for m in ('torch','ray','ASRCAISim1'))
    print('PASS: actual H4 120 actions/state isolation/reset/RNG; real MatchMaker method and 30 cards; actual Generator four episodes/replay exclusion/strict load/coverage; 4-cell fixture/config invariance/failures/input weight hash; no real torch/Ray/ASRC.')


if __name__=='__main__':main()
