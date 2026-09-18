"""Rayとシミュレータは起動せず、設定・同梱物・Notebook処理・監視・判定を検査。"""
import ast
import base64
import csv
import hashlib
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import types
import zipfile

import numpy as np
import psutil
import yaml

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from smoke_config import make_config
from runtime import run
base=yaml.safe_load((ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample/R8_contest_open_sample_S_phase2.yaml').read_text())
original=json.dumps(base,sort_keys=True)
config=make_config(base,'/tmp/smoke_test_result')
assert json.dumps(base,sort_keys=True)==original
args=config['train_args']['Learner']
assert args['epochs']==2 and args['num_gpus']==1 and args['time_limit']==1800
assert args['worker']['num_parallel']==2 and args['num_batchers']==1
assert args['policy_to_imitate']==[] and config['policy_config']['Learner']['initial_weight'] is None
# 固定CPU要求: MatchMaker .25 + Learner .5 + replay .25 + batcher .25 + workers 1 = 2.25。
assert 0.25+0.5+0.25+args['num_batchers']*0.25+args['worker']['num_parallel']*args['worker_options']['num_cpus'] < 4
nb=json.loads((ROOT/'kaggle_nb/notebooks/gpu_training_smoke.ipynb').read_text())
codes=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
for i,c in enumerate(codes):compile(c,f'cell{i+1}','exec')
constants={}
for node in ast.parse(codes[1]).body:
    if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ('ARCHIVE_B64','SOURCE_HASHES','WHEEL_HASHES'):
        constants[node.targets[0].id]=ast.literal_eval(node.value)
with zipfile.ZipFile(io.BytesIO(base64.b64decode(constants['ARCHIVE_B64']))) as z:
    assert set(z.namelist())==set(constants['SOURCE_HASHES'])
    for name,digest in constants['SOURCE_HASHES'].items():
        data=z.read(name)
        assert hashlib.sha256(data).hexdigest()==digest
        if name.endswith('.py'):compile(data,name,'exec')
    assert b'factoryConfigReplacer' in z.read('sample/handyrl/envs/ASRC/ASRCAISim1.py')
    assert b'ray[default,tune,rllib]==2.46.0' in z.read('requirements.txt')

with tempfile.TemporaryDirectory() as temp:
    tmp=Path(temp)
    input_fixture=tmp/'input'
    input_fixture.mkdir()
    # 外部実体へのディレクトリリンクと別名をNotebook処理でも検証する。
    (input_fixture/'dataset').symlink_to(ROOT/'dist',target_is_directory=True)
    (input_fixture/'dataset_alias').symlink_to(ROOT/'dist',target_is_directory=True)
    # セル2〜4を実行。インストール/GPU/学習プロセスだけfixtureとする。
    calls=[]
    def fake_run(command,logfile,**kwargs):
        calls.append(command)
        logfile.write_text('fixture output\n')
        if 'environment_check.py' in str(command):
            (scope['OUT']/'environment_check.json').write_text(json.dumps(dict(status='passed')))
        if 'prepare_training.py' in str(command):
            (scope['OUT']/'smoke_config.yaml').write_text(yaml.safe_dump(make_config(base,scope['OUT']/'training')))
        if 'verify_checkpoint.py' in str(command):
            assert kwargs['env']['CUDA_VISIBLE_DEVICES']==''
            (scope['OUT']/'checkpoint_check.json').write_text(json.dumps(dict(status='passed',epoch=2)))
        return 0.01
    scope=dict(fake_run=fake_run,REPO=ROOT,SMOKE_STARTED=time.monotonic(),SMOKE_DEADLINE=time.monotonic()+7200,time=time)
    code=codes[1].replace("Path('/kaggle/working')",f'Path({str(tmp)!r})')
    code=code.replace("Path('/kaggle/input')",f'Path({str(input_fixture)!r})')
    code=code.replace('from runtime import run, save','from runtime import save\nrun = fake_run')
    exec(compile(code,'cell2','exec'),scope)
    exec(compile(codes[2],'cell3','exec'),scope)
    exec(compile(codes[3],'cell4','exec'),scope)
    assert json.loads((scope['OUT']/'summary.json').read_text())['status']=='passed'
    assert len(calls)==7
    scan=json.loads((scope['OUT']/'distribution_scan.json').read_text())
    assert Path(scan['selected'])==(ROOT/'dist/linux').resolve()
    assert (scope['overlay']/'constraints.txt').read_text().splitlines()[0]=='numpy==1.26.4'
    assert yaml.safe_load((scope['OUT']/'smoke_config.yaml').read_text())['train_args']['Learner']['epochs']==2
    # 学習異常時は成功にせず保存する。
    def failing(*args,**kwargs):raise RuntimeError('fixture training failure')
    scope['run']=failing;scope['state']['status']='ready_to_train'
    try:exec(compile(codes[3],'cell4','exec'),scope)
    except RuntimeError:pass
    else:raise AssertionError('Failure was ignored')
    assert json.loads((scope['OUT']/'summary.json').read_text())['status']=='failed'

    # process groupを分けた孫も捕捉して停止する。
    pidfile=tmp/'detached.pid'
    parent=f"import subprocess,sys,time,pathlib;p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'],start_new_session=True);pathlib.Path({str(pidfile)!r}).write_text(str(p.pid));time.sleep(60)"
    try:run([sys.executable,'-c',parent],tmp/'timeout.log',timeout=1.5,deadline=time.monotonic()+60)
    except TimeoutError:pass
    else:raise AssertionError('No timeout')
    pid=int(pidfile.read_text())
    assert not psutil.pid_exists(pid) or psutil.Process(pid).status()==psutil.STATUS_ZOMBIE

    # 判定ロジックの異常値検査。torchとイベント読込みはスタブ（実checkpoint読込みではない）。
    class Tensor(np.ndarray):pass
    tensor=np.asarray([1.0,2.0]).view(Tensor)
    values={'weight':tensor,'updates':[2.0],'loss':[0.2]}
    class Accumulator:
        def __init__(self,*a,**k):pass
        def Reload(self):pass
        def Tags(self):return {'scalars':['trainer/num_updates','trainer/loss/total']}
        def Scalars(self,tag):return [types.SimpleNamespace(value=x) for x in values['updates' if tag=='trainer/num_updates' else 'loss']]
    torch=types.SimpleNamespace(Tensor=Tensor,isfinite=np.isfinite,load=lambda *a,**k:{'weight':values['weight']})
    ns=dict(csv=csv,hashlib=hashlib,json=json,math=math,re=re,torch=torch,EventAccumulator=Accumulator)
    tree=ast.parse((HERE/'verify_checkpoint.py').read_text())
    funcs=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)],type_ignores=[])
    exec(compile(funcs,'checkpoint-functions','exec'),ns)
    out=tmp/'check'
    checkpoint=out/'training/one/policies/checkpoints/Learner-1.pth'
    checkpoint.parent.mkdir(parents=True);checkpoint.write_bytes(b'fixture')
    (out/'training/one/logs/Learner').mkdir(parents=True)
    matches=out/'training/one/matches/matches.csv';matches.parent.mkdir(parents=True)
    matches.write_text('Episode,Winner\n1,Blue\n')
    assert ns['verify'](out)['status']=='passed'
    assert not ns['verify'](out)['reached_target']
    for key,bad in (('updates',[0.0]),('loss',[float('nan')]),('weight',np.asarray([float('nan')]).view(Tensor))):
        old=values[key];values[key]=bad
        try:ns['verify'](out)
        except RuntimeError:pass
        else:raise AssertionError(key)
        values[key]=old
    (out/'training.log').write_text('Traceback (most recent call last)')
    try:ns['verify'](out)
    except RuntimeError:pass
    else:raise AssertionError('Training traceback ignored')
print('PASS: payload hashes/compile, bounded config, full cells 2-4 with fixtures, failure summaries, detached descendant timeout, checkpoint acceptance rules.')
print('NOT RUN: Ray, simulator, CUDA, real torch checkpoint loading (Kaggle-only).')
