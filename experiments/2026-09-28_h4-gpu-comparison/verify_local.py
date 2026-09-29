"""実torch/Ray/ASRCなし。配布wheelの対戦生成本体、時間/失敗経路、Notebookを検査。"""
import ast
from collections import Counter
import contextlib
import copy
import csv
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
import types
from unittest.mock import patch
import zipfile
import numpy as np
import yaml
from build_notebook import HERE,ROOT,BASE,build


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module
def reject(fn,*args):
    try:fn(*args)
    except (AssertionError,ValueError,RuntimeError,FileNotFoundError,TimeoutError):return
    raise AssertionError('invalid fixture accepted')
def native(value):
    if isinstance(value,np.ndarray):return value.tolist()
    if isinstance(value,np.generic):return value.item()
    if isinstance(value,dict):return {k:native(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [native(v) for v in value]
    return value


def match_tests():
    wheel_hashes=json.loads((BASE/'summary.json').read_text())['wheel_sha256']
    def wheel_source(wheel,tail):
        p=ROOT/'dist/linux'/wheel
        assert hashlib.sha256(p.read_bytes()).hexdigest()==wheel_hashes[wheel]
        with zipfile.ZipFile(p) as z:
            name,=[n for n in z.namelist() if n.endswith(tail)]
            return z.read(name).decode()
    core=ast.parse(wheel_source('matchmaker-1.0.0-py3-none-any.whl','/TwoTeamCombatMatchMaker.py'))
    cls=next(n for n in core.body if isinstance(n,ast.ClassDef) and n.name=='TwoTeamCombatMatchMaker')
    methods=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in ('setAgent','setCommonCondition')]
    helpers=[n for n in core.body if isinstance(n,ast.FunctionDef) and n.name in ('keepAngle','invert','getRandomizedInitialState')]
    base=ast.ClassDef(name='TwoTeamCombatMatchMaker',bases=[],keywords=[],body=methods,decorator_list=[])
    ns=dict(np=np,copy=copy)
    exec(compile(ast.fix_missing_locations(ast.Module(body=helpers+[base],type_ignores=[])),'wheel_base','exec'),ns)
    tree=ast.parse(wheel_source('r8_contest_models-1.0.0-py3-none-any.whl','/R8ContestTwoTeamCombatMatchMaker.py'))
    nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))]
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'wheel_r8','exec'),ns)
    module=types.ModuleType('r8_contest_models.R8ContestTwoTeamCombatMatchMaker');module.R8ContestTwoTeamCombatMatchMaker=ns['R8ContestTwoTeamCombatMatchMaker']
    with patch.dict(sys.modules,{'r8_contest_models':types.ModuleType('r8_contest_models'),'r8_contest_models.R8ContestTwoTeamCombatMatchMaker':module}):
        cls=load('comparison_matchmaker',HERE/'comparison_matchmaker.py').ComparisonMatchMaker
    config=yaml.safe_load((BASE/'training_config.yaml').read_text())
    def make(mode,past):
        obj=cls();obj.teams=['Blue','Red'];obj.random=np.random.RandomState(42);obj.youth=False
        obj.config=dict(comparison_mode=mode,comparison_seed=26092810)
        obj.match_config=copy.deepcopy(config['match_maker_args']['match_config']);obj.policy_config=config['policy_config']
        obj.policyInfo={'Learner':dict(numEpisodesForTrain=100,activePast=past)}
        return obj
    states={}
    before=np.random.get_state()
    for past in (set(),{10,20}):
        a=make('control',past);b=make('h4_half',past);cards={'A_control':[],'B_h4':[]}
        for i in range(40):
            x=a.makeNextMatch('fixture',1);y=b.makeNextMatch('fixture',2)
            for c,mode in ((x,'control'),(y,'h4_half')):
                own='Blue' if i%2==0 else 'Red';enemy='Red' if own=='Blue' else 'Blue'
                assert c['teams'][own]['Policy']=='Learner' and c['teams'][own]['Weight']==-1
                op=c['teams'][enemy];assert (op['Policy']=='H4')==(mode=='h4_half' and i%4<2)
                if op['Weight']>=0:assert op['Suffix']=='_Past_'+enemy
            assert native(x['common'])==native(y['common'])
            for team in a.teams:assert native(x['teams'][team]['InitialState'])==native(y['teams'][team]['InitialState'])
            if i%4>=2:assert native(x['teams'])==native(y['teams'])
            cards['A_control'].append(native(x));cards['B_h4'].append(native(y))
        assert Counter(c['teams']['Red' if i%2==0 else 'Blue']['Policy'] for i,c in enumerate(cards['B_h4']))['H4']==20
        states[bool(past)]=cards
    assert np.array_equal(np.random.get_state()[1],before[1]) and np.random.get_state()[2:]==before[2:]
    # 学習進捗で過去重み候補が異なっても配置・性能の共通乱数を維持。
    for arm in cards:
        for x,y in zip(states[False][arm],states[True][arm]):
            assert x['common']==y['common']
            for team in a.teams:assert x['teams'][team]['InitialState']==y['teams'][team]['InitialState']
    return states[False]


def write_records(dest,cards):
    audit=dest/'episode_audit';audit.mkdir(exist_ok=True)
    rows=[]
    for i,c in enumerate(cards):
        maps=[]
        for t in ('Blue','Red'):maps.extend([c['teams'][t]['Policy']+c['teams'][t]['Suffix']]*4)
        (audit/f'{i}.json').write_text(json.dumps(dict(steps=2,policy_map=maps,match_info=c,trainable_players=4,h4_excluded_from_learning=True)))
        rows.append(dict(Episode=i+1,Blue=c['teams']['Blue']['Policy'],Red=c['teams']['Red']['Policy'],numSteps=2))
    p=dest/'training/fixture/matches/matches_fixture.csv';p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    p=dest/'process_initialization';p.mkdir(exist_ok=True)
    for i in range(3):(p/f'{i}.json').write_text(json.dumps(dict(h4_registered=True,episode_audit_installed=True)))
    (dest/'training.log').write_text('elapsedTime 10810.0 sec.\nTime limit reached.\nLearner finished server\n')


def notebook_tests(cards):
    nb=build();codes=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);source=tmp/'input'/BASE.name;shutil.copytree(BASE,source)
        (tmp/'input/alias').symlink_to(source);(tmp/'input/dist').symlink_to(ROOT/'dist')
        weight=source/'Learner-50.pth'
        with zipfile.ZipFile(ROOT/'submissions/learner50_20260923_candidate.zip') as z:weight.write_bytes(z.read('model.pth'))
        runtime=types.ModuleType('runtime');runtime.run=lambda *a,**kw:None
        runtime.save=lambda p,d:p.write_text(json.dumps(d,allow_nan=False))
        sys.modules['runtime']=runtime
        first=codes[0].replace("Path('/kaggle/working')",f'Path({str(tmp)!r})').replace("'/kaggle/input'",repr(str(tmp/'input')))
        ns={}
        with patch('subprocess.run'):exec(first,ns)
        assert ns['SMOKE_DEADLINE']-ns['SMOKE_STARTED']==28800
        assert ns['BASE_SOURCE_HASHES']==json.loads((BASE/'summary.json').read_text())['source_sha256']
        for name,h in ns['SOURCE_HASHES'].items():assert hashlib.sha256((ns['PAYLOAD']/name).read_bytes()).hexdigest()==h
        sys.path.insert(0,str(ns['PAYLOAD']/'helpers'))
        h4=types.ModuleType('H4');h4.getUserAgentModelConfig=lambda:json.loads((BASE/'payload/module/H4/config.json').read_text())
        sys.modules['H4']=h4
        load('prepare_training',ns['PAYLOAD']/'helpers/prepare_training.py')
        prepare=load('prepare_pair',HERE/'prepare_pair.py');verify=load('verify_arm',HERE/'verify_arm.py');pair=load('verify_pair',HERE/'verify_pair.py')
        calls=[]
        def run(cmd,log,**kw):
            calls.append(Path(cmd[1] if cmd[1]!='-u' else cmd[2]).name);log.write_text('fixture\n')
            tool=calls[-1]
            if tool=='prepare_pair.py':
                prepare.main(ns['OUT'],ns['REPO'])
                a=yaml.safe_load((ns['OUT']/'A_control/training_config.yaml').read_text());b=yaml.safe_load((ns['OUT']/'B_h4/training_config.yaml').read_text())
                assert prepare.normalized(a)==prepare.normalized(b)
                base=yaml.safe_load((BASE/'training_config.yaml').read_text())
                reverted=copy.deepcopy(a)
                reverted['save_dir']=base['save_dir'];reverted['policy_config']['Learner']['initial_weight']=base['policy_config']['Learner']['initial_weight']
                reverted['train_args']['Learner'].update({k:base['train_args']['Learner'][k] for k in ('epochs','time_limit','seed')})
                for k in ('comparison_mode','comparison_seed'):reverted['match_maker_args'].pop(k)
                reverted['match_maker_args'].update({k:base['match_maker_args'][k] for k in ('match_maker_class','seed')})
                reverted['env_args']['env_config']['config'].pop();assert reverted==base
            elif tool=='preflight_compare.py':
                assert kw['timeout']==600 and kw['env']['CUDA_VISIBLE_DEVICES']==''
                (ns['OUT']/'B_h4'/f'preflight_{cmd[-1]}.json').write_text('{"status":"passed","all_h4_actions_equal":true}')
            elif tool=='launch_compare.py':
                dest=Path(cmd[-1]).parent;assert kw['timeout']==12000
                write_records(dest,cards[dest.name])
                p=dest/'training/fixture/policies/checkpoints/Learner-3.pth';p.parent.mkdir(parents=True);p.write_bytes(b'fixture')
            elif tool=='verify_arm.py':
                dest=Path(cmd[-1]);assert kw['env']['CUDA_VISIBLE_DEVICES']==''
                report=dict(status='passed',epoch=3,optimizer_updates=10,generated_matches=40,
                            initial_weight_verified=True,initial_weight_sha256='fixture')
                report.update(verify.check_records(dest,report))
                (dest/'checkpoint_check.json').write_text(json.dumps(report))
            elif tool=='verify_pair.py':pair.main(Path(cmd[-1]))
            return .1
        ns['run']=run
        second=codes[1].replace("Path('/kaggle/input')",f'Path({str(tmp/"input")!r})')
        exec(second,ns);exec(codes[2],ns);exec(codes[3],ns)
        assert ns['state']['status']=='passed_pending_recovery' and calls.count('launch_compare.py')==2
        assert calls.index('preflight_compare.py')<calls.index('launch_compare.py')
        a=ns['OUT']/'A_control';report=json.loads((a/'checkpoint_check.json').read_text())
        # 期限未達、相手/陣営混入、配置不一致、途中停止を拒否。
        log=(a/'training.log').read_text();(a/'training.log').write_text(log.replace('10810.0','10799.0'))
        reject(verify.check_records,a,report);(a/'training.log').write_text(log)
        p=a/'episode_audit/0.json';saved=p.read_text();bad=json.loads(saved);bad['match_info']['teams']['Blue']['Weight']=0;p.write_text(json.dumps(bad))
        reject(verify.check_records,a,report);p.write_text(saved)
        p=ns['OUT']/'B_h4/episode_audit/0.json';saved=p.read_text();bad=json.loads(saved);bad['match_info']['teams']['Blue']['InitialState'][0]['vel']+=1;p.write_text(json.dumps(bad))
        reject(pair.main,ns['OUT']);p.write_text(saved)
        ns['state']['status']='ready_to_train';ns['run']=lambda *a,**kw:(_ for _ in ()).throw(RuntimeError('fixture training failure'))
        reject(exec,codes[3],ns);assert ns['state']['status']=='failed' and 'fixture training failure' in ns['state']['reason']
        ns['state']['status']='ready_to_train';ns['SMOKE_DEADLINE']=time.monotonic()+100
        reject(exec,codes[3],ns);assert '残り時間' in ns['state']['reason']
        weight.write_bytes(b'bad input')
        with patch('subprocess.run'):reject(exec,first,{})
    md=(ROOT/'kaggle_nb/notebooks/gpu_h4_comparison_cells.md').read_text()
    for code in codes:assert '\n'+code.rstrip()+'\n```' in md


def launcher_tests():
    # 実launcher関数を実行し、actorのimport経路・開始乱数・終了処理をスタブで検査。
    funcs=[n for n in ast.parse((HERE/'launch_compare.py').read_text()).body if isinstance(n,ast.FunctionDef)]
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);calls=[];owned=[];seeds=[];samples=[]
        def mkdir(**kw):
            p=root/f'ray_{len(owned)}';(p/'session_latest/logs').mkdir(parents=True);owned.append(p);return str(p)
        def init(**kw):
            assert kw['address']=='local' and kw['num_cpus']==4 and kw['num_gpus']==1
            assert Path(kw['runtime_env']['env_vars']['H4_AUDIT_DIR']).parent.name==current
            calls.append('init')
        def shutdown():
            calls.append('shutdown');(owned[-1]/'session_latest/logs/worker-fixture.err').write_text('actor detail')
        def train(args):
            import random
            args['env_args']['env_config']['additionalInitializer']()
            samples.append((random.random(),np.random.random()))
            calls.append('train')
            if current=='B_h4':raise RuntimeError('fixture actor failure')
        ray=types.SimpleNamespace(init=init,shutdown=shutdown,cluster_resources=lambda:dict(GPU=1),
            _private=types.SimpleNamespace(services=types.SimpleNamespace(get_node_ip_address=lambda:'127.0.0.1')))
        ns=dict(json=json,os=os,Path=Path,sys=sys,shutil=shutil,yaml=yaml,ray=ray,
                tempfile=types.SimpleNamespace(mkdtemp=mkdir),custom_classes={},train_main=train,
                register=lambda:calls.append('register'),
                torch=types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda:True),manual_seed=seeds.append))
        exec(compile(ast.Module(body=funcs,type_ignores=[]),'actual_comparison_launcher','exec'),ns)
        launcher=types.ModuleType('launch_compare');launcher.initialize=ns['initialize']
        with patch.dict(sys.modules,{'launch_compare':launcher,'r8_contest_sample':types.ModuleType('r8_contest_sample')}):
            for current in ('A_control','B_h4'):
                out=root/current;out.mkdir();config=out/'training_config.yaml'
                config.write_text(yaml.safe_dump(dict(match_maker_args={},env_args=dict(env_config={}))))
                with patch.object(sys,'argv',['launch_compare.py',str(config)]),patch.dict(os.environ,{'PYTHONPATH':str(root)}):
                    if current=='A_control':ns['main']()
                    else:reject(ns['main'])
                assert (out/'ray_logs/worker-fixture.err').read_text()=='actor detail'
        assert calls==['init','register','train','shutdown']*2
        assert seeds==[26092810]*2 and samples[0]==samples[1] and len(set(owned))==2


def main():
    with patch.dict(sys.modules),contextlib.redirect_stdout(io.StringIO()):
        cards=match_tests();notebook_tests(cards);launcher_tests()
    assert not any(n in sys.modules for n in ('torch','ray','ASRCAISim1'))
    print('PASS: actual wheel MatchMaker 160 cards/past weights/paired placements/specs/RNG; real config invariance; 4-cell fixture and record verifiers; incomplete duration/card/placement/failure/budget/bad weight rejection; actual launcher initializer/seeds/isolated clusters/failure logs; no real torch/Ray/ASRC.')


if __name__=='__main__':main()
