"""Actual deploy body with stubs and real archived logs; never load torch/Ray/ASRC."""
import ast
import contextlib
import copy
import gzip
import hashlib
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
sys.path.extend([str(ROOT/'experiments/2026-10-02_shadow-gates'), str(ARCHIVE/'helpers')])
from fallback_core import choose, apply, observed_missiles
from fallback_runtime import FallbackRuntime, install
from fallback_verify import check_match, inspect, pair_check, verify_recovered
from shadow_runtime import JsonStream
from trace_io import encoded, save
from instrument_deploy import instrument
from check_result import check_result
from export_fallback import export

RECOVERY = ROOT/'results/shadow-gates-recovery/cpu_shadow_gates_20261002T024522Z_aac527'


def reject(fn, *args):
    try:
        fn(*args)
    except (AssertionError, RuntimeError, ValueError, KeyError, TimeoutError):
        return
    raise AssertionError('invalid input accepted')


def fixtures():
    tree = ast.parse((ROOT/'experiments/2026-09-25_guard-comparison/verify_local.py').read_text())
    definitions = [n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))
        and n.name in ('JSON','Motion','Track','Parent','Space','view')]
    deploy = next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='deploy_tests')
    definitions += [next(n for n in deploy.body if isinstance(n,ast.FunctionDef) and n.name=='make')]
    ns = dict(np=np, math=math, types=types)
    exec(compile(ast.fix_missing_locations(ast.Module(body=definitions,type_ignores=[])), '<stubs>', 'exec'), ns)
    return ns


def configure(f, case, calls, alternatives=False):
    a = f['make'](case, calls)
    a.use_action_mask=True; a.use_our_missile_range=True; a.maxEnemyNum=5
    if alternatives:
        a.lastTrackInfo = [f['Track']('target'), f['Track']('alternative'), f['Track']('alternative2')]
    a.action_mask = [dict(target=[1]*(1+len(a.lastTrackInfo))+[0]*(5-len(a.lastTrackInfo)),
        turn=[1]*3,pitch=[1]*2,shotInterval=[1]*2,shotThreshold=[1]*2)]
    if case == 'track':
        a.action_mask[0]['target'][1] = 1  # Exercise unavailable-track branch with a deliberately artificial mask.
    if case == 'simultaneous':
        a.ourObservables=[f['JSON']({'weapon':{'missiles':[
            dict(isAlive=True,hasLaunched=True,fullName=f'Red/RedF1/Missile{i}',target={'truth':'target'})
            for i in range(4)]}})]
    return a


def runtime(tmp, name, variant, action, a, ranges, f):
    dest = tmp/name; dest.mkdir()
    recorder = types.SimpleNamespace(ids={})
    rt = FallbackRuntime(dest,recorder,variant,lambda:hashlib.sha256(repr(random.getstate()).encode()).hexdigest(),'Red')
    view = f['view']()
    view['enemy_tracks'] = [t.to_json() for t in a.lastTrackInfo]
    view['action_mask'] = a.action_mask
    view['mws_count'] = len(a.mws[0])
    rt.views['agent'] = view
    rt.after_policy(action,False,'agent',f['Space']())
    rt.range_cache['agent'] = dict(ranges)
    rt.cache_time['agent'] = 0.
    return rt


def deploy_tests(tmp):
    f = fixtures()
    source = (ARCHIVE/'payload/eval/SubmissionAgent/R8ContestPyAgentSample01.py').read_text()
    cls = next(n for n in ast.parse(source).body if isinstance(n,ast.ClassDef) and n.name=='R8ContestPyAgentSample01')
    original = ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(next(n for n in cls.body
        if isinstance(n,ast.FunctionDef) and n.name=='deploy'))],type_ignores=[]))
    adapted, _ = instrument(source)
    adapted.body[0].body[0] = ast.parse('action = _guard_runtime.begin_deploy(self, action)').body[0]
    ast.fix_missing_locations(adapted)
    outcomes = 0
    for case in ('none','track','launchable','simultaneous','range','interval','fire','warning','evasion_off'):
        action = [dict(turn=1,pitch=0,target=0 if case=='none' else 1,shotInterval=0,shotThreshold=0)]
        rnorm = .9 if case=='range' else .1
        for variant in ('A','TF1'):
            results=[]; counts=[]
            a = configure(f,case,[])
            ranges = {t.truth:rnorm for t in a.lastTrackInfo}
            rt = runtime(tmp,case+variant,variant,action,a,ranges,f)
            raw_before = encoded(action)
            rng_before = random.getstate()
            for tree in (original,adapted):
                calls=[];a=configure(f,case,calls)
                def norm(parent,motion,track,flag):
                    calls.append('range');return ranges[track.truth]
                ns=dict(np=np,cos=math.cos,sin=math.sin,atan2=math.atan2,Track3D=f['Track'],calcRNorm=norm,_guard_runtime=rt)
                exec(compile(tree,'<actual deploy>','exec'),ns)
                ns['deploy'](a,action)
                info=vars(a.actionInfos['Red/RedF1']).copy();info['target']=info['target'].to_json()
                results.append(encoded(dict(info=info,last=a.last_action_obs,observables=a.observables)))
                counts.append(calls.count('range'))
            assert results[0]==results[1] and counts[0]==counts[1], (case,variant)
            assert encoded(action)==raw_before and random.getstate()==rng_before
            rt.flush(0,{'agent':action});rt.close(True)
            outcomes+=1
    # Actual candidate must replace only a blocked target, retain MWS steering,
    # call deploy/range once, and update only the accepted target's shot history.
    for warning in (False,True):
        case = 'warning' if warning else 'range'
        action = [dict(turn=1,pitch=0,target=1,shotInterval=0,shotThreshold=0)]
        a = configure(f,case,[],True)
        ranges = dict(target=.9,alternative=.1,alternative2=.1)
        rt = runtime(tmp,'changes'+str(warning),'TF1',action,a,ranges,f)
        calls=[]
        def norm(parent,motion,track,flag):calls.append('range');return ranges[track.truth]
        ns=dict(np=np,cos=math.cos,sin=math.sin,atan2=math.atan2,Track3D=f['Track'],calcRNorm=norm,_guard_runtime=rt)
        exec(compile(adapted,'<actual TF1 deploy>','exec'),ns)
        old_history=copy.deepcopy(a.actionInfos['Red/RedF1'].lastShotTimes)
        ns['deploy'](a,action)
        assert action[0]['target']==1 and a.actionInfos['Red/RedF1'].target.truth=='alternative'
        assert calls==['range']
        assert a.actionInfos['Red/RedF1'].lastShotTimes == dict(old_history,alternative=100.)
        assert rt.pending['agent']['applied_action']==action
        assert rt.pending['agent']['effective_deploy_action'][0]['target']==2
        command=a.observables['Red/RedF1']['decision']
        assert command['Horizontal'][0]==('Az_NED' if warning else 'Az_BODY')
        assert command['Fire'][0]
        rt.flush(0,{'agent':action});rt.close(True)
    return outcomes


def core_tests(tmp):
    f=fixtures();a=configure(f,'range',[],True)
    action=[dict(turn=1,pitch=0,target=1,shotInterval=0,shotThreshold=0)]
    ranges=dict(target=.9,alternative=.1,alternative2=.1)
    rt=runtime(tmp,'core','TF1',action,a,ranges,f)
    effective=rt.begin_deploy(a,action)
    assert effective[0]['target']==2
    row=rt.fallback_pending['agent']
    msls=[dict(missile='own',target={'truth':'alternative'})]
    assert choose(row,msls)['chosen_target']==3
    msls.append(dict(missile='other',target={'truth':'alternative2'}))
    assert choose(row,msls)['chosen_target'] is None
    assert apply(action,choose(row,[]),False)==action
    for gate in ('launchable','simultaneous_ok'):
        wrong=copy.deepcopy(row);wrong['candidates'][0]['gates'][gate]=False
        assert choose(wrong,[])['chosen_target'] is None
    wrong=copy.deepcopy(row);wrong['candidates'][0]['gates']['range_ok']=True
    assert choose(wrong,[])['chosen_target'] is None
    wrong=copy.deepcopy(row);wrong['requested_index']=-1
    assert choose(wrong,[])['chosen_target'] is None
    wrong=copy.deepcopy(row)
    for c in wrong['candidates'][1:]: c['all_pass']=False
    assert choose(wrong,[])['chosen_target'] is None
    # Test current actor observations, including dead assets whose fields vanish.
    data=dict(weapon=dict(missiles=[dict(isAlive=False),dict(isAlive=True,hasLaunched=False),
        dict(isAlive=True,hasLaunched=True,fullName='own',target={'truth':'alternative'})]))
    plain=lambda v:v() if callable(v) else v
    assert observed_missiles(f['JSON'](data),plain)[0]['target']['truth']=='alternative'
    broken=copy.deepcopy(data);del broken['weapon']['missiles'][2]['target']
    reject(observed_missiles,f['JSON'](broken),plain)
    reject(observed_missiles,f['JSON']({}),plain)
    broken=copy.deepcopy(data);broken['weapon']['missiles'][2]['target']['truth']='00000000-0000-0000-0000-000000000000'
    reject(observed_missiles,f['JSON'](broken),plain)
    rt.close(False)
    # Missing/stale/nonfinite cache and state-changing getters must fail closed.
    for fault in ('missing','stale','nan','history','rng'):
        a=configure(f,'range',[],True)
        rt=runtime(tmp,fault,'TF1',action,a,ranges,f)
        if fault=='missing':del rt.range_cache['agent']['alternative']
        if fault=='stale':rt.cache_time['agent']=-3
        if fault=='nan':rt.range_cache['agent']['alternative']=float('nan')
        if fault=='history':
            def writing(track):a.actionInfos['Red/RedF1'].lastShotTimes['unexpected']=0;return True
            a.parents['0'].isLaunchableAt=writing
        if fault=='rng':a.parents['0'].isLaunchableAt=lambda track: random.random()>-1
        before=random.getstate();reject(rt.begin_deploy,a,action);random.setstate(before);rt.close(False)


def installation_test(tmp):
    f=fixtures();events=[]
    module=types.ModuleType('SubmissionAgent')
    agent_module=types.ModuleType('SubmissionAgent.R8ContestPyAgentSample01')
    agent_module.__file__=str(ARCHIVE/'payload/eval/SubmissionAgent/R8ContestPyAgentSample01.py')
    class Agent:
        def getFullName(self):return 'agent'
        def makeObs(self):
            events.append('makeObs')
            agent_module.calcRNorm(self.parents['0'],self.ourMotion[1],self.track,False)
            value=agent_module.calcRNorm(self.parents['0'],self.ourMotion[0],self.track,False)
            return dict(raw=value)
    class Policy:
        def reset(self):events.append('reset');self.hidden={}
        def step(self,*args):events.append('NN');return None if args[2] else [dict(turn=1,target=0)]
    module.CpuPolicy=Policy;agent_module.R8ContestPyAgentSample01=Agent
    def norm(*args):events.append('range');return .123456789012345
    agent_module.calcRNorm=norm
    dest=tmp/'installation';dest.mkdir()
    rt=FallbackRuntime(dest,types.SimpleNamespace(ids={}), 'TF1',lambda:'rng','Red')
    rt.observe=lambda agent,obs:events.append('observe')
    rt.after_policy=lambda action,done,name,space:action
    with patch.dict(sys.modules,{'SubmissionAgent':module,agent_module.__name__:agent_module}):
        install(rt)
        a=Agent();a.parents={'0':types.SimpleNamespace(getFullName=lambda:'Red/RedF1')}
        a.ourMotion=[object(),object()];a.track=f['Track']('target');a.manager=types.SimpleNamespace(getElapsedTime=lambda:0.)
        for _ in range(2):
            assert a.makeObs()==dict(raw=.123456789012345)
            assert rt.range_cache['agent']==dict(target=.123456789012345)
        p=Policy();p.reset()
        assert p.step({},0,False,None,'agent',None,None)==[dict(turn=1,target=0)]
        assert p.step({},0,True,None,'agent',None,None) is None
    assert events.count('range')==4 and events.count('NN')==2 and events.count('reset')==1
    assert rt.context is None
    rt.close(False)


def fake_sidecars(dest, case, variant):
    """Actor missile data synthesized from truth ONLY for validator fixtures."""
    source=RECOVERY/'matches'/f'{case}_shadow_r1'
    old={}
    for line in gzip.open(source/'shadow_gates.jsonl.gz','rt'):
        r=json.loads(line);old[(r['time'],r['agent'])]=r
    physical={}
    with gzip.open(dest/'trace.jsonl.gz','rt') as stream:
        for line in stream:
            frame=json.loads(line);physical[frame['state']['time']]=frame['state']
    records=[];seconds=[];frames=list(gzip.open(dest/'decisions.jsonl.gz','rt'))
    changed_frames=[];offset=0
    for line in frames:
        frame=json.loads(line);step_seconds=0
        for name,n in frame['agents'].items():
            s=old[(frame['time'],name)];offset+=1
            assert (s['time'],s['agent'])==(frame['time'],name)
            own=n['observation']['parent']
            live=[dict(missile=k,alive=True,has_launched=True,target=m['target'])
                for k,m in physical[frame['time']]['missiles'].items() if k.startswith(own+'/') and m['alive']]
            decision=choose(s,live)
            # C02 has no opportunities, allowing a full unchanged TF1 fixture.
            if variant=='TF1':assert decision['chosen_target'] is None
            n['variant']=variant
            if variant=='TF1':n['effective_deploy_action']=copy.deepcopy(n['applied_action'])
            r={k:s[k] for k in ('candidates','requested_index','history_unchanged','rng_unchanged',
                'extra_launchable_calls','extra_range_calls','measurement_seconds','time','agent','asset')}
            r.update(own_observed_missiles=live,decision=decision,raw_nn_action=n['original_action'],
                effective_deploy_action=n['applied_action'],changed=False,variant=variant,
                adapter_seconds=.001,rng_before_sha256='0'*64,effective_gates=n['gates'])
            records.append(r);step_seconds+=r['adapter_seconds']
        seconds.append(step_seconds)
        changed_frames.append(encoded(frame)+b'\n')
    data=b''.join(changed_frames)
    with gzip.open(dest/'decisions.jsonl.gz','wb') as stream:stream.write(data)
    d=read(dest/'decision_manifest.json');d.update(variant=variant,sha256=digest(data),uncompressed_bytes=len(data));save(dest/'decision_manifest.json',d)
    stream=JsonStream(dest/'fallback.jsonl.gz')
    for r in records:stream.write(r)
    meta=stream.close()
    shutil.copyfile(source/'weapon_pipeline.jsonl.gz',dest/'weapon_pipeline.jsonl.gz')
    pipeline=next(s for s in read(source/'shadow_manifest.json')['streams'] if s['file']=='weapon_pipeline.jsonl.gz')
    save(dest/'fallback_manifest.json',dict(schema=1,completed=True,variant=variant,streams=[meta,pipeline],
        max_adapter_seconds=.001,step_adapter_seconds=seconds,extra_range_calls=0,
        extra_launchable_calls=sum(r['extra_launchable_calls'] for r in records),
        opportunities=sum(r['decision']['chosen_target'] is not None for r in records),
        changed_actions=0,first_change_time=None,pipeline_missing_samples=0,input_source='fixture only'))
    m=read(dest/'metrics.json');m['candidate_step_adapter_seconds']=seconds;save(dest/'metrics.json',m)


def logs_tests(tmp,spec):
    checked_cases={}
    for case in spec['cases']:
        source=RECOVERY/'matches'/f'{case}_shadow_r1'
        dest=tmp/('logs'+case);shutil.copytree(source,dest)
        fake_sidecars(dest,case,'A')
        row=dict(check_result(dest,spec['cases'][case]['color']),**spec['cases'][case],variant='A')
        checked=check_match(dest,row,spec['anchors'][case])
        checked_cases[case]=(dest,row,checked)
        assert export(dest,row)==['fallback_decisions.csv','fallback_targets.csv']
    a,row,checked=checked_cases['C02']
    b=tmp/'logsTF1';shutil.copytree(a,b);fake_sidecars(b,'C02','TF1')
    tfrow=dict(row,variant='TF1');check_match(b,tfrow)
    assert pair_check(a,b)['full_match_equal_if_unchanged']
    # Recompute checksum after malicious gate/target/action/time changes: semantic rejection required.
    original=read(b/'fallback_manifest.json')
    records=[json.loads(l) for l in gzip.open(b/'fallback.jsonl.gz','rt')]
    for fault in ('missile','rng','field','decision','gate','time'):
        corrupt=copy.deepcopy(records)
        index=next(i for i,r in enumerate(corrupt) if r['candidates'])
        r=corrupt[index]
        if fault=='missile':
            r['own_observed_missiles'].append(dict(missile='invented',alive=True,has_launched=True,target={'truth':'invented'}))
        if fault=='rng':r['rng_unchanged']=False
        if fault=='field':r['effective_deploy_action'][0]['turn']=99
        if fault=='decision':r['decision']['chosen_target']=5
        if fault=='gate':r['candidates'][0]['gates']['range_ok']=not r['candidates'][0]['gates']['range_ok']
        if fault=='time':r['time']+=1
        stream=JsonStream(b/'fallback.jsonl.gz')
        for r in corrupt:stream.write(r)
        meta=stream.close();m=copy.deepcopy(original)
        m['streams']=[meta if s['file']=='fallback.jsonl.gz' else s for s in m['streams']]
        save(b/'fallback_manifest.json',m)
        reject(inspect,b,tfrow,checked)
    fake_sidecars(b,'C02','TF1')
    m=read(b/'metrics.json');saved=copy.deepcopy(m);m['team_action_seconds'][row['color']][0]=2.999;save(b/'metrics.json',m)
    reject(check_match,b,tfrow);save(b/'metrics.json',saved)
    assert pair_check(a,b)['matched_before_interference']
    # Test prefix comparison around a simulated first-change boundary.
    m=read(b/'fallback_manifest.json');m['first_change_time']=3.;save(b/'fallback_manifest.json',m)
    assert pair_check(a,b)['first_change_time']==3.
    m['first_change_time']=None;save(b/'fallback_manifest.json',m)
    return checked_cases


def notebook_tests(tmp,codes,spec,helpers,checked_cases):
    import artifacts
    inputs=tmp/'inputs';bundle=inputs/'bundle';bundle.mkdir(parents=True)
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3/submission_runtime_bundle'
    for name in ('payload','helpers','bundle_manifest.json'):(bundle/name).symlink_to(prep/name)
    (bundle/'runtime.tar.gz').write_bytes(b'fixture only')
    (bundle/spec['base_spec']['zip_name']).symlink_to(ROOT/'submissions'/spec['base_spec']['zip_name'])
    inventory=read(ROOT/'experiments/2026-09-30_cpu-weight-resume50/recovery_inventory.json')
    for name,item in inventory.items():
        if name.startswith('weights_input/'):
            target=inputs/name;target.parent.mkdir(parents=True,exist_ok=True);target.symlink_to(ROOT/item['stored'])
    work=tmp/'work';work.mkdir()
    first=codes[0].replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("'/kaggle/input'",repr(str(inputs)))
    dummy=types.ModuleType('runtime');dummy.save=save;dummy.run=lambda *a,**kw:None
    ns={};calls=[];fault=None
    with patch.dict(sys.modules,{'runtime':dummy}),patch.object(artifacts,'probe_offline',lambda:dict(fixture=True)),contextlib.redirect_stdout(io.StringIO()):
        exec(first,ns)
    assert ns['state']['planned_matches']==16 and ns['DEADLINE']-ns['STARTED']==10800
    def fake(command,logfile,**kw):
        logfile.write_text('fixture only\n')
        if command[1].endswith('restore_runtime.py') or command[1:3]==['-m','pip']:return .1
        if command[1].endswith('check_runtime.py'):
            shutil.copyfile(ARCHIVE/'environment.json',command[2]);return .1
        assert command[1].endswith('fallback_validate.py') and kw['timeout']==600
        assert command[command.index('--time-out')+1]=='3.0' and command[command.index('--memory-limit')+1]=='7.5'
        assert kw['env']['PYTHONHASHSEED']==command[3]
        assert command[4] in ('A','TF1')
        dest=Path(command[2]);index=int(dest.name.split('_')[0]);card=spec['schedule'][index]
        assert command[command.index('--opponent-module-path')+1]==('H4' if card['opponent']=='H4' else 'Agents/BenchMark')
        if fault=='process':raise RuntimeError('fixture process failed')
        source=checked_cases['C02'][0]
        shutil.copytree(source/'0',dest/'0')
        for name in ('metrics.json','rng_initial.json','trace_manifest.json','decision_manifest.json'):
            shutil.copyfile(source/name,dest/name)
        results=read(dest/'0/validation_results.json');results['own']=card['color'];save(dest/'0/validation_results.json',results)
        if fault=='helper':(ns['HELPERS']/'fallback_core.py').write_text('tampered')
        calls.append(card)
        return .1
    def fake_checked(dest,row,anchor):
        if fault=='gate':raise AssertionError('fixture invalid target')
        return dict(fallback=dict(fixture_only=True,changed_actions=0))
    def fake_pair(*args):
        if fault=='pair':raise AssertionError('fixture prefix mismatch')
        return dict(fixture_only=True,matched_before_interference=True)
    ns['run']=fake
    with patch('fallback_verify.check_match',fake_checked),patch('fallback_verify.pair_check',fake_pair),patch('export_fallback.export',lambda *a:[]),contextlib.redirect_stdout(io.StringIO()):
        for code in codes[1:]:exec(code,ns)
        assert calls==spec['schedule'] and ns['state']['status']=='diagnostic_complete_pending_recovery'
        assert len(ns['state']['pair_checks'])==8
        reject(exec,codes[3],ns)
        for fault in ('process','gate','pair','budget','helper'):
            calls.clear();ns['OUT']=tmp/('failure'+fault);ns['OUT'].mkdir()
            ns['state']=dict(status='ready_to_evaluate',matches=[],error_matches=0,active_match=None)
            ns['DEADLINE']=time.monotonic()+(1 if fault=='budget' else 10800)
            reject(exec,codes[3],ns)
            assert ns['state']['status']=='failed' and read(ns['OUT']/'summary.json')==ns['state']
            if fault=='budget':assert not calls and ns['state']['error_matches']==0
            if fault=='pair':assert len(ns['state']['matches'])==1
            (ns['HELPERS']/'fallback_core.py').write_text(helpers['fallback_core.py'])


def recovery_tests(tmp,spec,helpers,checked_cases):
    run=tmp/'recovery';(run/'helpers').mkdir(parents=True)
    for name,text in helpers.items():(run/'helpers'/name).write_text(text)
    original=checked_cases['C02'][0]
    for name,h in spec['base_spec']['base_files'].items():
        p=run/'payload'/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ARCHIVE/'payload'/name,p)
    agent=run/'payload/eval/SubmissionAgent';agent.mkdir(parents=True,exist_ok=True)
    baseline_agent=ARCHIVE/'payload/eval/SubmissionAgent'
    for name in spec['base_spec']['agent_files']:
        if name != 'model.pth':
            shutil.copyfile(baseline_agent/name,agent/name)
    weight=ROOT/'checkpoints/2026-09-29_cpu-weight-comparison/weights/L50.pth'
    if not weight.exists():
        inv=read(ROOT/'experiments/2026-09-30_cpu-weight-resume50/recovery_inventory.json')
        item=next(v for k,v in inv.items() if k.endswith('/weights/L50.pth'))
        weight=ROOT/item['stored']
    shutil.copyfile(weight,agent/'model.pth');(agent/'checkpoint.json').write_text(spec['checkpoint_text']['L50'])
    (agent/'__init__.py').write_text(spec['agent_text']['eager_dependency'])
    expected={p.name:digest(p.read_bytes()) for p in agent.iterdir() if p.is_file()}
    schedule=spec['schedule'][2:4]
    small=copy.deepcopy(spec);small['schedule']=schedule
    small['plan_id']=digest(json.dumps({k:v for k,v in small.items() if k!='plan_id'},sort_keys=True,ensure_ascii=False).encode())
    save(run/'comparison_spec.json',small)
    matches=[]
    for index,card in enumerate(schedule):
        dest=run/'matches'/str(index);shutil.copytree(original,dest)
        fake_sidecars(dest,'C02',card['variant'])
        expected={n:digest((agent/n).read_bytes()) for n in spec['base_spec']['agent_files']}
        save(dest/'agent_manifest.json',expected)
        row=dict(check_result(dest,card['color']),**card,candidate='L50',weight_sha256=spec['fixed_weight_sha256'],directory='matches/'+str(index))
        row.update(check_match(dest,row,small['anchors']['C02']))
        row['files_sha256']={str(p.relative_to(dest)):digest(p.read_bytes()) for p in dest.rglob('*') if p.is_file()}
        matches.append(row)
    save(run/'summary.json',dict(plan_id=small['plan_id'],matches=matches,status='fixture_incomplete',error_matches=0))
    report=verify_recovered(run,small)
    assert not report['complete'] and report['completed_matches']==2 and report['performance_samples_added']==0
    reject(verify_recovered,run,spec)
    (run/'helpers/fallback_core.py').write_text('tampered');reject(verify_recovered,run,small)


def main():
    codes,spec,helpers=build()
    with tempfile.TemporaryDirectory() as directory:
        tmp=Path(directory)
        branches=deploy_tests(tmp);core_tests(tmp);installation_test(tmp)
        checked=logs_tests(tmp,spec)
        notebook_tests(tmp,codes,spec,helpers,checked)
        recovery_tests(tmp,spec,helpers,checked)
    assert not any(n in sys.modules for n in ('torch','ray','ASRCAISim1'))
    report=dict(status='passed',plan_id=spec['plan_id'],preimplementation_commit=spec['preimplementation_commit'],
        actual_kaggle_run=False,actual_matches=0,actual_observed_missile_targets_verified=False,
        unchanged_actual_deploy_stub_branches=branches,changed_actual_deploy_stub_branches=2,
        tests=['single target change, tie order, observed own missile exclusion, empty target and other gate preservation',
            'actual deploy body: 18 unchanged branches and 2 changed branches, MWS/history/raw-action/range call checks',
            'missing/stale/nonfinite cache, missing live missile target, getter history/RNG mutation rejected',
            'observation cache refreshed, own raw-double tap, NN/reset/done called once',
            'four archived baseline anchors with synthetic sidecars; unchanged C02 TF1 full/prefix comparison',
            'semantic sidecar corruption rejected after checksum recomputation; conservative 3-second total',
            'four notebook cells and 16 fake processes, constraints/opponent/order and failure persistence',
            'standard-library recovery with helper/base/agent/weight/plan/file hashes; incomplete never complete'],
        note='Synthetic own missile targets copied from truth solely for checker fixtures. No actual TF1 observations, matches, performance improvement or submission compatibility validated.')
    save(HERE/'verification.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
