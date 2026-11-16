"""S2 adapterを、実R0 deploy全体（stdlibの境界stub）で照合する。native互換性は別途Kaggle。
期待値は「元のS1 adapter（S1 sourceの実bytes）が返す行動」に、この検査内で独立に書いたS2の規則を重ねたもの。"""
import ast,copy,itertools,math,sys,types,zipfile
from common import HERE,ROOT,save,sha
from package import BASE,transform,restore,ARMS,arm_source,HELPERS
S1_HELPERS=ROOT/'experiments/2026-11-14_s1-source/helpers'
for name,path in (('s2_test',HERE/'helpers'),('s1_orig',S1_HELPERS)):
 pkg=types.ModuleType(name);pkg.__path__=[str(path)];sys.modules[name]=pkg
import s2_test.s1_adapter as adapter
import s2_test.s2_reference as s2
import s1_orig.s1_adapter as s1_adapter
from s2_test.s1_reference import is_escort_track

RANGE=dict(value=.1,error=None);LAUNCH=dict(value=True,error=None);CLOCK=dict(t=0.)
def fake_rnorm(*args):
 if RANGE['error'] is not None:raise RANGE['error']
 return RANGE['value']
fake=types.ModuleType('s2_fake_agent_module');fake.calcRNorm=fake_rnorm;sys.modules['s2_fake_agent_module']=fake
class AgentStub(types.SimpleNamespace):pass
AgentStub.__module__='s2_fake_agent_module'
def launchable(track):
 if LAUNCH['error'] is not None:raise LAUNCH['error']
 return LAUNCH['value']

class RuntimeTable(list):
 def __bool__(self):raise ValueError("numpy table has no scalar truth value")

class Vec(list):
 def __iadd__(self,v):self[:]=[a+b for a,b in zip(self,v)];return self
 def __itruediv__(self,v):self[:]=[a/v for a in self];return self

class Obs:
 def __init__(self,value):self.value=value
 def __call__(self):return self.value
 def at(self,key):return Obs(self.value[key])
 def at_p(self,path):
  v=self.value
  for k in path.strip('/').split('/'):v=v[k]
  return Obs(v)
 def contains_p(self,path):
  try:self.at_p(path);return True
  except KeyError:return False
 def items(self):return [(k,Obs(v)) for k,v in self.value.items()]
 def __iter__(self):return iter([Obs(v) for v in self.value])

class Motion:
 def __init__(self,p,v=(300,0,0),yaw=0):self.p=p;self.v=v;self.yaw=yaw
 def pos(self):return self.p
 def vel(self):return self.v
 def getHeight(self):return -self.p[2]
 def dirHtoP(self,v,*args):return Vec([math.cos(self.yaw)*v[0]-math.sin(self.yaw)*v[1],math.sin(self.yaw)*v[0]+math.cos(self.yaw)*v[1],v[2]])
 def dirPtoH(self,v,*args):return Vec([math.cos(self.yaw)*v[0]+math.sin(self.yaw)*v[1],-math.sin(self.yaw)*v[0]+math.cos(self.yaw)*v[1],v[2]])

class Origin:
 def __init__(self,angle=0):self.motion=Motion((0,0,0),yaw=angle)
 def relPtoB(self,v):return self.motion.dirPtoH(v)
 def relBtoP(self,v):return self.motion.dirHtoP(v)

class Track:
 def __init__(self,p,v):self.p=p;self.v=v;self.truth='observed-track-%r'%(p,)
 def to_json(self):return {'p':list(self.p)}
 def pos(self):return self.p
 def vel(self):return self.v

PITCH_DEG=(-45,-30,-15,-10,-5,0,5,10,15)
def obs(ammo=4,initial=4,rcs=1,radar=True):
 o=dict(isAlive=True,weapon=dict(remMsls=ammo),spec=dict(weapon=dict(numMsls=initial),stealth=dict(rcsScale=rcs),sensor={}),sensor=dict(mws=dict(track=[])))
 if radar:o['spec']['sensor']['radar']={}
 return o

def agent(own='F4',alt=10000.,angle=0,ammo=None,pitch_deg=PITCH_DEG):
 order=('F1','F2','F3','F4','Escort')
 positions=dict(F1=(10000,0,-alt),F2=(20000,0,-alt),F3=(30000,0,-alt),F4=(40000,0,-alt),Escort=(0,0,-10000))
 team=Origin(angle);raw={n:obs() if n!='Escort' else obs(0,0,16,False) for n in positions}
 for n,v in (ammo or {}).items():raw[n]['weapon']['remMsls']=v
 raw[own]['shared']=dict(fighter={n:raw[n] for n in order if n!=own})
 names=[own]+[n for n in order if n!=own];motions=[Motion(team.relBtoP(positions[n]),team.relBtoP((300,0,0)),yaw=angle+.7) for n in names]
 parent=types.SimpleNamespace(isAlive=lambda:True,getFullName=lambda:own,observables=Obs(raw[own]),isLaunchableAt=launchable)
 a=AgentStub(parents={'0':parent},ourMotion=motions,ourObservables=[Obs(raw[n]) for n in names],teamOrigin=team,
  manager=types.SimpleNamespace(getElapsedTime=lambda:CLOCK['t'],getTime=lambda:100.+CLOCK['t'],getEpoch=lambda:0.),lastTrackInfo=[],
  dstAz_relative=True,turnTable=RuntimeTable(math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15,30,45)),
  actionInfos={own:types.SimpleNamespace(velRecovery=False,lastShotTimes={})},mws=[[] for n in names],use_action_mask=False,
  use_override_evasion=True,last_action_dim=10,no_vertical_maneuver=False,use_altitude_command=False,pitchTable=RuntimeTable(math.radians(x) for x in pitch_deg),
  always_maxAB=True,minimumV=150,minimumRecoveryV=180,minimumRecoveryDstV=200,use_Rmax_fire=True,shotIntervalTable=RuntimeTable([5,10,20,40,80]),shotThresholdTable=RuntimeTable([0,.1,.2,.3,.4,.5]),maxSimulShot=4,observables={own:{}},
  evasion_turnTable=RuntimeTable(math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15,30,45)),maxEnemyNum=5)
 for f in ('extractFriendObservables','extractFriendMissileObservables','extractEnemyMissileObservables'):setattr(a,f,lambda:None)
 return a,own,raw

FIGHTER=((60000.,20000.,-3000.),(-400.,0.,0.));ESCORT=((125000.,0.,-10000.),(0.,250.,0.));ESCORT_FAR=((115000.,60000.,-10000.),(0.,-250.,0.))
SCENES={0:[],1:[FIGHTER],2:[ESCORT],3:[FIGHTER,ESCORT]}
def tracks(scene):return [Track(p,v) for p,v in SCENES[scene]]
# 独立に書いた期待値（表の番号）。目標高度ごとに、機体高度→番号
EXPECTED={9000.:{14000.:3,12000.:3,11000.:3,10000.:4,9000.:5,8000.:6,5000.:7},12000.:{14000.:3,12000.:5,11000.:6,10000.:7,9000.:7,8000.:7,5000.:7}}
HOLD=dict(value=12000.)
class _Expected:
 def __getitem__(self,alt):return EXPECTED[HOLD['value']][alt]
 def __iter__(self):return iter(EXPECTED[9000.])
EXPECTED_PITCH=_Expected()

def set_arm(alt_hold,shot,hold=12000.):adapter.ALTITUDE_HOLD=alt_hold;adapter.FORCE_ESCORT_SHOT=shot;adapter.STRIKERS=1;adapter.HOLD_ALTITUDE_M=hold;HOLD['value']=hold

def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)

def reference_units():
 n=0
 for hold in (9000.,12000.):
  for off,deg in ((0.,0.),(-250.,0.),(-250.1,5.),(-1500.,5.),(-1500.1,10.),(-7000.,10.),(250.,0.),(250.1,-5.),(1500.,-5.),(1500.1,-10.),(3000.,-10.)):
   assert s2.pitch_command_deg(hold+off,hold)==deg,(hold,off,deg);n+=1
 assert s2.pitch_command_deg(math.nan,9000.) is None and s2.pitch_command_deg(math.inf,9000.) is None and s2.pitch_command_deg(9000.,10000.) is None;n+=3
 table=[math.radians(x) for x in PITCH_DEG]
 for hold,want in EXPECTED.items():
  assert [s2.pitch_index(table,a,hold) for a in want]==list(want.values());n+=len(want)
 assert s2.pitch_index([math.radians(x) for x in (-45,-10,0,10)],8000.,9000.) is None  # +5度が表に無い
 assert s2.pitch_index(table+[math.radians(5)],8000.,9000.) is None  # 一意でない
 assert s2.pitch_index(table,math.nan,9000.) is None and s2.pitch_index(table,9000.,7000.) is None;n+=4
 pred=(125000.,2000.)
 assert s2.escort_track_index([],pred,is_escort_track) is None and s2.escort_track_index([FIGHTER],pred,is_escort_track) is None
 assert s2.escort_track_index([FIGHTER,ESCORT],pred,is_escort_track)==1 and s2.escort_track_index([ESCORT,FIGHTER],pred,is_escort_track)==0
 for order in itertools.permutations([FIGHTER,ESCORT,ESCORT_FAR]):  # 並び順に依らず同じ航跡
  assert order[s2.escort_track_index(list(order),pred,is_escort_track)]==ESCORT
 assert s2.escort_track_index([((math.nan,0.,-10000.),(0.,250.,0.)),ESCORT_FAR],pred,is_escort_track)==1;n+=11
 assert s2.gap_allows(5.,None) and not s2.gap_allows(19.9,0.) and s2.gap_allows(20.,0.);n+=3
 assert s2.shot_indices([5,10,20,40,80],[0,.1,.2,.3,.4,.5])==(0,5) and s2.shot_indices([5,10],[0,.1,.6]) is None and s2.shot_indices([],[.5]) is None
 assert s2.rnorm_allows(.5) and not s2.rnorm_allows(.5000001) and not s2.rnorm_allows(math.nan);n+=6
 return n

def expected_action(arm,incoming,own,enabled,mws,alt,scene):
 """元のS1 adapterの行動に、S2の規則を独立に重ねる。"""
 a,name,raw=agent(own,alt);a.s1_enabled=enabled;a.lastTrackInfo=tracks(scene)
 if mws:a.mws[0]=[types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))]
 s1_adapter.STRIKERS=1
 action=dict(s1_adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(incoming)))
 if not a._s1_last_decision['intervenes']:
  assert action==incoming
  return action,False
 if arm[0]:action['pitch']=EXPECTED_PITCH[alt]
 if arm[1] and scene in (2,3) and LAUNCH['value'] and RANGE['value']<=.5:action.update(target=len(SCENES[scene]),shotInterval=0,shotThreshold=5)
 return action,True

def main():
 source=zipfile.ZipFile(BASE).read('R8ContestPyAgentSample01.py').decode();patched=transform(source)
 assert restore(patched)==source
 def deploy(tree):return next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
 ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:Vec([0]*shape[0]),array=lambda a:Vec(a),float32=float,inf=float('inf'),linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
  atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=fake_rnorm,_s1_apply_turn=adapter.apply_turn)
 functions=[]
 for tree in (ast.parse(source),ast.parse(patched)):
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-S2-deploy>','exec'),local);functions.append(local['deploy'])
 cases=0;changed=dict(pitch=0,shot=0)
 arms=dict(S1_equivalent=(False,False,12000.),S2a=(True,False,12000.),S2b=(True,True,12000.),S2c=(True,True,9000.),S2d=(False,True,None))
 assert {k:(v['ALTITUDE_HOLD'],v['FORCE_ESCORT_SHOT'],v['HOLD_ALTITUDE_M']) for k,v in ARMS.items()}=={k:v for k,v in arms.items() if k!='S1_equivalent'}
 for (arm_name,arm),alt in itertools.product(arms.items(),EXPECTED_PITCH):
  set_arm(*arm)
  turns=range(11) if alt==10000. else (5,)
  for own,enabled,mws,turn,pitch,scene,rnorm,can in itertools.product(('F1','F3','F4'),(False,True),(False,True),turns,(0,4,8),SCENES,(.1,.5,.51),(True,False)):
   if (rnorm!=.1 or not can) and (scene<2 or turn!=5 or pitch!=4):continue  # 射程・発射可否の変化は護衛航跡ありの代表行動だけ
   RANGE.update(value=rnorm,error=None);LAUNCH.update(value=can,error=None);CLOCK['t']=0.
   incoming=dict(turn=turn,pitch=pitch,target=min(scene,1),shotInterval=3,shotThreshold=2);before=copy.deepcopy(incoming)
   want,intervened=expected_action(arm,incoming,own,enabled,mws,alt,scene);outputs=[]
   for i,fn in enumerate(functions):
    a,name,raw=agent(own,alt);a.s1_enabled=enabled;a.lastTrackInfo=tracks(scene)
    if mws:a.mws[0]=[types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))]
    actual=[dict(want)] if i==0 else [dict(incoming)]
    fn(a,actual);outputs.append(output(a,name))
    if i==1:
     assert actual==[incoming] and incoming==before
     d=a._s1_last_decision
     if intervened:
      assert own=='F4' and enabled and not mws and d['intervenes']
      assert ('s2_altitude' in d)==arm[0] and ('s2_shot' in d)==arm[1]
      if arm[0]:assert d['s2_altitude']['applied'] and d['s2_altitude']['index']==EXPECTED_PITCH[alt] and d['s2_altitude']['altitude']==alt and d['s2_altitude']['hold_altitude']==arm[2]
      if arm[1]:assert d['s2_shot']['forced']==(scene in (2,3) and can and rnorm<=.5),(scene,can,rnorm,d['s2_shot'])
     else:
      assert 's2_altitude' not in d and 's2_shot' not in d and a._s2_last_forced_t is None if hasattr(a,'_s2_last_forced_t') else True
   assert outputs[0]==outputs[1],(arm_name,alt,own,enabled,mws,turn,pitch,scene,rnorm,can)
   if intervened:
    changed['pitch']+=want['pitch']!=incoming['pitch'];changed['shot']+=want['target']!=incoming['target']
   cases+=1
 assert changed['pitch']>0 and changed['shot']>0
 # 旗が両方falseなら、元のS1 adapterと返す行動・判断が完全一致（S2の鍵も付かない）
 set_arm(False,False);equal=0
 for own,mws,turn,scene in itertools.product(('F1','F2','F3','F4'),(False,True),range(11),SCENES):
  got=[]
  for mod in (adapter,s1_adapter):
   a,name,raw=agent(own);a.lastTrackInfo=tracks(scene)
   m=[types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))] if mws else []
   action=dict(turn=turn,pitch=4,target=0,shotInterval=1,shotThreshold=2)
   got.append((mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],m,action),a._s1_last_decision))
  assert got[0]==got[1];equal+=1
 # (d) 20秒の間隔：t=0で差替え、3・18秒は差替えなし（NNの射撃のまま）、21秒で再び差替え
 set_arm(True,True,9000.);RANGE.update(value=.2,error=None);LAUNCH.update(value=True,error=None)
 a,name,raw=agent('F4');a.lastTrackInfo=tracks(3);forced=[]
 for t in (0.,3.,18.,21.,24.,41.):
  CLOCK['t']=t;action=dict(turn=5,pitch=4,target=1,shotInterval=3,shotThreshold=2)
  r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],action);forced.append(a._s1_last_decision['s2_shot']['forced'])
  assert (r['target'],r['shotInterval'],r['shotThreshold'])==((2,0,5) if forced[-1] else (1,3,2)) and r['pitch']==EXPECTED_PITCH[10000.]
 assert forced==[True,False,False,True,False,True];CLOCK['t']=0.
 # 失敗の切り分け：射程計算や発射可否が例外でも、turnとpitchはそのまま、射撃3項目はNN、間隔の記録も戻す
 for kind in ('range_error','launch_error','no_pitch_entry','nan_range'):
  RANGE.update(value=.2,error=None);LAUNCH.update(value=True,error=None)
  a,name,raw=agent('F4',pitch_deg=(-45,-10,0,10) if kind=='no_pitch_entry' else PITCH_DEG);a.lastTrackInfo=tracks(2)
  if kind=='range_error':RANGE['error']=ValueError('range table')
  if kind=='launch_error':LAUNCH['error']=TypeError('track type')
  if kind=='nan_range':RANGE['value']=math.nan
  action=dict(turn=5,pitch=2,target=0,shotInterval=3,shotThreshold=2)
  r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],action);d=a._s1_last_decision
  assert d['intervenes'] and r['turn']==d['applied_turn'] and action==dict(turn=5,pitch=2,target=0,shotInterval=3,shotThreshold=2)
  if kind=='no_pitch_entry':assert r['pitch']==2 and not d['s2_altitude']['applied'] and d['s2_shot']['forced']
  else:assert r['pitch']==EXPECTED_PITCH[10000.] and (r['target'],r['shotInterval'],r['shotThreshold'])==(0,3,2) and not d['s2_shot']['forced'] and a._s2_last_forced_t is None
 RANGE.update(value=.1,error=None);LAUNCH.update(value=True,error=None)
 # target行動の範囲外（航跡の番号が5以上）の護衛航跡では差し替えない
 set_arm(True,True,9000.);RANGE.update(value=.2,error=None);LAUNCH.update(value=True,error=None)
 a,name,raw=agent('F4');a.lastTrackInfo=[Track(*FIGHTER)]*5+[Track(*ESCORT)]
 r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(turn=5,pitch=4,target=1,shotInterval=3,shotThreshold=2))
 assert a._s1_last_decision['s2_shot']['track_index']==5 and not a._s1_last_decision['s2_shot']['forced'] and r['target']==1 and a._s2_last_forced_t is None
 a.maxEnemyNum=6;r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(turn=5,pitch=4,target=1,shotInterval=3,shotThreshold=2))
 assert a._s1_last_decision['s2_shot']['forced'] and r['target']==6
 # 交代：先頭順位F4が弾切れならF3が突破役になり、F3にだけ高度保持が掛かる
 set_arm(True,True,9000.)
 for own,expect in (('F4',False),('F3',True)):
  a,name,raw=agent(own,alt=5000.,ammo=dict(F4=0));action=dict(turn=5,pitch=4,target=0,shotInterval=3,shotThreshold=2)
  r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],action)
  assert a._s1_last_decision['intervenes']==expect and r['pitch']==(7 if expect else 4)
 # 自機MWS・非突破役・無効化は同じオブジェクトを返す（何も変えない）
 for own,m,enabled in (('F4',[1],True),('F1',[],True),('F4',[],False)):
  a,name,raw=agent(own);a.s1_enabled=enabled;a.lastTrackInfo=tracks(3);action=dict(turn=5,pitch=4,target=1,shotInterval=3,shotThreshold=2)
  assert adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],m,action) is action
 a,name,raw=agent('F4');a.lastTrackInfo=tracks(2);adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(turn=5,pitch=4,target=0,shotInterval=3,shotThreshold=2))
 assert a._s2_last_forced_t==0.;adapter.reset_agent(a);assert a._s2_last_forced_t is None and a._s1_switch.ranking is None
 units=reference_units()
 assert len({arm_source(v) for v in ARMS.values()})==4 and set(ARMS)=={'S2a','S2b','S2c','S2d'}
 imports=set()
 for f in ('s2_reference.py','s1_adapter.py'):
  tree=ast.parse((HERE/'helpers'/f).read_text())
  imports|={n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import)}|{n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math','sys'},imports
 assert sha(HERE/'helpers/s1_reference.py')==sha(S1_HELPERS/'s1_reference.py')
 assert '.truth' not in (HERE/'helpers/s1_adapter.py').read_text() and '.truth' not in (HERE/'helpers/s2_reference.py').read_text()
 checks=dict(status='passed',actual_complete_deploy_comparisons=cases,intervened_cases_with_pitch_change=changed['pitch'],intervened_cases_with_shot_change=changed['shot'],
   flags_off_equal_to_original_S1_adapter_cases=equal,reference_unit_checks=units,gap_sequence_checked=True,failure_isolation_cases=4,
   striker_handover_checked=True,untouched_object_returned_for_MWS_support_disabled=True,reset_checked=True,
   stdlib_only_imports=sorted(imports),s1_reference_bytes_equal_S1=True,track_truth_not_referenced=True,
   native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py',*('helpers/'+h for h in HELPERS),'helpers/s1_arm.py')})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})

if __name__=='__main__':main()
