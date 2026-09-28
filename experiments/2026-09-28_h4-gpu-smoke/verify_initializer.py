"""Rayを起動せず、別Pythonプロセスで環境登録順序と学習失敗時ログ回収を検証。"""
import ast
import collections
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import types
from unittest.mock import patch
import yaml
from build_notebook import HERE, SEED_SOURCE, INITIALIZER_PATCH


def constructor_case(mode):
    source=(HERE/'recovered/gpu_h4_smoke_20260928T075428Z_f0d6d1/payload'/SEED_SOURCE).read_text()
    if mode.startswith('fixed'):
        assert source.count(INITIALIZER_PATCH[0])==1
        source=source.replace(*INITIALIZER_PATCH)
    cls=next(n for n in ast.parse(source).body if isinstance(n,ast.ClassDef) and n.name=='Environment')
    init=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
    calls=[];registered=set()
    def initializer():
        calls.append('register')
        if mode=='fixed-error':raise ValueError('registration failed')
        registered.add('FrozenH4Agent')
    class Gym:
        def __init__(self,context):calls.append('gym')
        def getManagerConfig(self):return lambda:{}
        def getFactoryModelConfig(self):return lambda:{}
        def reset(self):
            calls.append('policy_reset')
            if 'FrozenH4Agent' not in registered and mode!='fixed-none':
                raise RuntimeError('FrozenH4Agent not registered in this process')
    ns=dict(os=os,collections=collections,copy=copy,BaseEnvironment=object,GymManager=Gym,
            wrapEnvForTwoTeamCombatMatchMaking=lambda cls:cls)
    wrapper=ast.ClassDef(name='Environment',bases=[ast.Name(id='BaseEnvironment',ctx=ast.Load())],
                        keywords=[],body=[init],decorator_list=[])
    exec(compile(ast.fix_missing_locations(ast.Module(body=[wrapper],type_ignores=[])),'real_environment_init','exec'),ns)
    # Factory利用箇所だけスタブ。実C++登録/対戦の保証ではない。
    ns['Environment']._policySetup=lambda self:Gym({}).reset()
    args=dict(teams=['Blue','Red'],policy_config={},env_config=dict(config=[],additionalInitializer=initializer))
    if mode=='fixed-none':args['env_config'].pop('additionalInitializer')
    if mode=='old-preflight':initializer()
    try:ns['Environment'](args)
    except RuntimeError:
        assert mode=='old-actor' and 'register' not in calls
    except ValueError:
        assert mode=='fixed-error' and calls==['register']
    else:
        assert mode in ('old-preflight','fixed-learner','fixed-worker','fixed-none')
        if mode!='fixed-none':assert calls==['register','gym','gym','policy_reset']


def launcher_case():
    tree=ast.parse((HERE/'launch_training.py').read_text())
    funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef)]
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);raydir=root/'owned_ray';logs=raydir/'session_latest/logs';logs.mkdir(parents=True)
        config=root/'training_config.yaml';config.write_text(yaml.safe_dump(dict(match_maker_args={},env_args=dict(env_config={}))))
        calls=[]
        def initialize(**kw):
            assert kw['address']=='local' and kw['num_gpus']==1
            calls.append('ray_init')
        def shutdown():
            calls.append('shutdown')
            (logs/'worker-fixture.err').write_text('C++ initialization detail\n')
            (logs/'worker-fixture.out').write_text('actor stdout\n')
        def train(args):
            assert callable(args['env_args']['env_config']['additionalInitializer'])
            calls.append('train');raise RuntimeError('actor initialization failed')
        ray=types.SimpleNamespace(init=initialize,shutdown=shutdown,cluster_resources=lambda:dict(GPU=1),
            _private=types.SimpleNamespace(services=types.SimpleNamespace(get_node_ip_address=lambda:'127.0.0.1')))
        ns=dict(json=json,os=os,Path=Path,sys=sys,shutil=shutil,yaml=yaml,ray=ray,
            tempfile=types.SimpleNamespace(mkdtemp=lambda **kw:str(raydir)),
            torch=types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda:True)),custom_classes={},train_main=train)
        exec(compile(ast.Module(body=funcs,type_ignores=[]),'real_launcher','exec'),ns)
        with patch.object(sys,'argv',['launch_training.py',str(config)]),patch.dict(os.environ,{'PYTHONPATH':str(root)}):
            try:ns['main']()
            except RuntimeError as exc:assert str(exc)=='actor initialization failed'
            else:raise AssertionError('failure swallowed')
        assert calls==['ray_init','train','shutdown']
        assert (root/'ray_logs/worker-fixture.err').read_bytes()==(logs/'worker-fixture.err').read_bytes()
        assert (root/'ray_logs/worker-fixture.out').exists()


def main():
    for case in ('old-preflight','old-actor','fixed-learner','fixed-worker','fixed-none','fixed-error'):
        subprocess.run([sys.executable,str(Path(__file__).resolve()),'--case',case],check=True,timeout=20)
    launcher_case()
    print('PASS: six isolated Python constructor cases; old actor registration failure; initializer before Gym/reset; initializer failure propagation; actual launcher failure preserves actor logs and shuts down Ray stub.')


if __name__=='__main__':
    if len(sys.argv)>1:constructor_case(sys.argv[2])
    else:main()
