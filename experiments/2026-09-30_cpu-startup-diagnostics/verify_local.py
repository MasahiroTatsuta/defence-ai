"""標準ライブラリのみ。実対戦/実torch速度の検証ではない。"""
import contextlib
import copy
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time
import types
from unittest.mock import patch

from build_notebook import build, ROOT, HERE, ARCHIVE, RUN_ID, read, digest
sys.path.append(str(ARCHIVE/'helpers'))
import artifacts
from trace_io import save
import first_action_probe as probe


def execute(code, ns):
    with contextlib.redirect_stdout(io.StringIO()): exec(code,ns)


def reject(fn):
    try: fn()
    except (AssertionError,RuntimeError,TimeoutError): return
    raise AssertionError('invalid case accepted')


def timing_test():
    policy=types.SimpleNamespace(model=None,model_weight='fixed')
    calls=[]
    def action(args,limit):
        calls.append((args[-1],limit));policy.model='loaded';return {f'Blue_0_{i}':[1,2,3] for i in range(1,5)}
    timer=probe.FirstActionTiming(action,TimeoutError,'Blue')
    args=({'own':policy,'other':object()},'Blue')
    with patch.object(probe.tracemalloc,'is_tracing',lambda:True):
        try: timer(args,3.0)
        except probe.FirstActionDone: pass
        else: raise AssertionError('probe did not stop immediately after own action')
        assert timer.model_unloaded and timer.actions and len(timer.wall['Blue'])==1
        reject(lambda:timer(args,3.0))  # warm model cannot be measured as a cold action
        assert len(calls)==1
        policy.model=None
        def timeout(args,limit):raise TimeoutError('fixture')
        timer=probe.FirstActionTiming(timeout,TimeoutError,'Blue')
        reject(lambda:timer(args,3.0))
        assert timer.actions is None and timer.failures[0]['timeout'] and timer.failures[0]['team_call']==1
        assert len(timer.wall['Blue'])==1


def probe_main_test(tmp):
    # main()の制御経路も代用環境で実行。実torch/ASRC/Rayをimportしない。
    from trace_io import native
    for mode,timeout in [('original',False),('eager_dependency',False),('original',True)]:
        dest=tmp/f'probe_{mode}_{timeout}';dest.mkdir()
        policy=types.SimpleNamespace(model=None,model_weight='fixed')
        module=types.ModuleType('src.fight')
        class Fight:
            def __init__(self,config):
                self.env=types.SimpleNamespace(reset=lambda:None,manager=None)
                self.matchInfo={}
        module.Fight=Fight;module.TimeoutError=TimeoutError
        def action(args,limit):
            assert limit==3.0 and args[-1]=='Blue' and policy.model is None
            policy.model='loaded'
            if timeout:raise TimeoutError('fixture cold timeout')
            return {f'Blue_0_{i}':[1] for i in range(1,5)}
        module.wrap_get_action_from_obs=action
        src=types.ModuleType('src');src.fight=module
        numpy=types.ModuleType('numpy');numpy.random=types.SimpleNamespace(seed=lambda _:None,get_state=lambda:[])
        torch=types.ModuleType('torch')
        torch.set_num_threads=lambda _:None;torch.use_deterministic_algorithms=lambda _:None
        torch.manual_seed=lambda _:None;torch.get_rng_state=lambda:[]
        core=types.ModuleType('ASRCAISim1.core');core.Fighter=object;core.Missile=object
        class Recorder:
            def __init__(self,*args):self.frames=0
            def reset(self,*args):self.frames+=1
            def close(self,completed):assert self.frames==1 and not completed
        runtime=types.ModuleType('experiment_runtime')
        runtime.Runtime=lambda *a:types.SimpleNamespace(close=lambda completed:None)
        def install(_):
            if mode=='eager_dependency':
                sys.modules['torch.fx.experimental.symbolic_shapes']=types.ModuleType('symbolic_shapes')
                sys.modules['sympy']=types.ModuleType('sympy')
        runtime.install=install
        def validation(*args,**kw):
            f=module.Fight({});f.env.reset()
            try:module.wrap_get_action_from_obs(({'own':policy},'Blue'),3.0)
            except Exception:
                if not timeout:raise
        substitutes={'src':src,'src.fight':module,'numpy':numpy,'torch':torch,
            'ASRCAISim1':types.ModuleType('ASRCAISim1'),'ASRCAISim1.core':core,'experiment_runtime':runtime}
        argv=['probe',str(dest),'42',mode,'--color','Blue']
        with patch.dict(sys.modules,substitutes),patch.object(sys,'argv',argv),patch.object(sys,'version_info',(3,10)), \
             patch.dict(probe.os.environ,{'PYTHONHASHSEED':'42','CUDA_VISIBLE_DEVICES':''}), \
             patch.object(probe.os,'sched_setaffinity',lambda *a:None,create=True), \
             patch.object(probe.os,'sched_getaffinity',lambda _:set(range(4)),create=True), \
             patch.object(probe,'Recorder',Recorder),patch.object(probe.runpy,'run_path',validation), \
             patch.object(probe.tracemalloc,'is_tracing',lambda:True), \
             patch.object(probe.resource,'getrusage',lambda _:types.SimpleNamespace(ru_maxrss=1024)):
            probe.main()
        row=read(dest/'first_action.json')
        assert row['status']==('first_action_timeout' if timeout else 'first_action_completed')
        assert row['model_unloaded_before_action'] and row['full_match'] is False
        assert row['modules_after_agent_import']['torch.fx.experimental.symbolic_shapes']==(mode=='eager_dependency')


def notebook_test(tmp,codes,spec,diag):
    inputs=tmp/'inputs';bundle=inputs/'preparation';bundle.mkdir(parents=True)
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3/submission_runtime_bundle'
    for name in ('payload','helpers','bundle_manifest.json'):(bundle/name).symlink_to(prep/name)
    (bundle/'learner50_20260923_candidate.zip').symlink_to(ROOT/'submissions/learner50_20260923_candidate.zip')
    (bundle/'runtime.tar.gz').write_bytes(b'fixture: actual restoration is stubbed')
    # 実際の2つのOutputだけで重みを発見できるか。新Dataset/旧defence-ai8は与えない。
    previous=inputs/RUN_ID;previous.mkdir()
    for name in ('payload','bundle_manifest.json'):(previous/name).symlink_to(ARCHIVE/name)
    inventory=read(HERE/'recovery_inventory.json')
    for name,item in inventory.items():
        if name.startswith('weights_input/'):
            path=previous/name;path.parent.mkdir(exist_ok=True,parents=True);path.symlink_to(ROOT/item['stored'])
    work=tmp/'work';work.mkdir()
    first=codes[0].replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("'/kaggle/input'",repr(str(inputs)))
    runtime=types.ModuleType('runtime');runtime.save=save;runtime.run=lambda *a,**kw:None
    with patch.object(artifacts,'probe_offline',lambda:{'fixture':True}),patch.dict(sys.modules,{'runtime':runtime}):
        ns={};execute(first,ns)
    assert ns['BUNDLE']==bundle and ns['state']['weight_input']['kind']=='directory'
    assert ns['DIAG_SPEC']==diag and ns['state']['planned_matches']==0
    calls=[];fault=None
    def fake(cmd,logfile,**kw):
        logfile.write_text('fixture only\n')
        if cmd[1].endswith('restore_runtime.py') or cmd[1:3]==['-m','pip']:return .1
        if cmd[1].endswith('check_runtime.py'):shutil.copyfile(ARCHIVE/'environment.json',cmd[2]);return .1
        dest=Path(cmd[2]);weight,color,seed,repeat,mode=dest.name.split('_',4)
        assert cmd[cmd.index('--time-out')+1]=='3.0' and cmd[cmd.index('--memory-limit')+1]=='7.5'
        assert kw['env']['PYTHONHASHSEED']==seed and kw['env']['CUDA_VISIBLE_DEVICES']==''
        assert kw['timeout']==180 and kw['deadline']==ns['DEADLINE']
        assert digest((ns['REPO']/'SubmissionAgent/model.pth').read_bytes())==spec['weight_manifest']['candidates'][weight]['sha256']
        calls.append([weight,color,int(seed),int(repeat),mode])
        source=ARCHIVE/'matches'/f'evaluation_BenchMark_{seed}_{color}_{weight}'
        shutil.copyfile(source/'rng_initial.json',dest/'rng_initial.json')
        trace=read(source/'trace_manifest.json');trace.update(steps=0,frames=1,completed=False);save(dest/'trace_manifest.json',trace)
        actions=copy.deepcopy(diag['reference'][f'{weight}_{color}_{seed}']['actions']) or {'Blue_0_1':[1]}
        timeout=(seed=='26092915' and mode=='original') or fault=='candidate_timeout'
        row=dict(status='first_action_timeout' if timeout else 'first_action_completed',model_unloaded_before_action=True,
            full_match=False,mode=mode,seed=int(seed),color=color,cpu_affinity=[0,1,2,3],peak_rss_bytes=1000000,
            team_action_seconds={color:[3.11 if timeout else 1.5]},action_failures=[{'timeout':True}] if timeout else [],
            agent_install_seconds=.5,actions=None if timeout else actions)
        if fault=='action_mismatch':row['actions']={'changed':True}
        if fault=='warm_model':row['model_unloaded_before_action']=False
        if fault=='rng':(dest/'rng_initial.json').write_text('{}')
        if fault=='helper':(ns['HELPERS']/'first_action_probe.py').write_text('changed')
        if fault=='unexpected_error':raise RuntimeError('fixture unexpected failure')
        save(dest/'first_action.json',row)
        return .1
    ns['run']=fake;execute(codes[1],ns);execute(codes[2],ns);execute(codes[3],ns)
    assert calls==diag['schedule'] and len(calls)==28 and len(ns['state']['trials'])==28
    assert ns['state']['status']=='startup_diagnostics_complete_pending_recovery'
    report=read(ns['OUT']/'startup_analysis.json')
    assert report['modes']['original']['timeouts']==2 and report['modes']['eager_dependency']['timeouts']==0
    assert report['full_matches']==0 and report['auto_adopt'] is False and ns['state']['matches']==[]
    helper=ns['HELPERS']/'first_action_probe.py';good=helper.read_bytes()
    for fault in ('action_mismatch','warm_model','rng','helper','unexpected_error','budget','candidate_timeout'):
        ns['OUT']=tmp/fault;ns['OUT'].mkdir();ns['state']={'status':'ready_to_evaluate'}
        ns['DEADLINE']=time.monotonic()+(1 if fault=='budget' else 3600)
        if fault=='candidate_timeout':
            execute(codes[3],ns)
            assert read(ns['OUT']/'startup_analysis.json')['modes']['eager_dependency']['timeouts']==14
        else:
            reject(lambda:execute(codes[3],ns))
            assert ns['state']['status']=='failed' and not ns['state']['trials']
        helper.write_bytes(good)


def main():
    codes,spec,diag=build();timing_test()
    with tempfile.TemporaryDirectory() as directory:
        tmp=Path(directory);probe_main_test(tmp);notebook_test(tmp,codes,spec,diag)
    assert not any(n in sys.modules for n in ('torch','ray','tensorflow','ASRCAISim1'))
    md=(ROOT/'kaggle_nb/notebooks/cpu_startup_diagnostics_cells.md').read_text()
    assert all('\n'+c.rstrip()+'\n```' in md for c in codes)
    print('PASS: actual probe control flow with stubs; cold model gate; timeout retention; real two-Output input layout; four cells / 28 trials; action/RNG/helper/budget/error rejection; no torch/Ray/ASRC loaded')


if __name__=='__main__':main()
