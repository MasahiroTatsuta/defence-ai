"""ASRCAISim1/torch/Rayなし。実deploy本体をスタブで実行し、4セルをfixture連結する。"""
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

from build_notebook import build,HERE,ROOT,TRACE,ARCHIVE
sys.path.insert(0,str(TRACE))
from trace_io import Recorder,encoded,save
from experiment_runtime import Runtime
from guard_core import Guard,apply_guard,turn_index
from instrument_deploy import instrument
from compare_results import baseline_check,pair_check


def reject(fn,*args):
    try:fn(*args)
    except (AssertionError,ValueError,RuntimeError,TimeoutError,KeyError):return
    raise AssertionError('invalid case accepted')


def view(name='Red/RedF1',time=0,offset=0):
    own=name.split('/')[0]
    friends={f'{own}/{own}E':dict(alive=True,initial_missiles=0,pos=[0.,0.,0.],vel=[0.,0.,0.])}
    for i in range(1,5):friends[f'{own}/{own}F{i}']=dict(alive=True,initial_missiles=4,pos=[130000.+1000*i+offset,0.,0.],vel=[300.,0.,0.])
    return dict(time=time,parent=name,friends=friends,mws_count=0,escort_bearing=math.pi/2,turn_table=[-math.pi/4,0.,math.pi/4],
        enemy_tracks=[],friend_features=[],parent_features=[],observation_mask={},action_mask=[])


def guard_tests():
    v=view();g=Guard();state=random.getstate();plan=g.decide([v],0)
    assert plan['owner']=='Red/RedF1'
    actions=[dict(turn=1,pitch=2,target=0,shotInterval=0,shotThreshold=0)]
    out,why=apply_guard(actions,v,plan);assert out[0]['turn']==2 and actions[0]['turn']==1 and why=='return_to_escort'
    warned=dict(v,mws_count=1);out,why=apply_guard(actions,warned,plan);assert out==actions and why=='mws_priority'
    v['time']=3;v['friends']['Red/RedF2']['pos']=[91000.,0,0]
    assert g.decide([v],3)['owner']=='Red/RedF1' # より近い機が現れても担当維持
    v['time']=6;v['friends']['Red/RedF1']['pos']=[90000.,0,0]
    assert g.decide([v],6)['owner'] is None
    v['time']=9;v['friends']['Red/RedF1']['pos']=[140000.,0,0];v['friends']['Red/RedF2']['pos']=[140000.,0,0]
    assert g.decide([v],9)['owner']=='Red/RedF3'
    v['time']=12;v['friends']['Red/RedF3']['alive']=False
    assert g.decide([v],12)['owner']=='Red/RedF4'
    reject(g.decide,[v],3);g.reset();assert g.owner is None
    v=view();v['friends']['Red/RedF1']['pos']=[120000.,0,0];assert g.decide([v],0)['owner'] is None
    # 観測差・呼出順があっても、同時刻の共有planが1つ。選出元は機体名で決まる。
    views=[view(f'Red/RedF{i}',offset=500*i) for i in range(1,5)]
    views[0]['friends']['Red/RedF3']['pos']=[125000.,0,0]
    g=Guard();plan=g.decide(reversed(views),0);assert plan['owner']=='Red/RedF3'
    owners=[]
    for v in reversed(views):
        assert g.decide(views,0) is plan
        _,reason=apply_guard(actions,v,plan)
        if reason=='return_to_escort':owners.append(v['parent'])
    assert owners==['Red/RedF3']
    for bad in ('nan','escort','fighter'):
        v=view()
        if bad=='nan':v['friends']['Red/RedF1']['pos'][0]=float('nan')
        elif bad=='escort':del v['friends']['Red/RedE']
        else:del v['friends']['Red/RedF4']
        reject(Guard().decide,[v],0)
    assert turn_index(-math.pi/2,[-math.pi/4,0,math.pi/4])==0
    reject(turn_index,float('nan'),[0])
    assert random.getstate()==state


class JSON:
    def __init__(self,value):self.value=value
    def __call__(self):return self.value
    def at(self,key):return JSON(self.value[key])
    def at_p(self,path):
        obj=self.value
        for k in path.strip('/').split('/'):obj=obj[k]
        return JSON(obj)
    def contains_p(self,path):
        try:self.at_p(path);return True
        except KeyError:return False
    def items(self):return ((k,JSON(v)) for k,v in self.value.items())
    def __iter__(self):return iter(JSON(x) for x in self.value)


class Motion:
    def __init__(self,pos=(130000.,0,0),yaw=0):self.position=pos;self.yaw=yaw
    def pos(self):return np.array(self.position)
    def vel(self):return np.array([300.,0,0])
    def dirHtoP(self,v,*args):
        c,s=math.cos(self.yaw),math.sin(self.yaw)
        return np.array([c*v[0]-s*v[1],s*v[0]+c*v[1],v[2]])
    def dirPtoH(self,v,*args):
        c,s=math.cos(self.yaw),math.sin(self.yaw)
        return np.array([c*v[0]+s*v[1],-s*v[0]+c*v[1],v[2]])


class Track:
    def __init__(self,truth='target'):self.truth=truth
    def to_json(self):return dict(truth=self.truth)


class Parent:
    def __init__(self,name,calls,launchable=True):self.name=name;self.calls=calls;self.launchable=launchable
    def getFullName(self):return self.name
    def isAlive(self):return True
    def isLaunchableAt(self,track):self.calls.append('launchable');return self.launchable


class Space:
    def contains(self,a):return isinstance(a,(list,tuple)) and len(a)==1 and isinstance(a[0]['turn'],int) and 0<=a[0]['turn']<3


def deploy_tests(tmp):
    source=(ARCHIVE/'payload/eval/SubmissionAgent/R8ContestPyAgentSample01.py').read_text()
    cls=next(n for n in ast.parse(source).body if isinstance(n,ast.ClassDef) and n.name=='R8ContestPyAgentSample01')
    original=ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='deploy'))],type_ignores=[]))
    patched,counts=instrument(source)
    assert sum(counts.values())==9
    class DummyRecorder:
        ids={'00000000-0000-0000-0000-000000000000':'NO_TARGET'}
    def make(case,calls):
        parent=Parent('Red/RedF1',calls,case!='launchable')
        def get_time():calls.append('time');return 100.
        m=types.SimpleNamespace(getTime=get_time,getEpoch=lambda:0.,getElapsedTime=lambda:0.)
        missiles=[dict(isAlive=True,hasLaunched=True)]*(4 if case=='simultaneous' else 0)
        info=types.SimpleNamespace(lastShotTimes={'target':98. if case=='interval' else 0.},velRecovery=False,dstAlt=0.)
        agent=types.SimpleNamespace(parents={'0':parent},lastTrackInfo=[] if case=='track' else [Track()],manager=m,
            use_action_mask=False,raise_when_invalid_action=True,last_action_dim=10,actionInfos={'Red/RedF1':info},
            ourMotion=[Motion()],ourObservables=[JSON({'weapon':{'missiles':missiles}})],mws=[[]],turnTable=[-.5,0.,.5],
            evasion_turnTable=[-.5,0,.5],use_override_evasion=case!='evasion_off',dstAz_relative=True,no_vertical_maneuver=False,
            use_altitude_command=False,pitchTable=[0,.1],always_maxAB=True,minimumV=150,minimumRecoveryV=180,
            minimumRecoveryDstV=200,use_Rmax_fire=True,shotIntervalTable=[5.,10.],shotThresholdTable=[.5,.8],maxSimulShot=4,
            observables={'Red/RedF1':{}},getFullName=lambda:'agent')
        for name in ('extractFriendObservables','extractFriendMissileObservables','extractEnemyMissileObservables'):setattr(agent,name,lambda:None)
        if case in ('warning','evasion_off'):agent.mws=[[types.SimpleNamespace(dir=lambda:np.array([1.,0,0]))]]
        return agent
    for index,case in enumerate(('none','track','launchable','simultaneous','range','interval','fire','warning','evasion_off')):
        action=[dict(turn=1,pitch=0,target=0 if case=='none' else 1,shotInterval=0,shotThreshold=0)]
        outputs=[];logs=[];rng=random.getstate()
        dest=tmp/f'deploy{index}';dest.mkdir();runtime=Runtime(dest,'A',DummyRecorder())
        runtime.views['agent']=view();runtime.after_policy(action,False,'agent',Space())
        for tree in (original,patched):
            calls=[];agent=make(case,calls)
            def norm(*args):calls.append('range');return .9 if case=='range' else .1
            ns=dict(np=np,cos=math.cos,sin=math.sin,atan2=math.atan2,Track3D=Track,calcRNorm=norm,_guard_runtime=runtime)
            exec(compile(tree,'<actual deploy with stubs>','exec'),ns);ns['deploy'](agent,copy.deepcopy(action))
            info=vars(agent.actionInfos['Red/RedF1']).copy();info['target']=info['target'].to_json()
            outputs.append(encoded(dict(info=info,last=agent.last_action_obs,observables=agent.observables)));logs.append(calls)
        assert outputs[0]==outputs[1] and logs[0]==logs[1],case
        assert random.getstate()==rng
        gates=runtime.pending['agent']['gates'];assert gates['fire_accepted']==(case in ('fire','warning','evasion_off'))
        if case=='none':assert 'launchable' not in gates and 'r_norm' not in gates
        if case=='range':assert 'interval_ok' not in gates
        runtime.flush(0,{'agent':action})
        # 全戦闘機が失われても護衛だけで試合は継続し得る。空の自軍行動も記録する。
        runtime.flush(3,{'agent':None,'opponent':{'turn':0}})
        reject(runtime.flush,6,{'agent':action})
        report=runtime.close(True)
        raw=gzip.open(dest/'decisions.jsonl.gz','rb').read();assert hashlib.sha256(raw).hexdigest()==report['sha256']
    # 本体と同じ水平座標変換を呼ぶ観測adapterを、鏡映した赤青で確認。
    for own,yaw in [('Red',0.),('Blue',math.pi)]:
        name=f'{own}/{own}F1';sign=1 if own=='Red' else -1
        names=[name,f'{own}/{own}E']+[f'{own}/{own}F{i}' for i in (2,3,4)]
        data={n:dict(isAlive=True,spec={'weapon':{'numMsls':0 if n.endswith('E') else 4}}) for n in names}
        motions=[Motion((sign*130000.,0,0),yaw),Motion((sign*130000.,sign*200000.,0))]+[Motion((sign*140000.,0,0))]*3
        parent=Parent(name,[]);parent.observables=JSON({'shared':{'fighter':data}})
        agent=types.SimpleNamespace(parents={'0':parent},maxFriendNum=4,dstAz_relative=True,ourMotion=motions,
            ourObservables=[JSON(data[n]) for n in names],mws=[[]],turnTable=np.array([-.5,0,.5]),lastTrackInfo=[Track()],
            manager=types.SimpleNamespace(getElapsedTime=lambda:0.),getFullName=lambda:'agent')
        dest=tmp/f'obs{own}';dest.mkdir();rt=Runtime(dest,'B',DummyRecorder())
        obs=dict(friend=np.zeros((4,3)),parent=np.zeros((1,3)),observation_mask={},action_mask=[])
        before=encoded(obs);rt.observe(agent,obs);assert encoded(obs)==before
        assert math.isclose(rt.views['agent']['escort_bearing'],math.pi/2)
        rt.after_policy([dict(turn=1)],False,'agent',Space());assert rt.pending['agent']['applied_action'][0]['turn']==2
        reject(rt.after_policy,[dict(turn=1)],False,'agent',Space())
        rt.reset_policy();assert rt.guard.owner is None and not rt.pending
        rt.close(False)


def execute(code,ns):
    with contextlib.redirect_stdout(io.StringIO()):exec(code,ns)


def notebook_tests(tmp,codes,spec):
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3'
    off=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_offline_20260923T152033Z_14d16c'
    inputs=tmp/'input';bundle=inputs/'bundle';bundle.mkdir(parents=True);source=prep/'submission_runtime_bundle'
    for n in ('payload','helpers','bundle_manifest.json'):(bundle/n).symlink_to(source/n)
    zipname='learner50_20260923_candidate.zip';(bundle/zipname).symlink_to(ROOT/'submissions'/zipname)
    work=tmp/'work';work.mkdir()
    code=codes[0].replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("find_inputs('/kaggle/input',",f'find_inputs({str(inputs)!r},')
    runtime=types.ModuleType('runtime');runtime.save=save;runtime.run=lambda *a,**kw:None
    with patch.dict(sys.modules,{'runtime':runtime}),patch('socket.create_connection',side_effect=OSError('fixture offline')):
        ns={};execute(code,ns)
    assert ns['state']['planned_matches']==24
    calls=[]
    def fake(command,logfile,**kwargs):
        logfile.write_text('fixture only\n');assert kwargs['deadline']==ns['DEADLINE']
        if command[1].endswith('restore_runtime.py'):return .1
        if command[1:3]==['-m','pip']:return .1
        if command[1].endswith('check_runtime.py'):
            shutil.copy2(off/'environment.json',Path(command[2]));return .1
        dest=Path(command[2]);seed=command[3];variant=command[4];color=command[command.index('--color')+1]
        assert command[1].endswith('compare_validate.py') and kwargs['timeout']==600
        assert kwargs['env']['PYTHONHASHSEED']==seed
        assert command[command.index('--time-out')+1]=='3.0' and command[command.index('--memory-limit')+1]=='7.5'
        src=ARCHIVE/f'matches/{seed}_{color}_0'
        shutil.copytree(src/'0',dest/'0')
        for name in ('metrics.json','trace_manifest.json','rng_initial.json'):shutil.copy2(src/name,dest/name)
        steps=json.loads((dest/'trace_manifest.json').read_text())['steps']
        save(dest/'decision_manifest.json',dict(completed=True,variant=variant,frames=steps,uncompressed_bytes=30,
            sha256='fixture',policy_calls=steps*4,return_actions=10 if variant=='B' else 0,
            changed_actions=5 if variant=='B' else 0,mws_priority_actions=0,canonicalization_version=2))
        calls.append((variant,seed,color));return .1
    ns['run']=fake;execute(codes[1],ns);execute(codes[2],ns);execute(codes[3],ns)
    assert ns['state']['status']=='comparison_complete_pending_recovery'
    assert len(ns['state']['matches'])==24 and len(ns['state']['reproducibility'])==12 and len(ns['state']['baseline_checks'])==8
    assert [x[0] for x in calls]==['A']*8+['B']*8+['C']*8 and ns['state']['guard_effect_exercised']
    reject(execute,codes[3],ns)
    for mode in ('baseline','decision','error','budget'):
        ns['OUT']=tmp/mode;ns['OUT'].mkdir();ns['DEADLINE']=time.monotonic()+(1 if mode=='budget' else 10800)
        ns['state']=dict(status='ready_to_evaluate',matches=[],error_matches=0,active_match=None)
        def failed(command,logfile,**kwargs):
            dest=Path(command[2])
            if mode=='error' and dest.name.endswith('_1'):raise RuntimeError('fixture failure')
            answer=fake(command,logfile,**kwargs)
            if mode=='baseline':
                p=dest/'trace_manifest.json';d=json.loads(p.read_text());d['trace_sha256']='wrong';save(p,d)
            if mode=='decision' and dest.name.endswith('_1'):
                p=dest/'decision_manifest.json';d=json.loads(p.read_text());d['sha256']='wrong';save(p,d)
            return answer
        ns['run']=failed;reject(execute,codes[3],ns)
        if mode=='baseline':assert ns['state']['status']=='baseline_mismatch' and len(ns['state']['matches'])==1
        elif mode=='decision':assert ns['state']['status']=='reproducibility_failed' and len(ns['state']['matches'])==2
        elif mode=='error':assert ns['state']['error_matches']==1 and len(ns['state']['matches'])==1
        else:assert ns['state']['error_matches']==0 and not ns['state']['matches']
        assert json.loads((ns['OUT']/'summary.json').read_text())['status']==ns['state']['status']
    for key,expected in spec['baseline'].items():assert baseline_check(ARCHIVE/f'matches/{key}_0',expected)


def installation_tests():
    from experiment_runtime import install
    for variant in ('A','B','C'):
        events=[]
        original_observation={'fixture':'unchanged'}
        class Agent:
            def makeObs(self):return original_observation
        class Policy:
            def reset(self):self.hidden={};events.append('original_reset')
            def step(self,observation,reward,done,info,name,obs_space,action_space):
                assert observation is original_observation
                events.append('original_step');return None if done else [dict(turn=1)]
        module=types.ModuleType('SubmissionAgent');agent_module=types.ModuleType('SubmissionAgent.R8ContestPyAgentSample01')
        agent_module.__file__=str(ARCHIVE/'payload/eval/SubmissionAgent/R8ContestPyAgentSample01.py')
        agent_module.R8ContestPyAgentSample01=Agent;module.CpuPolicy=Policy
        module.getUserAgentModelConfig=lambda args=None:dict(use_override_evasion=True,unchanged=42)
        runtime=types.SimpleNamespace(variant=variant,
            observe=lambda agent,obs:events.append(('observed',obs is original_observation)),
            reset_policy=lambda:events.append('runtime_reset'),
            after_policy=lambda action,done,name,space:action)
        with patch.dict(sys.modules,{'SubmissionAgent':module,'SubmissionAgent.R8ContestPyAgentSample01':agent_module}):
            install(runtime)
            assert Agent().makeObs() is original_observation
            policy=Policy();policy.reset()
            assert policy.step(original_observation,0,False,None,'agent',None,None)==[dict(turn=1)]
            assert policy.step(original_observation,0,True,None,'agent',None,None) is None
            assert module.getUserAgentModelConfig()==dict(use_override_evasion=variant!='C',unchanged=42)
        assert events[:3]==[('observed',True),'original_reset','runtime_reset']


def wrapper_tests(tmp):
    # 前回実行済みwrapperの偽ASRC/torch fixtureを再利用し、追加接続だけ検証。
    import compare_validate
    text=(TRACE/'verify_local.py').read_text()
    old="['trace_validate.py',str(dest),'123']"
    assert text.count(old)==1
    text=text.replace(old,"['compare_validate.py',str(dest),'123','B']")
    ns={'__name__':'old_fixture_definitions','__file__':str(TRACE/'verify_local.py')}
    exec(compile(text,'<old fixture>','exec'),ns)
    ns['trace_validate']=compare_validate
    events=[]
    class FixtureRuntime:
        def __init__(self,dest,variant,recorder):assert variant=='B';events.append('init')
        def flush(self,t,actions):assert t==0 and actions=={'Red_agent':{'turn':1}};events.append('flush')
        def close(self,completed):assert completed;events.append('close')
    def installed(runtime):events.append('install');return {'fixture':1}
    with patch('experiment_runtime.Runtime',FixtureRuntime),patch('experiment_runtime.install',installed):
        ns['wrapper_fixture'](tmp)
    assert events==['init','install','flush','close']


def main():
    codes,spec=build();guard_tests();installation_tests()
    with tempfile.TemporaryDirectory() as directory:
        tmp=Path(directory);deploy_tests(tmp);wrapper_tests(tmp);notebook_tests(tmp,codes,spec)
    assert not any(k=='torch' or k=='ray' or k=='ASRCAISim1' for k in sys.modules)
    print('PASS: guard uniqueness/hysteresis/death/reset/MWS; actual deploy AST equivalence and call counts for 9 branches; observation adapter/Red-Blue rotation; gzip; real baseline hashes; 4-cell/24-match fixtures and failure gates. No torch/Ray/simulator loaded.')


if __name__=='__main__':main()
