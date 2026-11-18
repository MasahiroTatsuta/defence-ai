"""F1 adapterを、実R0 deploy全体（stdlibの境界stub）で照合する。native互換性は別途Kaggle。
期待値は「元のS1 adapter（S1 sourceの実bytes）が返す行動」に、この検査内で独立に書いたF1の規則（targetを0にする条件）を重ねたもの。"""
import ast,copy,itertools,math,sys,types,zipfile
from common import HERE,ROOT,save,sha
from package import BASE,transform,restore,ARMS,arm_source,HELPERS
S1_HELPERS=ROOT/'experiments/2026-11-14_s1-source/helpers'
for name,path in (('f1_test',HERE/'helpers'),('s1_orig',S1_HELPERS)):
 pkg=types.ModuleType(name);pkg.__path__=[str(path)];sys.modules[name]=pkg
import f1_test.s1_adapter as adapter
import f1_test.f1_reference as f1
import s1_orig.s1_adapter as s1_adapter

RANGE=dict(value=.1);CLOCK=dict(t=0.);BREAK=dict(ident=None)
def fake_rnorm(*args):return RANGE['value']
fake=types.ModuleType('f1_fake_agent_module');fake.calcRNorm=fake_rnorm;sys.modules['f1_fake_agent_module']=fake
class AgentStub(types.SimpleNamespace):pass
AgentStub.__module__='f1_fake_agent_module'

class RuntimeTable(list):
 def __bool__(self):raise ValueError("numpy table has no scalar truth value")

class Vec(list):
 def __iadd__(self,v):self[:]=[a+b for a,b in zip(self,v)];return self
 def __itruediv__(self,v):self[:]=[a/v for a in self];return self

class Obs:
 def __init__(self,value):self.value=value
 def __call__(self):return self.value
 def at(self,key):return Obs(self.value[key])
 def __getitem__(self,key):return Obs(self.value[key])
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
 """観測航跡の境界stub。isSameは対象の同一性（配布の truth 比較に相当）。truth属性は既存deployの射撃間隔が使う。"""
 def __init__(self,p=None,v=None,ident=None):
  if isinstance(p,Obs):
   d=p.value
   if BREAK['ident'] is not None and d['id']==BREAK['ident']:raise RuntimeError('native Track3D construction failed')
   p,v,ident=tuple(d['p']),tuple(d['v']),d['id']
  self.p=p;self.v=v;self.ident=ident;self.truth=ident if ident is not None else 'no-target'
 def isSame(self,other):return self.ident is not None and other.ident is not None and self.ident==other.ident
 def to_json(self):return {'p':list(self.p),'id':self.ident}
 def pos(self):return self.p
 def vel(self):return self.v

def launchable(track):return True

TRACKS=dict(FA=((60000.,20000.,-3000.),(-400.,0.,0.)),FB=((40000.,-15000.,-2500.),(-380.,50.,0.)),
            ESC=((125000.,0.,-10000.),(0.,250.,0.)),DEEP=((95000.,30000.,-4000.),(-300.,0.,0.)),EDGE=((89999.,0.,-3000.),(-300.,0.,0.)))
SCENES={0:(),1:('FA',),2:('FA','ESC'),3:('FB','FA','DEEP'),4:('ESC','FA','FB','EDGE')}
# 味方の誘導弾：(持ち主, isAlive, hasLaunched, 目標)
MISSILES={'none':(),'FA_flying':(('F2',True,True,'FA'),),'ESC_flying':(('F2',True,True,'ESC'),),'FA_unlaunched':(('F2',True,False,'FA'),),
          'FA_dead':(('F2',False,True,'FA'),),'FB_flying':(('F3',True,True,'FB'),),'own_FA_flying':(('OWN',True,True,'FA'),),
          'DEEP_flying':(('F1',True,True,'DEEP'),),'EDGE_flying':(('F2',True,True,'EDGE'),),'mixed':(('F1',False,True,'FA'),('F2',True,True,'FB'),('F3',True,False,'FA'),('OWN',True,True,'ESC'))}

def obs(ammo=4,initial=4,rcs=1,radar=True):
 o=dict(isAlive=True,weapon=dict(remMsls=ammo,missiles=[]),spec=dict(weapon=dict(numMsls=initial),stealth=dict(rcsScale=rcs),sensor={}),sensor=dict(mws=dict(track=[])))
 if radar:o['spec']['sensor']['radar']={}
 return o

def agent(own='F4',missiles='none',scene=0):
 order=('F1','F2','F3','F4','Escort')
 positions=dict(F1=(10000,0,-10000),F2=(20000,0,-10000),F3=(30000,0,-10000),F4=(40000,0,-10000),Escort=(0,0,-10000))
 team=Origin(0);raw={n:obs() if n!='Escort' else obs(0,0,16,False) for n in positions}
 for owner,alive,launched,target in MISSILES[missiles]:
  p,v=TRACKS[target];raw[own if owner=='OWN' else owner]['weapon']['missiles'].append(dict(isAlive=alive,hasLaunched=launched,target=dict(p=list(p),v=list(v),id=target),mode='GUIDED'))
 raw[own]['shared']=dict(fighter={n:raw[n] for n in order if n!=own})
 names=[own]+[n for n in order if n!=own];motions=[Motion(team.relBtoP(positions[n]),team.relBtoP((300,0,0)),yaw=.7) for n in names]
 parent=types.SimpleNamespace(isAlive=lambda:True,getFullName=lambda:own,observables=Obs(raw[own]),isLaunchableAt=launchable)
 a=AgentStub(parents={'0':parent},ourMotion=motions,ourObservables=[Obs(raw[n]) for n in names],teamOrigin=team,
  manager=types.SimpleNamespace(getElapsedTime=lambda:CLOCK['t'],getTime=lambda:100.+CLOCK['t'],getEpoch=lambda:0.),lastTrackInfo=[Track(*TRACKS[k],ident=k) for k in SCENES[scene]],
  dstAz_relative=True,turnTable=RuntimeTable(math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15,30,45)),
  actionInfos={own:types.SimpleNamespace(velRecovery=False,lastShotTimes={})},mws=[[] for n in names],use_action_mask=False,
  use_override_evasion=True,last_action_dim=10,no_vertical_maneuver=False,use_altitude_command=False,pitchTable=RuntimeTable(math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15)),
  always_maxAB=True,minimumV=150,minimumRecoveryV=180,minimumRecoveryDstV=200,use_Rmax_fire=True,shotIntervalTable=RuntimeTable([5,10,20,40,80]),shotThresholdTable=RuntimeTable([0,.1,.2,.3,.4,.5]),maxSimulShot=4,observables={own:{}},
  evasion_turnTable=RuntimeTable(math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15,30,45)),maxEnemyNum=5)
 for f in ('extractFriendObservables','extractFriendMissileObservables','extractEnemyMissileObservables'):setattr(a,f,lambda:None)
 return a,own,raw

def expected_veto(scene,missiles,target):
 """F1の規則を独立に書いた期待値：選んだ航跡がx<90km、かつ同じ対象へ飛行中（isAlive・hasLaunched）の味方の弾がある。"""
 k=target-1;tracks=SCENES[scene]
 if k<0 or k>=len(tracks):return False
 name=tracks[k]
 if TRACKS[name][0][0]>=90000.:return False
 return any(alive and launched and t==name for owner,alive,launched,t in MISSILES[missiles])

def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)

def reference_units():
 n=0
 assert f1.EXEMPT_X_MIN_M==90000.
 assert f1.possible_escort((90000.,0.,0.)) and not f1.possible_escort((89999.999,0.,0.)) and f1.possible_escort((math.nan,0.,0.)) and f1.possible_escort((math.inf,0.,0.));n+=4
 E=[((60000.,0.,-3000.),(0.,0.,0.)),((120000.,0.,-10000.),(0.,250.,0.))]
 assert f1.decide(0,E,[True])==(False,None,'no target') and f1.decide(3,E,[True])==(False,None,'target beyond the track list');n+=2
 assert f1.decide(2,E,[True])==(False,1,'possible escort exempt');n+=1
 assert f1.decide(1,E,[False,True])[:2]==(True,0) and f1.decide(1,E,[])[:2]==(False,0) and f1.decide(1,E,[False])[:2]==(False,0);n+=3
 for bad in (True,1.5):
  try:f1.decide(bad,E,[]);raise AssertionError('non-integer target accepted')
  except ValueError:n+=1
 assert f1.decide(1.0,E,[True])[0];n+=1
 return n

def main():
 source=zipfile.ZipFile(BASE).read('R8ContestPyAgentSample01.py').decode();patched=transform(source)
 assert restore(patched)==source
 def deploy(tree):return next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
 ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:Vec([0]*shape[0]),array=lambda a:Vec(a),float32=float,inf=float('inf'),linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
  atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=fake_rnorm,_s1_apply_turn=adapter.apply_turn)
 functions=[]
 for tree in (ast.parse(source),ast.parse(patched)):
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-F1-deploy>','exec'),local);functions.append(local['deploy'])
 adapter.STRIKERS=1;adapter.FIRE_DISCIPLINE=True;s1_adapter.STRIKERS=1
 cases=vetoed=prevented=exempt_cases=0
 for own,mws,turn,scene,missiles in itertools.product(('F1','F3','F4'),(False,True),(5,9),SCENES,MISSILES):
  for target in range(0,len(SCENES[scene])+2):
   if target>5:continue  # target行動は0〜maxEnemyNum
   CLOCK['t']=0.;incoming=dict(turn=turn,pitch=4,target=target,shotInterval=3,shotThreshold=2);before=copy.deepcopy(incoming)
   a0,name,raw=agent(own,missiles,scene)
   if mws:a0.mws[0]=[types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))]
   want=dict(s1_adapter.apply_turn(a0,0,name,a0.ourMotion[0],a0.ourObservables[0],a0.mws[0],dict(incoming)))
   veto=expected_veto(scene,missiles,target)
   if veto:want['target']=0
   outputs=[]
   for i,fn in enumerate(functions):
    a,name,raw=agent(own,missiles,scene)
    if mws:a.mws[0]=[types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))]
    actual=[dict(want)] if i==0 else [dict(incoming)]
    fn(a,actual);outputs.append(output(a,name))
    if i==1:
     assert actual==[incoming] and incoming==before
     d=a._s1_last_decision['f1']
     assert d['applied']==veto and d['nn_target']==target,(own,scene,missiles,target,d)
     if 1<=target<=len(SCENES[scene]):
      assert d['track_index']==target-1 and d['exempt']==(TRACKS[SCENES[scene][target-1]][0][0]>=90000.)
      if d['exempt']:assert d['inflight'] is None
      else:
       names=[name]+[n for n in ('F1','F2','F3','F4','Escort') if n!=name]
       exp=[[ii,j,m['target']['id']==SCENES[scene][target-1]] for ii,n in enumerate(names) for j,m in enumerate(raw[n]['weapon']['missiles']) if m['isAlive'] and m['hasLaunched']]
       assert d['inflight']==exp,(d['inflight'],exp)
     else:assert d['track_index'] is None and d['inflight'] is None
   assert outputs[0]==outputs[1],(own,mws,turn,scene,missiles,target)
   if veto:
    vetoed+=1
    # 規則が無ければ撃っていた（射程・間隔・同時飛翔数の既存ゲートを通る）場面で、実際に発射が止まったこと
    a,name,raw=agent(own,missiles,scene);functions[0](a,[dict(incoming)])
    if a.actionInfos[name].launchFlag:prevented+=1;assert not outputs[1]['info']['launchFlag']
   exempt_cases+=1<=target<=len(SCENES[scene]) and TRACKS[SCENES[scene][target-1]][0][0]>=90000. and any(al and la and t==SCENES[scene][target-1] for o,al,la,t in MISSILES[missiles])
   cases+=1
 assert vetoed>0 and prevented>0 and exempt_cases>0
 # inflight の記録：自軍全機の飛行中の弾を、機体順・弾順に [機体, 弾, 同じ対象か] で返す
 a,name,raw=agent('F4','mixed',4);r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(turn=5,pitch=4,target=3,shotInterval=3,shotThreshold=2))
 d=a._s1_last_decision['f1'];names=[name]+[n for n in ('F1','F2','F3','F4','Escort') if n!=name]
 assert d['inflight']==[[names.index('F4'),0,False],[names.index('F2'),0,True]] and d['applied'] and r['target']==0,d
 # 旗をfalseにすると、元のS1 adapterと返す行動・判断が完全一致（f1の記録も付かない）
 adapter.FIRE_DISCIPLINE=False;equal=0
 for own,mws,turn,scene,missiles in itertools.product(('F1','F2','F3','F4'),(False,True),range(11),SCENES,('none','FA_flying','mixed')):
  got=[]
  for mod in (adapter,s1_adapter):
   a,name,raw=agent(own,missiles,scene)
   m=[types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))] if mws else []
   action=dict(turn=turn,pitch=4,target=min(1,len(SCENES[scene])),shotInterval=1,shotThreshold=2)
   result=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],m,action)
   got.append((result,a._s1_last_decision,result is action))
  assert got[0]==got[1];equal+=1
 adapter.FIRE_DISCIPLINE=True
 # 失敗の切り分け：Track3Dの組み立てが例外でも、S1aの行動（turnの差し替えを含む）のまま返す
 BREAK['ident']='FA'
 a,name,raw=agent('F4','FA_flying',2);incoming=dict(turn=5,pitch=4,target=1,shotInterval=3,shotThreshold=2)
 a0,_,_=agent('F4','FA_flying',2);want=s1_adapter.apply_turn(a0,0,name,a0.ourMotion[0],a0.ourObservables[0],[],dict(incoming))
 r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],incoming)
 assert r==want and r['target']==1 and a._s1_last_decision['f1']['reason'].startswith('invalid:') and not a._s1_last_decision['f1']['applied']
 BREAK['ident']=None
 # 航跡一覧と合法snapshotの長さが食い違う・snapshotが作れないときも何も変えない
 a,name,raw=agent('F1','FA_flying',2);del raw['F1']['spec']['weapon']['numMsls']
 r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(turn=5,pitch=4,target=1,shotInterval=3,shotThreshold=2))
 assert r['target']==1 and a._s1_last_decision['mode']=='R0_INVALID' and a._s1_last_decision['f1']['reason']=='no legal snapshot'
 # 支援機（非突破役）でも、自機MWS中でもF1は掛かる。突破役のturn差し替えとF1は両立する
 for own,m in (('F1',[]),('F4',[types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))]),('F4',[])):
  a,name,raw=agent(own,'FA_flying',2);action=dict(turn=5,pitch=4,target=1,shotInterval=3,shotThreshold=2)
  r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],m,action)
  assert r['target']==0 and action['target']==1 and r is not action
  if own=='F4' and not m:assert a._s1_last_decision['intervenes'] and r['turn']==a._s1_last_decision['applied_turn']
 units=reference_units()
 imports=set()
 for f in ('f1_reference.py','s1_adapter.py'):
  tree=ast.parse((HERE/'helpers'/f).read_text())
  imports|={n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import)}|{n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math'},imports
 assert sha(HERE/'helpers/s1_reference.py')==sha(S1_HELPERS/'s1_reference.py')
 assert '.truth' not in (HERE/'helpers/s1_adapter.py').read_text() and '.truth' not in (HERE/'helpers/f1_reference.py').read_text()
 checks=dict(status='passed',actual_complete_deploy_comparisons=cases,vetoed_cases=vetoed,vetoed_cases_where_R0_gate_would_have_launched=prevented,
   exempt_cases_with_friendly_missile_in_flight=exempt_cases,flags_off_equal_to_original_S1_adapter_cases=equal,reference_unit_checks=units,
   failure_isolation_checked=True,support_fighters_and_self_MWS_covered=True,inflight_record_order_checked=True,
   stdlib_only_imports=sorted(imports),s1_reference_bytes_equal_S1=True,track_truth_not_referenced_in_submission_modules=True,
   same_target_by_official_isSame=True,native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py',*('helpers/'+h for h in HELPERS),'helpers/s1_arm.py')})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})

if __name__=='__main__':main()
