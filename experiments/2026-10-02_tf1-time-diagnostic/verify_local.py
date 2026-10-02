"""Timing/observer tests and full four-cell fixtures, never a local simulator."""
import contextlib
import copy
import gzip
import hashlib
import io
import json
from pathlib import Path
import random
import runpy
import shutil
import sys
import tempfile
import time
import types
import zlib
from unittest.mock import patch

from build_notebook import build,HERE,ROOT,FRESH
from timing_core import Timings


def read(p):return json.loads(p.read_text())
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def reject(fn,*args):
    try:fn(*args)
    except (AssertionError,RuntimeError,ValueError,KeyError,TimeoutError):return
    raise AssertionError('invalid input accepted')


def timing_tests():
    clock=[0.];t=Timings(lambda:clock[0],lambda:clock[0]/2)
    with t.section('outer'):
        clock[0]=2.
        with t.section('inner'):clock[0]=5.
        clock[0]=10.
    assert t.totals['outer']['wall_seconds']==10 and t.totals['outer']['exclusive_wall_seconds']==7
    assert t.totals['inner']['exclusive_wall_seconds']==3
    assert sum(v['exclusive_cpu_seconds'] for v in t.totals.values())==5
    token=object();assert t.wrap('return',lambda x:x)(token) is token
    def fail():raise RuntimeError('fixture')
    reject(t.wrap('exception',fail));assert not t.stack


def profile_tests(tmp):
    calls=[];manager=types.SimpleNamespace(now=0.,getElapsedTime=lambda:manager.now)
    token=object()
    class Recorder:
        def snapshot(self,*a):calls.append('snapshot');return token
        def write(self,v):assert v is token;calls.append('write')
        def reset(self,*a):calls.append('reset')
        def after_step(self,*a):self.write(self.snapshot());calls.append('trace')
        def close(self,*a):calls.append('trace_close')
    class Runtime:
        def begin_deploy(self,x):calls.append('deploy');return x
        def pipeline(self,*a):calls.append('pipeline')
        def flush(self,*a):calls.append('flush')
        def close(self,*a):calls.append('runtime_close')
    class Timing:
        def __call__(self,args,limit):assert limit==3.;calls.append('policy');return token
    runtime=Runtime();recorder=Recorder()
    class Fight:
        def __init__(self,config):
            calls.append('init')
            def step(x):
                assert x is token and runtime.begin_deploy(x) is token
                calls.append('step');manager.now+=1;return token
            self.env=types.SimpleNamespace(manager=manager,step=step)
    old_init=Fight.__init__;old_action=Timing.__call__;old_write=Recorder.write
    fight_module=types.ModuleType('src.fight');fight_module.Fight=Fight
    src=types.ModuleType('src');src.__path__=[];src.fight=fight_module
    trace=types.ModuleType('trace_io');trace.Recorder=Recorder;trace.save=save
    rt=types.ModuleType('fallback_runtime');rt.FallbackRuntime=Runtime
    timing=types.ModuleType('cold_action_timing');timing.ColdActionTiming=Timing
    validate=types.ModuleType('fallback_validate')
    fault=False
    def main():
        f=Fight({});recorder.reset();runner=Timing()
        for i in range(3):
            assert runner([None,'Red'],3.) is token and f.env.step(token) is token
            recorder.after_step();runtime.pipeline();runtime.flush()
            if fault:raise RuntimeError('fixture aborted')
        recorder.close();runtime.close()
    validate.main=main
    modules={'src':src,'src.fight':fight_module,'trace_io':trace,'fallback_runtime':rt,
        'cold_action_timing':timing,'fallback_validate':validate}
    before=random.getstate()
    with patch.dict(sys.modules,modules),patch.object(sys,'argv',['profile_validate.py',str(tmp)]):
        ns=runpy.run_path(str(HERE/'profile_validate.py'),run_name='profile_fixture')
        ns['main']()
        profile=read(tmp/'profile.json')
        assert profile['completed'] and profile['environment_steps']==3 and profile['simulation_seconds']==3.
        assert profile['active_sections']==[] and profile['sections']['policy_Red']['calls']==3
        assert profile['sections']['env_step']['calls']==3
        assert calls==['init','reset']+['policy','deploy','step','snapshot','write','trace','pipeline','flush']*3+['trace_close','runtime_close']
        assert Fight.__init__ is old_init and Timing.__call__ is old_action and Recorder.write is old_write
        calls.clear();fault=True;manager.now=0.
        reject(ns['main']);assert read(tmp/'profile.json')['completed'] is False
        assert Fight.__init__ is old_init and Timing.__call__ is old_action and Recorder.write is old_write
    assert random.getstate()==before


def prefix_tests(tmp,spec):
    from time_diag_verify import prefix_check
    failed=FRESH/'part1_recovered/files'/spec['failed_run']/'matches/12_26100211_Red_BenchMark_A'
    fixture=tmp/'prefix';fixture.mkdir()
    shutil.copyfile(failed/'rng_initial.json',fixture/'rng_initial.json')
    for file in spec['failed_prefix']['streams']:
        decoder=zlib.decompressobj(16+zlib.MAX_WBITS)
        raw=decoder.decompress((failed/file).read_bytes())
        assert not decoder.eof and raw.endswith(b'\n')
        # A closed gzip fixture tests prefix projection only, never match completion.
        with gzip.open(fixture/file,'wb') as stream:stream.write(raw)
    assert prefix_check(fixture,spec['failed_prefix'])['matched']
    target=fixture/'fallback.jsonl.gz';raw=gzip.decompress(target.read_bytes());lines=raw.splitlines()
    first=json.loads(lines[0]);first['adapter_seconds']=.123456
    lines[0]=json.dumps(first,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
    with gzip.open(target,'wb') as f:f.write(b'\n'.join(lines)+b'\n')
    assert prefix_check(fixture,spec['failed_prefix'])['matched']
    first['raw_nn_action'][0]['target']=999
    lines[0]=json.dumps(first,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
    with gzip.open(target,'wb') as f:f.write(b'\n'.join(lines)+b'\n')
    reject(prefix_check,fixture,spec['failed_prefix'])


def notebook_tests(tmp,codes,spec,helpers):
    frozen=ROOT/'experiments/2026-10-02_target-fallback-implementation/recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798'
    import artifacts,time_diag_verify,export_fallback
    inputs=tmp/'inputs';bundle=inputs/'bundle';bundle.mkdir(parents=True)
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3/submission_runtime_bundle'
    for n in ('payload','helpers','bundle_manifest.json'):(bundle/n).symlink_to(prep/n)
    (bundle/'runtime.tar.gz').write_bytes(b'fixture only')
    (bundle/spec['base_spec']['zip_name']).symlink_to(ROOT/'submissions'/spec['base_spec']['zip_name'])
    (inputs/'weights_input').symlink_to(frozen/'weights_input')
    work=tmp/'work';work.mkdir()
    first=codes[0].replace("Path('/kaggle/working')",repr(str(work))).replace("'/kaggle/input'",repr(str(inputs)))
    # Preserve Path type while redirecting its root.
    first=codes[0].replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("'/kaggle/input'",repr(str(inputs)))
    dummy=types.ModuleType('runtime');dummy.save=save;dummy.run=lambda *a,**kw:None
    ns={};calls=[];fault=None
    with patch.dict(sys.modules,{'runtime':dummy}),patch.object(artifacts,'probe_offline',lambda:dict(fixture_only=True)):
        exec(first,ns)
    assert ns['state']['planned_matches']==2 and abs(ns['DEADLINE']-ns['STARTED']-10800)<1e-7
    base=frozen/'matches/02_C02_26093025_Red_H4_A'
    def fake(command,log,**kw):
        log.write_text('fixture only\n')
        if command[1].endswith('restore_runtime.py') or command[1:3]==['-m','pip']:return .1
        if command[1].endswith('check_runtime.py'):
            shutil.copyfile(frozen/'environment.json',command[2]);return .1
        index=len(calls);card=spec['schedule'][index]
        assert command[1].endswith('profile_validate.py' if index==0 else 'fallback_validate.py')
        assert kw['timeout']==1800 and command[3:5]==['26100211','A']
        assert command[command.index('--opponent-module-path')+1]=='Agents/BenchMark'
        assert command[command.index('--time-out')+1]=='3.0' and command[command.index('--memory-limit')+1]=='7.5'
        assert kw['env']['PYTHONHASHSEED']=='26100211'
        calls.append(card)
        if fault=='process':raise RuntimeError('fixture process failure')
        dest=Path(command[2]);shutil.copytree(base/'0',dest/'0')
        shutil.copyfile(base/'metrics.json',dest/'metrics.json')
        if fault=='helper':(ns['HELPERS']/'timing_core.py').write_text('tampered')
        return .1
    def checked(dest,card,comp):
        if fault=='prefix':raise AssertionError('fixture prefix mismatch')
        return dict(fallback=dict(fixture_only=True),failed_prefix=dict(matched=True,fixture_only=True))
    def replay(a,b):
        assert a.name.endswith('profiled_full') and b.name.endswith('baseline_full')
        if fault=='replay':raise AssertionError('fixture replay mismatch')
        return dict(exact_complete_replay=True,fixture_only=True)
    ns['run']=fake
    with patch.object(time_diag_verify,'check_trial',checked),patch.object(time_diag_verify,'check_replay',replay),patch.object(export_fallback,'export',lambda *a:[]):
        for s in codes[1:]:exec(s,ns)
        assert calls==spec['schedule'] and ns['state']['status']=='time_diagnostic_complete_pending_recovery'
        reject(exec,codes[3],ns)
        for fault in ('process','prefix','replay','helper','budget'):
            calls.clear();ns['OUT']=tmp/('failure_'+fault);ns['OUT'].mkdir()
            ns['state']=dict(status='ready_to_evaluate',matches=[],error_matches=0,active_match=None)
            ns['DEADLINE']=time.monotonic()+(1 if fault=='budget' else 10800)
            reject(exec,codes[3],ns)
            assert ns['state']['status']=='failed' and read(ns['OUT']/'summary.json')==ns['state']
            if fault=='budget':assert not calls and ns['state']['error_matches']==0
            (ns['HELPERS']/'timing_core.py').write_text(helpers['timing_core.py'])


def main():
    codes,spec,helpers=build()
    # Only frozen standard-library inspection helpers are imported here.
    frozen=ROOT/'experiments/2026-10-02_target-fallback-implementation/recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798/helpers'
    sys.path.append(str(frozen))
    with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
        tmp=Path(d);timing_tests();profile_tests(tmp);prefix_tests(tmp,spec)
        notebook_tests(tmp,codes,spec,helpers)
    assert not any(n in sys.modules for n in ('torch','ray','ASRCAISim1'))
    report=dict(status='passed',plan_id=spec['plan_id'],actual_kaggle_matches=0,actual_kaggle_post=False,tests=[
        'original 30 helpers byte-identical; notebook source syntax and fixed failed-prefix anchors',
        'nested exclusive wall/CPU accounting, identity return, exception cleanup',
        'actual profile wrapper with stub simulator: call counts/actions/RNG identical and original methods restored',
        'old truncated streams reconstructed solely as prefix fixtures; timing-only projection accepted, NN tampering rejected',
        'all four cells with two stub subprocesses: correct variants/scripts/1800 outer/3sec action/7.5GiB',
        'process/prefix/replay/helper/budget failure persists; duplicate cell refused; no performance samples',
        'no local torch/Ray/ASRC imports'])
    save(HERE/'verification.json',report);print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
