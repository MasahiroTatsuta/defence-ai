"""実torch/Ray/ASRCなし。数値判定・実スレッド伝播・子プロセス停止・Notebook fixture。"""
import ast
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import queue
import shutil
import sys
import tempfile
import threading
import time
import types
from unittest.mock import patch
import zipfile
import numpy as np
import yaml
from build_notebook import HERE,ROOT,OLD,build
from patch_training import patch as patch_train
BASE=OLD/'recovered/gpu_h4_compare_20260928T115539Z_e085a7/payload'
SMOKE=ROOT/'experiments/2026-09-28_h4-gpu-smoke/recovered/gpu_h4_smoke_20260928T081439Z_529746'

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

def reject(fn,*args):
    try:fn(*args)
    except (AssertionError,ValueError,RuntimeError,FileNotFoundError,TimeoutError):return
    raise AssertionError('invalid fixture accepted')

class Tensor(np.ndarray):
    @property
    def device(self):return 'cpu'
    def detach(self):return self
    def cpu(self):return self
    def to(self,*a,**kw):return self
    def clone(self):return self.copy()
    def all(self,*a,**kw):return tensor(np.asarray(self).all(*a,**kw))
    def any(self,*a,dim=None,**kw):return tensor(np.asarray(self).any(*a,axis=dim,**kw))

def tensor(v):return np.asarray(v).view(Tensor)

def numeric_tests():
    fake=types.ModuleType('torch');fake.Tensor=Tensor;fake.inf=np.inf
    fake.isfinite=lambda x:tensor(np.isfinite(x));fake.isnan=lambda x:tensor(np.isnan(x))
    fake.stack=lambda v:tensor(np.stack(v));fake.where=lambda c,a,b:tensor(np.where(c,a,b))
    fake.save=lambda v,p:Path(p).write_bytes(b'fixture snapshot')
    with patch.dict(sys.modules,{'torch':fake}),tempfile.TemporaryDirectory() as td:
        n=load('numeric_diagnostics',HERE/'numeric_diagnostics.py')
        assert not n.inspect_tensors({'p':tensor([0.,-np.inf])},True)
        assert n.inspect_tensors(tensor([np.nan])) and n.inspect_tensors(tensor([np.inf]),True)
        assert n.inspect_tensors({'param_groups':[{'lr':float('nan')}]})[0]['path']=='/param_groups/0/lr'
        with patch.dict(os.environ,{'H4_DIAGNOSTIC_DIR':td}):
            t=types.SimpleNamespace(steps=17,update_queue=queue.Queue(),update_count=0,
                model=types.SimpleNamespace(state_dict=lambda:{'w':tensor([1.])},named_parameters=lambda:[]),
                optimizer=types.SimpleNamespace(state_dict=lambda:{}))
            t.diagnostic=n.DiagnosticMonitor(t)
        n.ACTIVE.monitor=t.diagnostic
        n.check_logits(tensor([[0.,-np.inf]]),None)
        reject(n.check_logits,tensor([[0.,0.]]),tensor([[0.,0.]]))
        assert t.diagnostic.stage=='distribution/no_finite_choice'
        n.ACTIVE.monitor=None
        # 実際の修正Trainer.update/runとLearner.isRunningをAST抽出して動かす。
        tree=ast.parse(patch_train((BASE/'sample/handyrl/train.py').read_text()))
        classes={c.name:c for c in tree.body if isinstance(c,ast.ClassDef)}
        ns=dict(checked_update=n.checked_update,run_guarded=n.run_guarded,raise_if_failed=n.raise_if_failed)
        for cname,names in [('Trainer',('update','run')),('Learner',('isRunning',))]:
            cls=ast.ClassDef(name=cname,bases=[],keywords=[],body=[m for m in classes[cname].body if isinstance(m,ast.FunctionDef) and m.name in names],decorator_list=[])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[])),'patched_functions','exec'),ns)
        trainer=ns['Trainer']();trainer.__dict__.update(t.__dict__)
        trigger=threading.Event()
        def bad():trigger.wait();trainer.diagnostic.stage='fixture_stage';raise ValueError('injected trainer error')
        trainer._run_unchecked=bad
        worker=threading.Thread(target=trainer.run);worker.start()
        errors=[]
        def wait_update():
            try:trainer.update()
            except RuntimeError as e:errors.append(str(e))
        waiter=threading.Thread(target=wait_update);waiter.start();trigger.set();worker.join(3);waiter.join(3)
        assert not worker.is_alive() and not waiter.is_alive() and 'injected trainer error' in errors[0]
        learner=ns['Learner']();learner.trainer=trainer;reject(learner.isRunning)
        failure=json.loads((Path(td)/'failure.json').read_text());assert failure['status']=='failed' and failure['snapshot_saved']
        trainer.diagnostic.failure=None;trainer.update_queue.put(('model',19));assert trainer.update()==('model',19)
        # 保存に失敗しても親への通知を失わない。
        fake.save=lambda *a:(_ for _ in ()).throw(OSError('fixture disk failure'))
        n.run_guarded(trainer,bad);assert not trainer.diagnostic.failure['snapshot_saved'];reject(trainer.update)


def host_tests():
    runtime=load('runtime',HERE/'runtime.py')
    with tempfile.TemporaryDirectory() as td,tempfile.TemporaryDirectory(prefix='h4_gpu_ray_',dir='/tmp') as rt:
        out=Path(td);logs=Path(rt)/'session_latest/logs';logs.mkdir(parents=True)
        (logs/'worker-fixture.err').write_text('actor stderr survives SIGTERM')
        (out/'ray_runtime.json').write_text(json.dumps(dict(ray_tmp=rt)))
        child=out/'child.py';child.write_text("import json,time\nfrom pathlib import Path\np=Path('numeric_diagnostics');p.mkdir()\n(p/'failure.json').write_text(json.dumps(dict(status='failed',stage='fixture',reason='injected')))\ntime.sleep(60)\n")
        start=time.monotonic()
        try:runtime.run([sys.executable,str(child)],out/'training.log',timeout=10,deadline=time.monotonic()+45,cwd=out)
        except RuntimeError as exc:assert '数値診断で停止' in str(exc)
        else:raise AssertionError('host ignored failure')
        assert time.monotonic()-start<10 and (out/'ray_logs/worker-fixture.err').read_text()=='actor stderr survives SIGTERM'
        (out/'numeric_diagnostics/failure.json').unlink()
        try:runtime.run([sys.executable,'-c','import time;time.sleep(60)'],out/'training.log',timeout=.2,deadline=time.monotonic()+45,cwd=out)
        except TimeoutError:pass
        else:raise AssertionError('timeout ignored')
        assert (out/'ray_logs/worker-fixture.err').exists()


def notebook_tests():
    nb=build();codes=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);source=root/'input'/SMOKE.name;shutil.copytree(SMOKE,source)
        (root/'input/alias').symlink_to(source);(root/'input/dist').symlink_to(ROOT/'dist')
        with zipfile.ZipFile(ROOT/'submissions/learner50_20260923_candidate.zip') as z:(source/'Learner-50.pth').write_bytes(z.read('model.pth'))
        load('runtime',HERE/'runtime.py')
        first=codes[0].replace("Path('/kaggle/working')",f'Path({str(root)!r})').replace("'/kaggle/input'",repr(str(root/'input')))
        ns={}
        with patch('subprocess.run'):exec(first,ns)
        assert ns['SMOKE_DEADLINE']-ns['SMOKE_STARTED']==19800
        for name,digest in ns['SOURCE_HASHES'].items():assert hashlib.sha256((ns['PAYLOAD']/name).read_bytes()).hexdigest()==digest
        h4=types.ModuleType('H4');h4.getUserAgentModelConfig=lambda:json.loads((BASE/'module/H4/config.json').read_text());sys.modules['H4']=h4
        load('prepare_training',ns['PAYLOAD']/'helpers/prepare_training.py');load('prepare_pair',OLD/'prepare_pair.py')
        prepare=load('prepare_diagnostic',HERE/'prepare_diagnostic.py');calls=[]
        def run(cmd,log,**kw):
            name=Path(cmd[1] if cmd[1]!='-u' else cmd[2]).name;calls.append(name);log.write_text('fixture')
            if name=='prepare_diagnostic.py':
                with patch.object(Path,'cwd',return_value=ns['REPO']):prepare.main(ns['OUT'])
                c=yaml.safe_load((ns['OUT']/'B_h4/training_config.yaml').read_text())
                previous=yaml.safe_load((OLD/'recovered/gpu_h4_compare_20260928T115539Z_e085a7/B_h4/training_config.yaml').read_text())
                for key in ('save_dir',):c[key]=previous[key]
                c['policy_config']['Learner']['initial_weight']=previous['policy_config']['Learner']['initial_weight']
                assert c['train_args']['Learner'].pop('diagnostic_max_updates')==20000
                assert c['train_args']['Learner']['time_limit']==14400;c['train_args']['Learner']['time_limit']=10800
                assert c==previous
            if name=='selftest_gpu.py':
                p=ns['OUT']/'selftest';p.mkdir();(p/'selftest.json').write_text('{"status":"passed"}')
            if name=='preflight_compare.py':
                assert kw['env']['CUDA_VISIBLE_DEVICES']==''
                (ns['OUT']/'B_h4'/f'preflight_{cmd[-1]}.json').write_text('{"status":"passed"}')
            if name=='launch_diagnostic.py':assert Path(cmd[-1]).parent.name=='B_h4' and kw['timeout']==15600
            if name=='verify_diagnostic.py':
                assert kw['env']['CUDA_VISIBLE_DEVICES']==''
                (ns['OUT']/'B_h4/diagnostic_check.json').write_text('{"status":"completed_without_reproduction"}')
            return .1
        ns['run']=run
        exec(codes[1].replace("Path('/kaggle/input')",f'Path({str(root/"input")!r})'),ns)
        exec(codes[2],ns);exec(codes[3],ns)
        assert ns['state']['status']=='completed_without_reproduction' and calls.count('launch_diagnostic.py')==1
        assert calls.index('selftest_gpu.py')<calls.index('preflight_compare.py')<calls.index('launch_diagnostic.py')
        def failed(*a,**kw):raise RuntimeError('fixture failure')
        ns['run']=failed;ns['state']['status']='ready_to_train'
        dest=ns['OUT']/'B_h4/numeric_diagnostics';dest.mkdir();(dest/'failure.json').write_text('{"status":"failed","stage":"loss"}')
        reject(exec,codes[3],ns);assert ns['state']['status']=='failed' and ns['state']['numeric_failure']['stage']=='loss'
        ns['state']['status']='ready_to_train';ns['SMOKE_DEADLINE']=time.monotonic()+100
        reject(exec,codes[3],ns);assert '残り時間' in ns['state']['reason']
        (source/'Learner-50.pth').write_bytes(b'bad')
        with patch('subprocess.run'):reject(exec,first,{})
    md=(ROOT/'kaggle_nb/notebooks/gpu_h4_diagnostics_cells.md').read_text()
    for code in codes:assert '\n'+code.rstrip()+'\n```' in md


def main():
    with patch.dict(sys.modules),contextlib.redirect_stdout(io.StringIO()):
        numeric_tests();host_tests();notebook_tests()
    assert not any(n in sys.modules for n in ('torch','ray','ASRCAISim1'))
    print('PASS: nonfinite/mask guards; patched thread/queue/parent propagation; dump failure; real subprocess stop/timeout/log preservation; B-only 4-cell fixture/config invariance/ordering/budget/failure/bad input; no real torch/Ray/ASRC.')

if __name__=='__main__':main()
