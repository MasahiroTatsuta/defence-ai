"""配布step_fowardのタイムアウト隠蔽と、新wrapperの保存/停止を軽量再現。"""
import ast
import contextlib
import io
import json
import os
from pathlib import Path
import random
import sys
import tempfile
import types
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.append(str(ROOT/'experiments/2026-09-26_evasion-confirmation/recovered/evasion_confirm_20260926T120911Z_cc2803/helpers'))
from action_timing import ActionTiming
import compare_validate


class FixtureTimeout(Exception):pass


def run():
    source=ast.parse((ROOT/'src/fight.py').read_text())
    node=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='step_foward')
    ns={'TimeoutError':FixtureTimeout}
    exec(compile(ast.Module(body=[node],type_ignores=[]),'fight.py','exec'),ns)
    forward=ns['step_foward'];samples=[]
    space=types.SimpleNamespace(sample=lambda:samples.append(True) or 'random fallback')
    args=(None,)*6+(space,{},None,{},'Blue')
    def slow(*a):raise FixtureTimeout('fixture first action exceeded limit')
    with contextlib.redirect_stdout(io.StringIO()):assert forward(slow,args,3.0)=='random fallback'
    samples.clear();timer=ActionTiming(slow,FixtureTimeout)
    try:forward(timer,args,3.0)
    except RuntimeError as exc:assert isinstance(exc.__cause__,FixtureTimeout)
    else:raise AssertionError('timeout was accepted')
    assert not samples and len(timer.failures)==1
    f=timer.failures[0];assert f['team']=='Blue' and f['team_call']==1 and f['timeout'] and f['time_limit_seconds']==3.0
    assert 'slow' in f['traceback'] and 'FixtureTimeout' in f['traceback']
    assert len(timer.wall['Blue'])==len(timer.cpu['Blue'])==1
    action={'unchanged':1};good=ActionTiming(lambda a,t:action,FixtureTimeout)
    rng=random.getstate();assert forward(good,args,3.0) is action and random.getstate()==rng and good.failures==[]
    def other(*a):raise ValueError('fixture ordinary failure')
    bad=ActionTiming(other,FixtureTimeout)
    try:forward(bad,args,3.0)
    except ValueError:pass
    else:raise AssertionError('ordinary exception lost')
    assert not bad.failures[0]['timeout']
    # 実wrapper.mainをスタブ依存で実行し、Fight側が例外を捕捉して戻っても完走にしない。
    fight=types.ModuleType('src.fight');fight.TimeoutError=FixtureTimeout
    fight.Fight=type('Fight',(),{'__init__':lambda self,config:None});fight.wrap_get_action_from_obs=slow
    original_init=fight.Fight.__init__;src=types.ModuleType('src');src.fight=fight
    torch=types.ModuleType('torch')
    for n in ('set_num_threads','use_deterministic_algorithms','manual_seed'):setattr(torch,n,lambda *a:None)
    torch.get_rng_state=lambda:[];torch.are_deterministic_algorithms_enabled=lambda:True
    asrc=types.ModuleType('ASRCAISim1');core=types.ModuleType('ASRCAISim1.core');core.Fighter=object;core.Missile=object;asrc.core=core
    closed=[]
    class Recorder:
        seconds=0
        def __init__(self,*a):pass
        def close(self,completed):closed.append(('trace',completed))
    class Runtime:
        def __init__(self,*a):pass
        def close(self,completed):closed.append(('decision',completed))
    def evaluate(*a,**kw):
        try:forward(fight.wrap_get_action_from_obs,args,3.0)
        except RuntimeError:return {}  # Fight.runの既存エラー処理を模す
        raise AssertionError('unexpected success')
    with tempfile.TemporaryDirectory() as d,patch.dict(sys.modules,{'torch':torch,'src':src,'src.fight':fight,'ASRCAISim1':asrc,'ASRCAISim1.core':core}),\
         patch.object(compare_validate,'Recorder',Recorder),patch('experiment_runtime.Runtime',Runtime),\
         patch('experiment_runtime.install',return_value={}),patch.object(compare_validate.runpy,'run_path',evaluate),\
         patch.object(os,'sched_getaffinity',return_value={0,1,2,3},create=True),patch.object(os,'sched_setaffinity',create=True),\
         patch.dict(os.environ,{'PYTHONHASHSEED':'26092604'}),patch.object(sys,'argv',['wrapper',d,'26092604','A']):
        try:compare_validate.main()
        except RuntimeError as exc:assert 'Action evaluation failed' in str(exc)
        else:raise AssertionError('failed run marked complete')
        metrics=json.loads((Path(d)/'metrics.json').read_text())
        assert metrics['action_failures'][0]['timeout'] and metrics['includes_first_model_load']
        assert len(metrics['team_action_seconds']['Blue'])==len(metrics['team_action_cpu_seconds']['Blue'])==1
    assert closed==[('trace',False),('decision',False)] and not samples
    assert fight.Fight.__init__ is original_init and fight.wrap_get_action_from_obs is slow
    assert not any(m in sys.modules for m in ('torch','ray','ASRCAISim1'))
    print('PASS: old fallback reproduced; timeout remains failure, original traceback/CPU timings saved; real wrapper finally marks incomplete; no real simulator/torch/Ray.')


if __name__=='__main__':run()
