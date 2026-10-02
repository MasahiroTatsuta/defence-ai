"""No real torch/Ray/ASRC. Actual deploy with stubs, real logs and notebook fixtures."""
import ast
import contextlib
import copy
import gzip
import io
import json
import math
from pathlib import Path
import random
import shutil
import sys
import tempfile
import time
import types
from unittest.mock import patch
import numpy as np

from build_notebook import build, HERE, ROOT, ARCHIVE, read, digest
sys.path.append(str(ARCHIVE/'helpers'))
from shadow_core import measure, summarize_record, conjunction
from shadow_runtime import ShadowRuntime, JsonStream, install
from shadow_verify import check_match, inspect_shadow, verify_recovered
from trace_io import encoded, save
from check_result import check_result


def reject(fn,*args):
    try:
        fn(*args)
    except (AssertionError,RuntimeError,ValueError,KeyError,TimeoutError):
        return
    raise AssertionError('invalid measurement accepted')


def fixtures():
    source=(ROOT/'experiments/2026-09-25_guard-comparison/verify_local.py').read_text()
    selected=[n for n in ast.parse(source).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))
        and n.name in ('JSON','Motion','Track','Parent','Space','view')]
    deploy=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='deploy_tests')
    selected += [next(n for n in deploy.body if isinstance(n,ast.FunctionDef) and n.name=='make')]
    ns=dict(np=np,math=math,types=types)
    exec(compile(ast.fix_missing_locations(ast.Module(body=selected,type_ignores=[])),'<stubs>','exec'),ns)
    return ns


def arithmetic_tests():
    assert conjunction([True,None]) is None and conjunction([False,None]) is False
    f=fixtures();a=f['make']('range',[])
    a.use_action_mask=True;a.use_our_missile_range=True;a.maxEnemyNum=5
    a.action_mask=[dict(target=[1,1,1,0,0,0])]
    a.lastTrackInfo=[f['Track']('target'),f['Track']('alternative')]
    history=a.actionInfos['Red/RedF1'].lastShotTimes
    action=dict(target=1,shotThreshold=0,shotInterval=0)
    cached=dict(target=.9,alternative=.1)
    guard=lambda:repr(random.getstate())
    before=copy.deepcopy(history)
    result=measure(a,action,cached,lambda x:x,guard)
    assert history==before and 'alternative' not in history
    assert result['candidates'][1]['elapsed_since_shot']==100
    normal=dict(gates=dict(target_requested=True,track_available=True,launchable=True,
        simultaneous_ok=True,range_ok=False,r_norm=.9,fire_accepted=False),not_evaluated_gates=['interval_ok'])
    assert summarize_record(result,normal)['h1_has_alternative']
    history['alternative']=99
    assert not summarize_record(measure(a,action,cached,lambda x:x,guard),normal)['h1_has_alternative']
    del history['alternative']
    a.action_mask[0]['target'][2]=0
    assert not summarize_record(measure(a,action,cached,lambda x:x,guard),normal)['h1_has_alternative']
    a.action_mask[0]['target'][2]=1
    reject(measure,a,action,dict(target=.9),lambda x:x,guard)
    parent=list(a.parents.values())[0]
    def writing(t): history['unexpected']=0;return True
    parent.isLaunchableAt=writing
    reject(measure,a,action,cached,lambda x:x,guard)
    del history['unexpected']
    def random_read(t):random.random();return True
    parent.isLaunchableAt=random_read
    rng=random.getstate();reject(measure,a,action,cached,lambda x:x,guard);random.setstate(rng)


def actual_deploy_tests(tmp):
    f=fixtures()
    source=(ARCHIVE/'payload/eval/SubmissionAgent/R8ContestPyAgentSample01.py').read_text()
    cls=next(n for n in ast.parse(source).body if isinstance(n,ast.ClassDef) and n.name=='R8ContestPyAgentSample01')
    original=ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(next(n for n in cls.body
        if isinstance(n,ast.FunctionDef) and n.name=='deploy'))],type_ignores=[]))
    from instrument_deploy import instrument
    patched,_=instrument(source)
    class Recorder:ids={}
    for case in ('none','track','launchable','simultaneous','range','interval','fire','warning','evasion_off'):
        action=[dict(turn=1,pitch=0,target=0 if case=='none' else 1,shotInterval=0,shotThreshold=0)]
        rnorm=.9 if case=='range' else .1
        dest=tmp/case;dest.mkdir()
        rt=ShadowRuntime(dest,Recorder(),True,lambda:repr(random.getstate()),'Red')
        rt.views['agent']=f['view']();rt.after_policy(action,False,'agent',f['Space']())
        rt.range_cache['agent']={'target':rnorm}
        outcomes=[];range_counts=[]
        for tree in (original,patched):
            a=f['make'](case,[])
            a.use_action_mask=True;a.use_our_missile_range=True;a.maxEnemyNum=5
            a.action_mask=[dict(target=[1,1,0,0,0,0],turn=[1]*3,pitch=[1]*2,
                                shotInterval=[1]*2,shotThreshold=[1]*2)]
            calls=[]
            def norm(*args):calls.append('range');return rnorm
            namespace=dict(np=np,cos=math.cos,sin=math.sin,atan2=math.atan2,
                Track3D=f['Track'],calcRNorm=norm,_guard_runtime=rt)
            exec(compile(tree,'<actual deploy with stubs>','exec'),namespace)
            namespace['deploy'](a,copy.deepcopy(action))
            info=vars(a.actionInfos['Red/RedF1']).copy();info['target']=info['target'].to_json()
            outcomes.append(encoded(dict(info=info,last=a.last_action_obs,observables=a.observables)))
            range_counts.append(len(calls))
        assert outcomes[0]==outcomes[1] and range_counts[0]==range_counts[1],case
        assert rt.shadow_pending['agent']['extra_range_calls']==0
        rt.flush(0,{'agent':action});rt.flush(3,{'agent':None});rt.close(True)
    # Sidecar CRS labels must not contaminate the normal decision canonicalizer.
    dest=tmp/'crs';dest.mkdir();rt=ShadowRuntime(dest,Recorder(),True,lambda:'rng','Red')
    rt.shadow_normalizer.normalize({'crs':dict(m='11111111-1111-1111-1111-111111111111',
        e='22222222-2222-2222-2222-222222222222',valid=True)})
    assert not rt.normalizer.coordinates;rt.close(False)


def cached_range_install_test(tmp):
    # Two observation calls must use only their own MotionState's original range calls.
    module=types.ModuleType('SubmissionAgent.R8ContestPyAgentSample01');calls=[]
    def original_range(parent,motion,track,flag):calls.append((motion,track.truth));return .123456789012345
    module.calcRNorm=original_range
    class Agent:
        def getFullName(self):return 'agent'
        def makeObs(self):
            module.calcRNorm(self.parents['0'],self.ourMotion[1],self.track,False)
            value=module.calcRNorm(self.parents['0'],self.ourMotion[0],self.track,False)
            return {'unchanged':value}
    module.R8ContestPyAgentSample01=Agent
    class Recorder:ids={}
    dest=tmp/'cache';dest.mkdir();rt=ShadowRuntime(dest,Recorder(),True,lambda:'rng','Red')
    with patch('shadow_runtime.install_baseline',lambda r:{}),patch.dict(sys.modules,{module.__name__:module}):
        install(rt)
        a=Agent();a.parents={'0':types.SimpleNamespace(getFullName=lambda:'Red/RedF1')}
        a.ourMotion=[object(),object()];a.track=types.SimpleNamespace(truth='target')
        for _ in range(2):
            assert a.makeObs()=={'unchanged':.123456789012345}
            assert rt.range_cache['agent']=={'target':.123456789012345}
        assert len(calls)==4 and rt.context is None
    rt.close(False)


def pipeline_test(tmp):
    f=fixtures()
    class Fighter:
        def __init__(self,name):
            self.name=name;self.remMsls=3;self.nextMsl=1;self.track=[f['Track']('target')]
            pilot=types.SimpleNamespace(capacity=1,recognizedShotCommands=[(1.,f['JSON']({'truth':'target'}))])
            self.controllers={'HumanIntervention':lambda:pilot}
            self.commands=f['JSON'](dict(fromAgent=dict(weapon=dict(launch=True,target={'truth':'target'}))))
        def getFullName(self):return self.name
        def getTeam(self):return self.name.split('/')[0]
        def isAlive(self):return True
    class Recorder:ids={};fighter_type=Fighter
    fighter=Fighter('Red/RedF1');enemy=Fighter('Blue/BlueF1')
    manager=types.SimpleNamespace(getAssets=lambda:[lambda:fighter,lambda:enemy],getTime=lambda:3.,getElapsedTime=lambda:3.)
    dest=tmp/'pipeline';dest.mkdir();rt=ShadowRuntime(dest,Recorder(),True,lambda:repr(random.getstate()),'Red')
    before=copy.deepcopy(fighter.controllers['HumanIntervention']().recognizedShotCommands[0][1].value)
    rt.pipeline(manager,'after_step');rt.close(True)
    p=json.loads(gzip.open(dest/'weapon_pipeline.jsonl.gz','rt').read())
    assert len(p['fighters'])==1 and p['fighters'][0]['asset']=='Red/RedF1'
    q=p['fighters'][0]['queue'][0]
    assert q['recognized_time_s']==1 and q['age_s']==2 and q['tracked_at_sample'] is True
    assert fighter.controllers['HumanIntervention']().recognizedShotCommands[0][1].value==before


def fake_shadow_logs(dest):
    """Hypothetical sidecars for validator tests only; not a measured match."""
    stream=JsonStream(dest/'shadow_gates.jsonl.gz');count=hits=candidates=0
    with gzip.open(dest/'decisions.jsonl.gz','rt') as normal:
        for line in normal:
            frame=json.loads(line)
            for name,n in frame['agents'].items():
                g=n['gates'];limits=n['gate_limits'];requested=n['applied_action'][0]['target']-1
                cs=[]
                for i,t in enumerate(n['observation']['enemy_tracks']):
                    r=g.get('r_norm',2.) if i==requested else 2.
                    elapsed=g.get('elapsed_since_shot',0.) if i==requested else 0.
                    gates=dict(track_available=True,mask_ok=True,launchable=g.get('launchable',True) if i==requested else True,
                        simultaneous_ok=g['flying_missiles']<limits['max_simultaneous'],
                        range_ok=r<=limits['shot_threshold'],interval_ok=elapsed>=limits['shot_interval'])
                    cs.append(dict(index=i,action_target=i+1,target_truth=t['truth'],selected=i==requested,gates=gates,
                        all_pass=conjunction(gates.values()),r_norm=r,elapsed_since_shot=elapsed,
                        shot_threshold=limits['shot_threshold'],shot_interval=limits['shot_interval'],
                        flying_missiles=g['flying_missiles'],max_simultaneous=limits['max_simultaneous'],
                        history_registered=False,history_default='manager_epoch',
                        range_source='existing_makeObs_calcRNorm_raw_double'))
                r=dict(time=frame['time'],agent=name,asset=n['observation']['parent'],candidates=cs,
                    requested_index=requested,history_unchanged=True,rng_unchanged=True,
                    extra_launchable_calls=len(cs),extra_range_calls=0,measurement_seconds=.001)
                r=summarize_record(r,n);stream.write(r);count+=1;hits+=r['h1_has_alternative'];candidates+=len(cs)
    info=stream.close();pstream=JsonStream(dest/'weapon_pipeline.jsonl.gz');missing=0;initial={}
    own=read(dest/'0/validation_results.json')['own']
    with gzip.open(dest/'trace.jsonl.gz','rt') as physical:
        for line in physical:
            f=json.loads(line);fs=[]
            for asset,state in f['state']['fighters'].items():
                if asset not in {f'{own}/{own}F{i}' for i in range(1,5)}:continue
                if f['kind']=='reset':initial[asset]=state['remaining_missiles']
                fs.append(dict(asset=asset,alive=state['alive'],remaining_missiles=state['remaining_missiles'],
                    next_missile=initial[asset]-state['remaining_missiles'],queue_available=False,capacity=None,
                    queue=None,tracked_truths=None,commands_available=False,from_agent_weapon=None,controller_weapon=None))
                missing+=1
            pstream.write(dict(time=f['state']['time'],sample_interval_s=3,
                phase='reset' if f['kind']=='reset' else 'after_step',fighters=fs))
    save(dest/'shadow_manifest.json',dict(completed=True,normal_variant='A',action_changes=0,extra_range_calls=0,
        enabled=True,mode='shadow',max_measurement_seconds=.001,streams=[info,pstream.close()],candidate_rows=candidates,
        extra_launchable_calls=candidates,opportunity_rows=hits,pipeline_missing_samples=missing))


def notebook_tests(tmp,codes,spec):
    import artifacts
    inputs=tmp/'inputs';bundle=inputs/'bundle';bundle.mkdir(parents=True)
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3/submission_runtime_bundle'
    for name in ('payload','helpers','bundle_manifest.json'):(bundle/name).symlink_to(prep/name)
    (bundle/'runtime.tar.gz').write_bytes(b'fixture only: not a usable runtime')
    (bundle/spec['base_spec']['zip_name']).symlink_to(ROOT/'submissions'/spec['base_spec']['zip_name'])
    inventory=read(ROOT/'experiments/2026-09-30_cpu-weight-resume50/recovery_inventory.json')
    for name,item in inventory.items():
        if name.startswith('weights_input/'):
            target=inputs/name;target.parent.mkdir(parents=True,exist_ok=True)
            target.symlink_to(ROOT/item['stored'])
    work=tmp/'work';work.mkdir()
    first=codes[0].replace("Path('/kaggle/working')",repr_path(work)).replace("'/kaggle/input'",repr(str(inputs)))
    ns={}
    runtime=types.ModuleType('runtime');runtime.save=save;runtime.run=lambda *a,**kw:None
    with patch.dict(sys.modules,{'runtime':runtime}),patch.object(artifacts,'probe_offline',lambda:{'fixture_offline':True}),contextlib.redirect_stdout(io.StringIO()):
        exec(first,ns)
    assert ns['state']['planned_matches']==9 and ns['DEADLINE']-ns['STARTED']==10800
    cached={};calls=[];fault=None
    for case,c in spec['cases'].items():
        dest=ROOT/c['original_directory']
        row=check_result(dest,c['color']);row.update(seed=c['seed'],variant='A')
        # Existing real logs, no shadow data: use baseline manifest in a temporary copy.
        from check_outputs import check_outputs,check_anchor
        cached[case]=check_outputs(dest,row);assert check_anchor(dest,spec['anchors'][case])
    def fake(command,logfile,**kw):
        nonlocal fault
        logfile.write_text('fixture only\n')
        if command[1].endswith('restore_runtime.py') or command[1:3]==['-m','pip']:return .1
        if command[1].endswith('check_runtime.py'):
            shutil.copyfile(ARCHIVE/'environment.json',command[2]);return .1
        dest=Path(command[2]);case,mode,rep=dest.name.split('_');rep=rep.removeprefix('r');c=spec['cases'][case]
        assert command[1].endswith('shadow_validate.py') and command[4]==mode
        assert kw['env']['PYTHONHASHSEED']==str(c['seed']) and kw['timeout']==600
        assert command[command.index('--time-out')+1]=='3.0' and command[command.index('--memory-limit')+1]=='7.5'
        if fault=='process':raise RuntimeError('fixture failed simulation')
        source=ROOT/c['original_directory'];shutil.copytree(source/'0',dest/'0')
        for name in ('metrics.json','trace_manifest.json','rng_initial.json','decision_manifest.json',
            'initial_config.json','trace.jsonl.gz','decisions.jsonl.gz'):
            shutil.copyfile(source/name,dest/name)
        if mode=='shadow':fake_shadow_logs(dest)
        else:save(dest/'shadow_manifest.json',dict(completed=True,normal_variant='A',action_changes=0,
            extra_range_calls=0,enabled=False,mode='baseline',streams=[]))
        if fault=='anchor':
            p=dest/'trace_manifest.json';v=read(p);v['trace_sha256']='tampered';save(p,v)
        if fault=='repeat' and rep=='2':
            p=dest/'decision_manifest.json';v=read(p);v['sha256']='tampered';save(p,v)
        if fault=='helper':(ns['HELPERS']/'shadow_core.py').write_text('tampered')
        calls.append([case,mode,int(rep)]);return .1
    ns['run']=fake
    with contextlib.redirect_stdout(io.StringIO()):
        for code in codes[1:]:exec(code,ns)
    assert calls==spec['schedule'] and ns['state']['status']=='measurement_complete_pending_recovery'
    assert len(ns['state']['replay_checks'])==5
    report=verify_recovered(ns['OUT'],spec);assert report['complete'] and not report['auto_adopt']
    wrong_spec=dict(spec,revision=999);reject(verify_recovered,ns['OUT'],wrong_spec)
    # Recalculate hashes so a corrupt diagnostic cannot hide behind its own checksum.
    shadow=ns['OUT']/'matches/C01_shadow_r1'
    m=read(shadow/'shadow_manifest.json');records=list(gzip.open(shadow/'shadow_gates.jsonl.gz','rt'))
    changed=json.loads(records[0]);changed['rng_unchanged']=False;records[0]=encoded(changed).decode()+'\n'
    with gzip.open(shadow/'shadow_gates.jsonl.gz','wt') as stream:stream.writelines(records)
    meta=next(x for x in m['streams'] if x['file']=='shadow_gates.jsonl.gz')
    data=''.join(records).encode();meta.update(sha256=digest(data),uncompressed_bytes=len(data));save(shadow/'shadow_manifest.json',m)
    reject(inspect_shadow,shadow,cached['C01'])
    for fault_kind in ('anchor','process','repeat','budget','helper'):
        fault=fault_kind;ns['OUT']=tmp/fault_kind;ns['OUT'].mkdir();calls.clear()
        ns['state']=dict(status='ready_to_evaluate',matches=[],error_matches=0,active_match=None)
        ns['DEADLINE']=time.monotonic()+(1 if fault=='budget' else 10800)
        with contextlib.redirect_stdout(io.StringIO()):reject(exec,codes[3],ns)
        assert ns['state']['status']=='failed' and read(ns['OUT']/'summary.json')==ns['state']
        assert not read(ns['OUT']/'measurement_analysis.json')['complete']
        if fault=='helper':
            original=next(n for n in ast.parse(codes[0]).body if isinstance(n,ast.Assign)
                and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='COMP_FILES')
            (ns['HELPERS']/'shadow_core.py').write_text(ast.literal_eval(original.value)['shadow_core.py'])


def repr_path(path):
    return f'Path({str(path)!r})'


def main():
    codes,spec=build()
    arithmetic_tests()
    with tempfile.TemporaryDirectory() as temporary:
        tmp=Path(temporary)
        actual_deploy_tests(tmp)
        cached_range_install_test(tmp)
        pipeline_test(tmp)
        notebook_tests(tmp,codes,spec)
    assert 'ASRCAISim1' not in sys.modules and 'torch' not in sys.modules and 'ray' not in sys.modules
    result=dict(status='passed',actual_kaggle_run=False,simulator_loaded=False,tests=[
        'epoch default, interval, mask, missing range, state/RNG mutation rejection',
        'actual deploy body with stubs: nine branches identical state/action output and range call count',
        'raw-double observation tap: own MotionState only, no repeated range calculation',
        'separate CRS canonicalizer for sidecars',
        'queue samples: own team, recognized time, tracking and no queue writes',
        'four existing real L50 logs and anchors verified',
        'four notebook cells executed with nine fake processes; recovery recheck',
        'anchor/process/repeat/time-budget/helper corruption fails closed',
        'sidecar RNG corruption rejected after checksum recomputation'],plan_id=spec['plan_id'],
        note='Hypothetical shadow sidecars only test validators. No opportunities measured; NumPy used only in deploy stubs, not simulator compatibility validation.')
    save(HERE/'verification.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
