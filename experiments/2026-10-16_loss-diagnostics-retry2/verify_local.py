"""stdlib/実ZIPのAST/ASRCスタブだけ。モデル・numpy・torch・Ray・nativeを読込まない。"""
import ast
import base64
import copy
import gzip
import math
from pathlib import Path
import struct
import sys
import tempfile
import types
import importlib.util
import shutil
from types import SimpleNamespace as NS
from unittest.mock import patch
import zipfile

from evidence import Budget, Stream, digest, encoded, read, rows, save, sha
from native_hooks import NativeHooks, deploy_tree
from shadow import Assignment, choose_turn, entry_time, nr1
from verify_pair import verify_pair, compare_stream
from diagnose import diagnose, select_branch
from logits_check import inspect

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
TESTS=[]


def test(fn): TESTS.append(fn); return fn


def rejects(fn):
    try: fn()
    except (AssertionError,ValueError,RuntimeError,KeyError,FileNotFoundError,TypeError): return
    raise AssertionError('異常系を受理した')


def view(asset='F1',team='Red',time=0.,epoch=1.):
    friends={n:dict(alive=True,initial_missiles=4,remaining_missiles=4,pos=[p,0.,0.],vel=[250.,0.,0.])
             for n,p in [('F1',0.),('F2',10000.),('F3',-10000.),('F4',-20000.)]}
    friends['E']=dict(alive=True,initial_missiles=0,remaining_missiles=0,pos=[0.,0.,0.],vel=[0.,0.,0.])
    return dict(time=time,epoch=epoch,team=team,asset=asset,friends=friends,
        tracks=[dict(index=0,id='opaque',pos=[50000.,1000.,0.],vel=[0.,0.,0.],crs='local')],
        crs='local',minimum_v=150.,mws_count=0,turn_table=[-math.pi/4,0.,math.pi/4])


def populated(order=('F1','F2','F3','F4'),team='Red',**kwargs):
    a=Assignment()
    for name in order: a.observe(view(name,team,**kwargs))
    return a


@test
def native_epoch_view_contract():
    # getEpochはEpoch。toTT(Time)はstaticであり、引数なしでは呼べない。
    class Epoch:
        origin = NS(value=123456.75)
        @staticmethod
        def toTT(t): raise AssertionError('Epoch conversion must not be called')
    class Obs:
        def contains_p(self, path): return path in ('/spec/weapon/numMsls','/weapon/remMsls')
        def at_p(self, path): return lambda:4
        def at(self, key): assert key=='isAlive'; return lambda:True
    names=['F1','F2','F3','F4','E']
    parent=NS(getFullName=lambda:'F1',getTeam=lambda:'Red',
        observables=NS(at_p=lambda path:{n:{} for n in names if n!='F1'}))
    motion=NS(pos=lambda:[0.,0.,0.],vel=lambda:[250.,0.,0.],to_json=lambda:{'crs':'local'})
    agent=NS(parents={'0':parent},ourMotion=[motion]*5,ourObservables=[Obs() for _ in names],
        manager=NS(getElapsedTime=lambda:0.,getEpoch=lambda:Epoch()),lastTrackInfo=[],
        minimumV=150.,mws=[[]],turnTable=[0.])
    hooks=NativeHooks(True,None,None)
    actual=hooks.l50_view(agent)
    assert actual['epoch']==123456.75 and list(actual['friends'])==names
    assert all(actual['friends'][n]['initial_missiles']==4 for n in names)
    with zipfile.ZipFile(ROOT/'zip_data/simulator_dist_v1.1.0.zip') as z:
        header=z.read('simulator/include/SimulationManager.h').decode()
        system=z.read('simulator/include/TimeSystem.h').decode()
        binding=z.read('simulator/src/TimeSystem.cpp').decode()
    assert 'Epoch getEpoch() const' in header
    assert 'Time origin;' in system and 'TT換算での原点時刻' in system
    assert 'DEF_READWRITE(Epoch,origin)' in binding and 'DEF_STATIC_FUNC(Epoch,toTT)' in binding


@test
def geometry():
    assert entry_time([60001.,0.],[-1.,0.])==1.
    assert entry_time([60000.,0.],[1.,0.])==0.
    assert entry_time([60001.,0.],[1.,0.]) is None
    assert entry_time([60001.,0.],[0.,0.]) is None
    assert entry_time([60120.,0.],[-1.,0.])==120.
    assert entry_time([60121.,0.],[-1.,0.]) is None
    assert entry_time([2.,1.],[-1.,0.],radius=1.)==2.
    assert entry_time([2.,2.],[-1.,0.],radius=1.) is None
    rejects(lambda:entry_time([math.nan,0.],[1.,0.]))
    rejects(lambda:entry_time([1e300,0.],[1e300,0.]))
    assert choose_turn(1,0.,[-1.,1.])==1
    assert choose_turn(2,0.,[-1.,1.,3.])==0
    assert choose_turn(0,math.pi-.01,[-math.pi+.01,0.])==0


@test
def assignment_order_and_mws():
    a,b=populated(),populated(('F4','F2','F1','F3'))
    assert a.decide('Red')==b.decide('Red') and a.decide('Red')['assigned']=='F2'
    action=[dict(turn=1,target=0)]
    original=copy.deepcopy(action)
    outputs=[a.propose(view(n),action,lambda delta:[-delta[1],delta[0],0.]) for n in ('F1','F2','F3','F4')]
    assert sum(o['changed'] for o in outputs)==1 and action==original
    v=view('F2');v['mws_count']=1
    assert a.propose(v,action,lambda _:1/0)['reason']=='mws_priority'
    assert not a.propose(view('F1'),action,lambda _:1/0)['changed']
    assert a.decide('Red')['assigned']=='F2'


@test
def epochs_teams_and_dead():
    a=populated(); plan=a.decide('Red')
    for n in ('F1','F2','F3','F4'): a.observe(view(n,'Blue'))
    assert a.decide('Red')==plan and a.decide('Blue')['assigned']=='F2'
    for n in ('F1','F2','F3','F4'): a.observe(view(n,time=3.))
    assert a.last['Red']==(1.,3.) and len(a.views['Blue'])==4
    a.observe(view(time=0.)); assert len(a.views['Red'])==1
    rejects(lambda:a.decide('Red'))
    a.reset(); assert not a.views and not a.latched
    a=Assignment()
    for n in ('F1','F3','F4'):
        v=view(n);v['friends']['F2'].update(alive=False,pos=None,vel=None);a.observe(v)
    assert a.decide('Red')['assigned']!='F2'
    a=Assignment()
    for n in ('F1','F2','F3','F4'):
        v=view(n);v['friends']['E'].update(alive=False,pos=None,vel=None);a.observe(v)
    assert a.decide('Red')['reason']=='escort_dead'


@test
def malformed_views():
    a=Assignment();a.observe(view());rejects(lambda:a.observe(view()))
    a=populated();a.views['Red']['F1']['tracks'][0]['true_role']='escort';rejects(lambda:a.decide('Red'))
    a=populated();a.views['Red']['F3']['crs']='other';rejects(lambda:a.decide('Red'))
    a=populated();a.views['Red']['F1']['friends']['F1']['initial_missiles']=0;rejects(lambda:a.decide('Red'))
    v=view();v['friends']['F1']['pos'][0]=math.inf;rejects(lambda:Assignment().observe(v))


@test
def normalized_range_rule():
    c=[dict(target=1,raw_rnorm=.3,all_pass=True),dict(target=2,raw_rnorm=.3,all_pass=True)]
    assert not nr1(2,c)['changed'] and not nr1(0,c)['changed']
    c[1]['raw_rnorm']=.30000000000000004
    assert nr1(2,c)['proposed_target']==1  # float32なら同値になる差もraw doubleで保持。
    c[0]['all_pass']=False;assert not nr1(2,c)['changed']
    c[0]['all_pass']=True;c[1]['all_pass']=False;assert not nr1(2,c)['changed']
    c=[dict(target=3,raw_rnorm=.4,all_pass=True),dict(target=2,raw_rnorm=.2,all_pass=True),dict(target=1,raw_rnorm=.2,all_pass=True)]
    assert nr1(3,c)['proposed_target']==1
    c[0]['raw_rnorm']=math.nan;rejects(lambda:nr1(3,c))


class Track:
    def __init__(self,truth='nil'):self.truth=truth
    def to_json(self):return {'truth':self.truth}
    def __eq__(self,other):return isinstance(other,Track) and self.truth==other.truth


def shot_fixture(target=1,launchable=True,rnorm=.4,flying=0,last=0.,now=100.):
    calls=[]
    class Obs:
        def contains_p(self,key):return flying > 0
        def at_p(self,key):return [NS(at=lambda _:lambda:True) for _ in range(flying)]
    parent=NS(getFullName=lambda:'F1',isAlive=lambda:True)
    def launch(t):calls.append(('launchable',t.truth));return launchable
    parent.isLaunchableAt=launch
    motion=NS(vel=lambda:[250.,0.,0.],dirHtoP=lambda v,*args:v)
    info=NS(lastShotTimes={'A':last},dstAlt=10000.)
    a=NS(parents={'0':parent},getFullName=lambda:'native-agent',use_action_mask=False,raise_when_invalid_action=False,
        ourMotion=[motion],ourObservables=[Obs()],mws=[[]],actionInfos={'F1':info},last_action_dim=9,
        turnTable=[0.],use_override_evasion=True,dstAz_relative=True,no_vertical_maneuver=True,
        always_maxAB=True,minimumV=150.,minimumRecoveryV=180.,use_Rmax_fire=True,
        shotIntervalTable=[10.],shotThresholdTable=[.5],maxSimulShot=2,lastTrackInfo=[Track('A'),Track('B')],
        manager=NS(getTime=lambda:now,getEpoch=lambda:0.),observables={'F1':{}},use_altitude_command=False)
    for name in ('extractFriendObservables','extractFriendMissileObservables','extractEnemyMissileObservables'):
        setattr(a,name,lambda:None)
    action=[dict(turn=0,target=target,shotInterval=0,shotThreshold=0)]
    def calc(*args):calls.append(('rnorm',args[2].truth));return rnorm
    namespace=dict(np=NS(zeros=lambda shape,**kw:[0.]*shape[0],float32=float,array=lambda v:list(v),
        linalg=NS(norm=lambda v:math.sqrt(sum(x*x for x in v))),inf=math.inf),
        sin=math.sin,cos=math.cos,atan2=math.atan2,calcRNorm=calc,Track3D=Track)
    return a,action,calls,namespace


def deploy_source():
    with zipfile.ZipFile(ROOT/'submissions/learner50_20261014_candidate.zip') as z:return z.read('R8ContestPyAgentSample01.py').decode()


@test
def actual_zip_deploy_short_circuit():
    source=deploy_source(); tree,counts=deploy_tree(source)
    cls=next(n for n in ast.parse(source).body if isinstance(n,ast.ClassDef) and n.name=='R8ContestPyAgentSample01')
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
    baseline=ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[]))
    cases=[dict(target=0),dict(target=7),dict(launchable=False),dict(flying=2),dict(rnorm=.6),dict(last=95.),dict(last=0.)]
    for kwargs in cases:
        a,action,calls,namespace=shot_fixture(**kwargs)
        exec(compile(baseline,'ZIP#unmodified','exec'),namespace);namespace['deploy'](a,action)
        b,act,other_calls,ns=shot_fixture(**kwargs)
        hooks=NativeHooks.__new__(NativeHooks);hooks.pending={'native-agent':dict(gates={})};ns['_diag']=hooks
        exec(compile(tree,'ZIP#tapped','exec'),ns);ns['deploy'](b,act)
        assert calls==other_calls, (kwargs,calls,other_calls)
        assert a.actionInfos['F1'].__dict__==b.actionInfos['F1'].__dict__
        assert a.last_action_obs==b.last_action_obs and a.observables==b.observables and act==action
        gates=hooks.pending['native-agent']['gates']
        assert gates['fire_accepted']==a.actionInfos['F1'].launchFlag
        if kwargs.get('target')==0:assert 'launchable' not in gates and 'range_ok' not in gates
        if kwargs.get('last')==95.:assert gates['interval_ok'] is False
    rejects(lambda:deploy_tree(source.replace('flyingMsls<self.maxSimulShot','flyingMsls<=self.maxSimulShot')))


@test
def alternative_queries_and_history():
    a,action,calls,_=shot_fixture()
    a.action_mask=[{'target':[1,1,1]}];a.maxEnemyNum=5
    row=dict(raw_rnorm={'0':.4,'1':.2},gates=dict(fire_accepted=True,r_norm=.4,flying_missiles=0))
    hooks=NativeHooks.__new__(NativeHooks)
    before=copy.deepcopy(a.actionInfos['F1'].lastShotTimes)
    c=hooks.nr_candidates(a,action,{'B':95.},row)
    assert calls==[('launchable','B')] and c[0]['all_pass'] and not c[1]['all_pass']
    assert a.actionInfos['F1'].lastShotTimes==before
    calls.clear();c=hooks.nr_candidates(a,action,{'B':80.},row)
    assert c[1]['all_pass'] and nr1(1,c)['proposed_target']==2 and calls==[('launchable','B')]
    row['raw_rnorm']['0']=.4000000000000001;rejects(lambda:hooks.nr_candidates(a,action,{},row))


@test
def actual_zip_raw_cache_before_float32():
    source=deploy_source()
    fn=next(n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.FunctionDef) and n.name=='makeFriendEnemyRelativeStateObservation')
    module=types.ModuleType('fixture_range_module');calls=[];raw=.30000000000000004
    class Float32List(list):
        def __setitem__(self,index,value):super().__setitem__(index,struct.unpack('<f',struct.pack('<f',value))[0])
    def rnorm(*args):calls.append(args[2].truth);return raw
    module.__dict__.update(np=NS(zeros=lambda shape,**kwargs:Float32List([0.]*shape[0]),float32=float),
        PhysicalAssetAccessor=object,nljson=object,MotionState=object,Track3D=object,
        calcRHead=lambda *a:20000.,calcRTail=lambda *a:10000.,calcRNorm=rnorm)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'ZIP#raw-range','exec'),module.__dict__)
    cls=type('FixtureAgent',(),dict(makeFriendEnemyRelativeStateObservation=module.makeFriendEnemyRelativeStateObservation))
    own,other=object(),object();a=cls();a.ourMotion=[own];a.lastTrackInfo=[Track('A'),Track('B')]
    a.getFullName=lambda:'agent';a.friend_enemy_relative_dim=3;a.use_our_missile_range=True;a.use_their_missile_range=False;a.horizontalNormalizer=1000.
    hooks=NativeHooks.__new__(NativeHooks);hooks.range_context=None;hooks.raw={}
    hooks.install_raw_cache(cls,module)
    output=a.makeFriendEnemyRelativeStateObservation(None,None,own,a.lastTrackInfo[0])
    a.makeFriendEnemyRelativeStateObservation(None,None,other,a.lastTrackInfo[1])
    assert hooks.raw=={'agent':{'0':raw}} and output[2]!=raw and calls==['A','B']
    assert hooks.range_context is None


@test
def logits_and_stream_bounds():
    mapping=dict(forbidden=[False,True],slots=[{},{}])
    assert inspect([0.,-math.inf],mapping,[0.])['valid']
    for bad in ([math.nan,-math.inf],[math.inf,-math.inf],[-math.inf,-math.inf],[0.,math.inf]):
        assert not inspect(bad,mapping,[0.])['valid']
    assert not inspect([0.,-math.inf],mapping,[math.nan])['valid']
    with tempfile.TemporaryDirectory() as t:
        p=Path(t);s=Stream(p/'s.gz',Budget(p,limit=50,reserve=0));s.write({'a':1})
        rejects(lambda:s.write({'a':'x'*100}));manifest=s.close()
        assert list(rows(p/'s.gz'))==[{'a':1}] and manifest['rows']==1
        from verify_pair import stream_check
        stream_check(p,manifest)
        manifest['sha256']='bad';rejects(lambda:stream_check(p,manifest))


def fixture(dest,variant,card=None):
    dest.mkdir();card=card or dict(phase='cold_prefix',pair_id='fixture_H4',seed=26101501,focal='H4',opponent='BenchMark',color='Red')
    card=dict(card,variant=variant)
    save(dest/'card.json',card)
    save(dest/'track_ids_final.json',{'red-track':'F1','enemy-track':'Enemy'})
    save(dest/'truth_roles.json',{'F1':'fighter','Escort':'escort','Enemy':'fighter','EnemyEscort':'escort'})
    budget=Budget(dest,reserve=0)
    common=Stream(dest/'common.jsonl.gz',budget)
    common.write(dict(kind='policy',policy_kind='H4',time=0.,agent='agent',done=False,action_is_none=False,action_sha256='same'))
    common_manifest=common.close()
    s=Stream(dest/'decisions.jsonl.gz',budget)
    if variant=='recorded':s.write(dict(kind='H4',time=0.,agent='agent',team='Red',asset='F1',
        original_action={'turn':0},applied_action={'turn':0},estimated_escort_id=None,H4_waypoint_shadow={}))
    dm=s.close()
    s=Stream(dest/'truth_events.jsonl.gz',budget);em=s.close()
    fighters={'F1':dict(team='Red',alive=True,remaining_missiles=4),
        'Escort':dict(team='Red',alive=True,remaining_missiles=0),
        'Enemy':dict(team='Blue',alive=True,remaining_missiles=4),
        'EnemyEscort':dict(team='Blue',alive=True,remaining_missiles=0)}
    s=Stream(dest/'trace.jsonl.gz',budget)
    s.write(dict(kind='reset',state=dict(time=0.,fighters=fighters)))
    s.write(dict(kind='step',state=dict(time=1.,fighters=fighters)));tm=s.close()
    save(dest/'trace_manifest.json',dict(initial_state_sha256='initial',config_sha256='config',steps=1,frames=2))
    save(dest/'truth_manifest.json',dict(completed=True,events=em))
    save(dest/'metrics.json',dict(card=card,completed=True,failure=None,shadow_only=True,pending_deploy_records=0,
        python_version=[3,10,12],python_executable=sys.executable,worker_session='fixture-not-native',
        peak_rss_bytes=100000,cpu_affinity=[0,1,2,3],cpu_identity={'model name':['fake'],'flags':['fake']},
        torch_config='fixture',initial_rng='same',final_rng='same',includes_first_model_load=True,model_warmup=False,
        torch_threads=1,torch_interop_threads=1,deterministic_algorithms=False,
        seed=card['seed'],distribution_version='1.1.0',
        team_action_seconds={'Red':[.1],'Blue':[.1]},conservative_team_seconds={'Red':[.2],'Blue':[.2]},streams=[common_manifest,dm]))
    (dest/'match.log').write_text('fixture only, not native\n')


@test
def neutral_checker_negative_controls():
    with tempfile.TemporaryDirectory() as t:
        a,b=Path(t)/'reference',Path(t)/'recorded';fixture(a,'reference');fixture(b,'recorded')
        assert verify_pair(a,b)['status']=='passed'
        metrics=read(b/'metrics.json');before=copy.deepcopy(metrics)
        for field,value in [('final_rng','different'),('worker_session','other CPU session'),('cpu_identity',{'model name':['other'],'flags':['fake']}),
                            ('conservative_team_seconds',{'Red':[3.01],'Blue':[.1]}),('pending_deploy_records',1),('completed',False)]:
            metrics=copy.deepcopy(before);metrics[field]=value;save(b/'metrics.json',metrics)
            rejects(lambda:verify_pair(a,b))
        save(b/'metrics.json',before)
        (b/'match.log').write_text('TimeOut');rejects(lambda:verify_pair(a,b));(b/'match.log').write_text('fixture')
        with gzip.open(b/'common.jsonl.gz','ab') as f:f.write(encoded({'kind':'extra'})+b'\n')
        rejects(lambda:verify_pair(a,b))


@test
def stream_uuid_and_exact_float():
    with tempfile.TemporaryDirectory() as t:
        a,b=Path(t)/'a',Path(t)/'b';a.mkdir();b.mkdir()
        for d,uid in [(a,'uuid-a'),(b,'uuid-b')]:
            save(d/'track_ids_final.json',{uid:'same-asset'})
            s=Stream(d/'x.gz',Budget(d,reserve=0));s.write({'target':uid,'value':.3});s.close()
        assert compare_stream(a,b,'x.gz')==1
        (b/'x.gz').unlink();s=Stream(b/'x.gz',Budget(b,reserve=0));s.write({'target':'uuid-b','value':.30000000000000004});s.close()
        rejects(lambda:compare_stream(a,b,'x.gz'))


@test
def support_branch_no_scores():
    reports=[dict(LI1_support_events=[dict(opponent='H4',color='Red'),dict(opponent='H4',color='Blue')],
                  NR1_support_events=[dict(opponent='BenchMark',color='Red'),dict(opponent='BenchMark',color='Blue')])]
    assert select_branch(reports)['supported_branch']=='LI1'
    reports[0]['LI1_support_events'].pop();assert select_branch(reports)['supported_branch']=='NR1'
    reports[0]['NR1_support_events'].pop();assert select_branch(reports)['supported_branch'] is None


def replace_stream(dest,name,data):
    (dest/name).unlink(missing_ok=True)
    s=Stream(dest/name,Budget(dest,reserve=0))
    for row in data:s.write(row)
    return s.close()


def l50_rows():
    assignment=populated();answer=[]
    for n in ('F1','F2','F3','F4'):
        v=view(n);action=[dict(turn=1,target=0)]
        answer.append(dict(kind='L50',agent=n,asset=n,team='Red',time=0.,view=v,
            original_action=action,applied_action=copy.deepcopy(action),gates={'fire_accepted':False},
            not_evaluated=['target_requested','track_available','launchable','simultaneous_ok','r_norm','range_ok','elapsed_since_shot','interval_ok'],
            LI1=assignment.propose(v,action,lambda delta:[-delta[1],delta[0],0.]),
            NR1_candidates=[],NR1=nr1(0,[])))
    return answer


@test
def replay_li1_and_missing_decision():
    from verify_pair import check_shadows
    with tempfile.TemporaryDirectory() as t:
        dest=Path(t);data=l50_rows()
        replace_stream(dest,'decisions.jsonl.gz',data)
        replace_stream(dest,'common.jsonl.gz',[dict(kind='policy',time=0.,agent=n,done=False,action_is_none=False,
            policy_kind='L50',forward={'valid':True,'hidden_elements':512}) for n in ('F1','F2','F3','F4')])
        assert check_shadows(dest)['LI1_changes']==1
        changed=copy.deepcopy(data);changed[1]['LI1']['proposed_turn']=0
        replace_stream(dest,'decisions.jsonl.gz',changed);rejects(lambda:check_shadows(dest))
        replace_stream(dest,'decisions.jsonl.gz',data[:-1]);rejects(lambda:check_shadows(dest))


@test
def posthoc_support_and_strict_before_launch():
    with tempfile.TemporaryDirectory() as t:
        dest=Path(t)/'recorded';fixture(dest,'recorded',dict(phase='neutrality',pair_id='fixture',seed=1,focal='L50',opponent='H4',color='Red'))
        data=l50_rows();replace_stream(dest,'decisions.jsonl.gz',data)
        save(dest/'track_ids_final.json',{'opaque':'Enemy','target-escort':'Escort'})
        events=[dict(kind='Shot',time=1.,team='Blue',shooter='Enemy',missile='M1',target='target-escort')]
        replace_stream(dest,'truth_events.jsonl.gz',events)
        report=diagnose(dest)
        assert len(report['LI1_support_events'])==1 and report['LI1_support_events'][0]['asset']=='F2'
        assert all(r['category']=='seen_not_selected' for r in report['first_hostile_escort_launch'][0]['decisions'])
        events[0]['time']=0.;replace_stream(dest,'truth_events.jsonl.gz',events)
        assert not diagnose(dest)['LI1_support_events']
        replace_stream(dest,'truth_events.jsonl.gz',[])
        assert diagnose(dest)['first_hostile_escort_launch'][0]['category']=='no_corresponding_launch'


@test
def native_callback_shapes():
    import truth
    with tempfile.TemporaryDirectory() as t:
        dest=Path(t);handlers={}
        class Fighter: pass
        f=Fighter();f.nextMsl=1;f.getTeam=lambda:'Blue';f.getFullName=lambda:'Enemy'
        f.target=Track('target-id');missile=NS(getFullName=lambda:'M1',getTeam=lambda:'Blue');f.missiles=[lambda:missile]
        controller=NS(parent=lambda:f)
        objects={'controller':controller,'missile':missile,'fighter':f}
        core=types.ModuleType('ASRCAISim1.core');core.Fighter=Fighter;core.Missile=type('Missile',(),{})
        core.Entity=NS(from_json=lambda key:objects[key])
        manager=NS(getElapsedTime=lambda:1.,getRuler=lambda:lambda:NS(manager=NS(addEventHandler=lambda key,fn:handlers.update({key:fn}))))
        class Recorder:
            def __init__(self,*args):pass
            def reset(self,*args):pass
            def snapshot(self,*args):return {'fighters':{'E1':{'remaining_missiles':0},'E2':{'remaining_missiles':0},'F':{'remaining_missiles':4}}}
        with patch.dict(sys.modules,{'ASRCAISim1':types.ModuleType('ASRCAISim1'),'ASRCAISim1.core':core}),patch.object(truth,'Recorder',Recorder):
            obj=truth.Truth(dest,Budget(dest,reserve=0));obj.reset(manager,{})
            handlers['Shot'](['controller']);handlers['Hit']({'wpn':'missile','tgt':'fighter'});handlers['Crash']('fighter')
            obj.events.close()
        events=list(rows(dest/'truth_events.jsonl.gz'))
        assert events[0]['shooter']=='Enemy' and events[0]['target']=='target-id' and events[0]['missile']=='M1'
        assert [e['kind'] for e in events]==['Shot','Hit','Crash']
        with zipfile.ZipFile(ROOT/'zip_data/simulator_dist_v1.1.0.zip') as z:
            source=z.read('simulator/src/Fighter.cpp').decode()
            assert 'manager->triggerEvent("Shot",{this->weak_from_this()})' in source
            assert 'manager->triggerEvent("Crash",this->weak_from_this())' in source
            assert source.rfind('void WeaponController::control',0,source.index('manager->triggerEvent("Shot"'))>=0


@test
def worker_job_and_recovery_negative_controls():
    import verify_job
    spec=read(HERE/'campaign.json');job=spec['jobs'][2]
    first_nb=read(ROOT/spec['jobs'][0]['notebook'])
    assignments=ast.parse(first_nb['cells'][0]['source']).body
    helper_node=next(n for n in assignments if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='HELPER_FILES')
    helpers=ast.literal_eval(helper_node.value)
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);(root/'helpers').mkdir();(root/'submission').mkdir();(root/'matches').mkdir()
        for name,content in helpers.items():(root/'helpers'/name).write_text(content)
        shutil.copy2(ROOT/spec['archives']['L50']['path'],root/'submission'/spec['l50_zip_name'])
        for name,value in [('campaign.json',spec),('job.json',job),('environment.json',spec['bundle_environment']),
            ('summary.json',dict(phase1_started_utc='2026-10-15T00:00:00+00:00',status='pairs_complete',active_match=None,
                completed_pairs=['pair_1.json','pair_2.json'])),
            ('prerequisites_checked.json',dict(status='passed',required_jobs=job['requires'],previous_output_bytes=0))]:save(root/name,value)
        for index in range(0,len(job['cards']),2):
            pair=[]
            for card in job['cards'][index:index+2]:
                dest=root/'matches'/(card['phase']+'_'+card['pair_id']+'_'+card['variant'])
                fixture(dest,card['variant'],{k:v for k,v in card.items() if k!='variant'});pair.append(dest)
            save(root/f'pair_{index//2+1}.json',verify_pair(*pair))
        verify_job.complete(root)
        state=read(root/'summary.json');state.update(status='job_complete_pending_recovery',receipt_sha256=sha(root/'phase1_receipt.json'))
        save(root/'summary.json',state)
        assert verify_job.recover(root,spec)['status']=='recovered_files_match_worker_evidence'
        (root/'extra').write_text('not inventoried');rejects(lambda:verify_job.recover(root,spec));(root/'extra').unlink()
        receipt=read(root/'phase1_receipt.json');receipt['verified_pairs']=0;save(root/'phase1_receipt.json',receipt)
        rejects(lambda:verify_job.recover(root,spec))


@test
def first_notebook_preparation_without_native():
    import build_notebooks as builder
    spec=read(HERE/'campaign.json');job=spec['jobs'][0]
    nb=read(ROOT/job['notebook']);tree=ast.parse(nb['cells'][0]['source'])
    helper_node=next(n for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='HELPER_FILES')
    helpers=ast.literal_eval(helper_node.value)
    module_spec=importlib.util.spec_from_file_location('recipe_artifacts',builder.FROZEN/'helpers/artifacts.py')
    artifacts=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(artifacts)
    with tempfile.TemporaryDirectory() as t:
        temp=Path(t);working=temp/'working';working.mkdir();artifacts.VENV=temp/'absent_venv'
        artifacts.find_inputs=lambda *args:iter([builder.FROZEN/'bundle_manifest.json'])
        artifacts.probe_offline=lambda:{'fixture':True}
        distribution=types.ModuleType('distribution');distribution.select_distribution=lambda *args:temp/'dist'
        runtime=types.ModuleType('runtime');runtime.run=lambda *args,**kw:None
        namespace=dict(SPEC=spec,JOB=job,HELPER_FILES=helpers,RECOVERY_GATES={})
        oldpath=list(sys.path)
        try:
            with patch.dict(sys.modules,{'artifacts':artifacts,'distribution':distribution,'runtime':runtime}):
                exec(compile(builder.FIRST.replace('/kaggle/working',str(working)),'FIRST#fixture','exec'),namespace)
            assert namespace['state']['status']=='inputs_checked'
            assert sha(namespace['OUT']/'submission'/spec['l50_zip_name'])==spec['l50_zip_sha256']
            repo=namespace['REPO'];assert not repo.is_relative_to(namespace['OUT'])
            checker=ast.parse(helpers['check_runtime.py'])
            module_loop=next(n for n in ast.walk(checker) if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='name')
            expected_modules=ast.literal_eval(module_loop.iter)
            for module_name in expected_modules:
                assert (repo.joinpath(*module_name.split('.'))/'__init__.py').is_file(), module_name
            assert {p.name:sha(p) for p in (repo/'SubmissionAgent').iterdir() if p.is_file()}==spec['agent_files']
            assert {p.name:sha(p) for p in (repo/'FinalL50').iterdir() if p.is_file()}==spec['l50_files']
            shutil.rmtree(repo)
            blocked=dict(SPEC=spec,JOB=spec['jobs'][1],HELPER_FILES=helpers,RECOVERY_GATES={})
            with patch.dict(sys.modules,{'artifacts':artifacts,'distribution':distribution,'runtime':runtime}):
                rejects(lambda:exec(compile(builder.FIRST.replace('/kaggle/working',str(working)),'FIRST#blocked','exec'),blocked))
            assert blocked['state']['status']=='failed' and 'release_job.py' in blocked['state']['reason']
        finally:sys.path[:]=oldpath


@test
def api_recovery_saved_code_and_cpu_gate():
    import recover as collector
    import verify_job
    spec=read(HERE/'campaign.json');job=spec['jobs'][0];nb=read(ROOT/job['notebook'])
    assignments=ast.parse(nb['cells'][0]['source']).body
    helper_node=next(n for n in assignments if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='HELPER_FILES')
    helpers=ast.literal_eval(helper_node.value)
    with tempfile.TemporaryDirectory() as t:
        archive=Path(t);root=archive/'files'/(job['run_prefix']+'fixture');root.mkdir(parents=True)
        (root/'helpers').mkdir();(root/'submission').mkdir();(root/'matches').mkdir()
        for name,content in helpers.items():(root/'helpers'/name).write_text(content)
        shutil.copy2(ROOT/spec['archives']['L50']['path'],root/'submission'/spec['l50_zip_name'])
        for name,value in [('campaign.json',spec),('job.json',job),('environment.json',spec['bundle_environment']),
            ('prerequisites_checked.json',dict(status='passed',required_jobs=[],previous_output_bytes=0)),
            ('summary.json',dict(phase1_started_utc='2026-10-16T00:00:00+00:00',status='pairs_complete',active_match=None,completed_pairs=['pair_1.json']))]:save(root/name,value)
        pair=[]
        for card in job['cards']:
            dest=root/'matches'/(card['phase']+'_'+card['pair_id']+'_'+card['variant'])
            fixture(dest,card['variant'],{k:v for k,v in card.items() if k!='variant'})
            common=[dict(kind='policy',policy_kind='L50',time=0.,agent=n,done=False,action_is_none=False,
                cold_model=i==0,forward={'valid':True,'hidden_elements':512}) for i,n in enumerate(('F1','F2','F3','F4'))]
            cm=replace_stream(dest,'common.jsonl.gz',common)
            dm=replace_stream(dest,'decisions.jsonl.gz',l50_rows() if card['variant']=='recorded' else [])
            metrics=read(dest/'metrics.json');metrics['streams']=[cm,dm];save(dest/'metrics.json',metrics);pair.append(dest)
        save(root/'pair_1.json',verify_pair(*pair));verify_job.complete(root)
        state=read(root/'summary.json');state.update(status='job_complete_pending_recovery',receipt_sha256=sha(root/'phase1_receipt.json'));save(root/'summary.json',state)
        metadata=dict(currentVersionNumber=1,language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,
            enableInternet=False,dockerImage=spec['docker_image'],datasetDataSources=[spec['dataset_input']],
            competitionDataSources=[],modelDataSources=[],kernelDataSources=[spec['kernel_input']],id=123)
        for name,value in [('metadata.json',metadata),('status.json',{'status':'complete'}),('notebook.ipynb',nb)]:save(archive/name,value)
        inventory={str(p.relative_to(archive)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in archive.rglob('*') if p.is_file()}
        save(archive/'inventory.json',inventory)
        assert collector.verify_api(archive,job,spec,'defence-ai-fixture')['status']=='job_complete_api_and_files_verified'
        metadata['enableGpu']=True;save(archive/'metadata.json',metadata)
        rejects(lambda:collector.verify_api(archive,job,spec,'defence-ai-fixture'))
        metadata['enableGpu']=False;save(archive/'metadata.json',metadata)
        bad=copy.deepcopy(nb);bad['cells'][0]['source']+='\n# changed saved code\n';save(archive/'notebook.ipynb',bad)
        rejects(lambda:collector.verify_api(archive,job,spec,'defence-ai-fixture'))


@test
def build_and_pins():
    spec=read(HERE/'campaign.json');build=read(HERE/'build_manifest.json')
    assert sha(HERE/'campaign.json')==build['campaign_sha256']
    assert [len(j['cards']) for j in spec['jobs']]==[2,6,4,2,6,4,4,4]
    cards=[c for j in spec['jobs'] for c in j['cards']]
    frozen=read(ROOT/'experiments/2026-10-15_loss-driven-plan/schedule.json')
    assert cards==frozen['phase1_cold_prefix']+frozen['phase1_neutrality']+frozen['phase1_known_diagnosis']
    for job in spec['jobs']:
        path=ROOT/job['notebook'];assert sha(path)==build['notebooks_sha256'][job['notebook']]
        cells=read(path)['cells'];assert len(cells)==4
        for c in cells:ast.parse(c['source'])
        first=ast.parse(cells[0]['source']);assert ast.literal_eval(first.body[0].value)=={}
        payload=next(n for n in first.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='HELPER_FILES')
        helpers=ast.literal_eval(payload.value)
        assert {n:__import__('hashlib').sha256(s.encode()).hexdigest() for n,s in helpers.items()}==spec['helpers_sha256']
        assert 'run_match.py' in cells[2]['source'] and 'verify_pair.py' in cells[2]['source']
        assert 'RECOVERY_GATES' in cells[0]['source'] and 'prerequisites' in cells[1]['source']
    for name,meta in read(HERE/'inherited_sources.json').items():assert sha(HERE/name)==sha(ROOT/meta['path'])==meta['sha256']
    for meta in spec['archives'].values():
        assert sha(ROOT/meta['path'])==meta['sha256']
        with zipfile.ZipFile(ROOT/meta['path']) as z:
            assert {n:__import__('hashlib').sha256(z.read(n)).hexdigest() for n in z.namelist()}==meta['members']
    for forbidden in ('torch','numpy','ray','ASRCAISim1'):
        assert forbidden not in sys.modules, 'ローカル禁止import: '+forbidden


def main():
    results=[]
    for fn in TESTS:
        fn();results.append(fn.__name__);print('PASS',fn.__name__)
    save(HERE/'verification.json',dict(status='passed',tests=results,test_groups=len(results),
        fixture_only=True,native_matches=0,native_cold_prefix=0,model_loaded=False,external_api_calls=0,
        submission_zips_unchanged=True,actual_neutrality_verified=False,actual_3_second_limit_verified=False,
        cpp_rng_internal_state_captured=False,build_manifest_sha256=sha(HERE/'build_manifest.json')))


if __name__=='__main__':main()
