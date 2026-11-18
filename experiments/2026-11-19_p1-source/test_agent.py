"""P1 adapterを、実R0 deploy全体（stdlibの境界stub）で照合する。native互換性は別途Kaggle。
期待値は「元のS1 adapter（S1 sourceの実bytes）が返す行動」に、この検査内で独立に書いたP1の規則（targetを付け替える条件）を重ねたもの。"""
import ast,copy,itertools,math,sys,types,zipfile
from common import HERE,ROOT,save,sha
from package import BASE,transform,restore,ARMS,arm_source,HELPERS
S1_HELPERS=ROOT/'experiments/2026-11-14_s1-source/helpers'
for name,path in (('p1_test',HERE/'helpers'),('s1_orig',S1_HELPERS)):
 pkg=types.ModuleType(name);pkg.__path__=[str(path)];sys.modules[name]=pkg
import p1_test.s1_adapter as adapter
import p1_test.p1_reference as p1
import s1_orig.s1_adapter as s1_adapter

RANGE=dict(value=.1);CLOCK=dict(t=0.);BREAK=dict(ident=None)
def fake_rnorm(*args):return RANGE['value']
fake=types.ModuleType('p1_fake_agent_module');fake.calcRNorm=fake_rnorm;sys.modules['p1_fake_agent_module']=fake
class AgentStub(types.SimpleNamespace):pass
AgentStub.__module__='p1_fake_agent_module'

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

# 自チーム座標。自軍護衛対象機は原点、味方はx=10〜40km（F4が最前＝突破役）。
TRACKS=dict(FA=((60000.,20000.,-3000.),(-400.,0.,0.)),ESC=((125000.,0.,-10000.),(0.,250.,0.)),
            IN_NEAR=((-10000.,20000.,-3000.),(200.,-400.,0.)),IN_NEAR2=((-2000.,-15000.,-3000.),(100.,450.,0.)),
            IN_FAR=((-30000.,-60000.,-3000.),(100.,400.,0.)),OUT_HALF=((5000.,10000.,-3000.),(-300.,-300.,0.)),
            RECEDE=((-5000.,5000.,-3000.),(-300.,300.,0.)),SLOW=((-5000.,0.,-3000.),(100.,0.,0.)),EDGE_X=((0.,8000.,-3000.),(0.,-400.,0.)))
SCENES={0:(),1:('FA',),2:('IN_NEAR',),3:('FA','IN_NEAR','ESC'),4:('IN_FAR','OUT_HALF','RECEDE','SLOW','EDGE_X'),
        5:('FA','IN_NEAR2','IN_NEAR','IN_FAR'),6:('FA','ESC','OUT_HALF','RECEDE','SLOW','IN_NEAR'),7:('IN_NEAR2','FA')}
MISSILES={'none':()}
LAYOUTS={'A':dict(F1=(10000,0,-10000),F2=(20000,0,-10000),F3=(30000,0,-10000),F4=(40000,0,-10000),Escort=(0,0,-10000)),
         'B':dict(F1=(40000,30000,-10000),F2=(5000,-20000,-10000),F3=(30000,0,-10000),F4=(60000,0,-10000),Escort=(0,0,-10000))}
LAYOUT=dict(name='A')
YAW=.7

def obs(ammo=4,initial=4,rcs=1,radar=True):
 o=dict(isAlive=True,weapon=dict(remMsls=ammo,missiles=[]),spec=dict(weapon=dict(numMsls=initial),stealth=dict(rcsScale=rcs),sensor={}),sensor=dict(mws=dict(track=[])))
 if radar:o['spec']['sensor']['radar']={}
 return o

def agent(own='F4',missiles='none',scene=0):
 order=('F1','F2','F3','F4','Escort')
 positions=LAYOUTS[LAYOUT['name']]
 team=Origin(0);raw={n:obs() if n!='Escort' else obs(0,0,16,False) for n in positions}
 for owner,alive,launched,target in MISSILES[missiles]:
  p,v=TRACKS[target];raw[own if owner=='OWN' else owner]['weapon']['missiles'].append(dict(isAlive=alive,hasLaunched=launched,target=dict(p=list(p),v=list(v),id=target),mode='GUIDED'))
 raw[own]['shared']=dict(fighter={n:raw[n] for n in order if n!=own})
 names=[own]+[n for n in order if n!=own];motions=[Motion(team.relBtoP(positions[n]),team.relBtoP((300,0,0)),yaw=YAW) for n in names]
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

def expected_action(own,scene,target,turn,strikers,mws):
 """P1の規則を独立に書いた期待値 (target, turn)：突破役でなく自機MWSが無いとき、先頭5つの航跡のうち x<0 で護衛対象機（原点）への
 水平接近速度>150m/s のものごとに、最寄りの支援機（同点は名前順）が50km以内なら担当。自機が担当の航跡のうち最寄りへ
 target を向け、turn を見越し点（位置＋速度×min(60, 距離/500)）の方位を機体基準にした値に最も近い表の番号にする。"""
 if strikers is None or own in strikers or mws:return target,turn
 P=LAYOUTS[LAYOUT['name']];tracks=SCENES[scene][:5];E=P['Escort'];support=sorted(n for n in ('F1','F2','F3','F4') if n not in strikers);mine=[]
 for k,n in enumerate(tracks):
  (x,y,_),(vx,vy,_)=TRACKS[n];d=math.hypot(E[0]-x,E[1]-y)
  if not (x<0 and (vx*(E[0]-x)+vy*(E[1]-y))/d>150):continue
  dist,who=min((math.hypot(P[f][0]-x,P[f][1]-y),f) for f in support)
  if dist<=50000 and who==own:mine.append((dist,k))
 if not mine:return target,turn
 dist,k=min(mine);(x,y,_),(vx,vy,_)=TRACKS[tracks[k]];tau=min(60.,dist/500.);me=P[own]
 bearing=math.atan2(y+vy*tau-me[1],x+vx*tau-me[0]);rel=math.atan2(math.sin(bearing-YAW),math.cos(bearing-YAW))
 table=[math.radians(v) for v in (-45,-30,-15,-10,-5,0,5,10,15,30,45)];err=[abs(v-rel) for v in table];low=min(err)
 ties=[i for i,e in enumerate(err) if abs(e-low)<=1e-12]
 return k+1,(turn if turn in ties else min(ties))

def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)

def reference_units():
 n=0
 assert (p1.OWN_HALF_X_MAX_M,p1.CLOSING_MIN_MPS,p1.ENGAGE_RANGE_M,p1.LEAD_SPEED_MPS,p1.LEAD_MAX_S)==(0.,150.,50000.,500.,60.);n+=1
 E=(0.,0.,-10000.)
 assert p1.incoming((-1.,0.,0.),(151.,0.,0.),E) and not p1.incoming((0.,0.,0.),(-151.,0.,0.),(-100.,0.,0.)) and not p1.incoming((-1000.,0.,0.),(150.,0.,0.),E);n+=3
 assert not p1.incoming((math.nan,0.,0.),(300.,0.,0.),E) and not p1.incoming((-1000.,0.,0.),(math.inf,0.,0.),E) and not p1.incoming((0.,0.,0.),(300.,0.,0.),(0.,0.,0.));n+=3
 F=[('A',(10000.,0.,-10000.)),('B',(30000.,0.,-10000.)),('S',(60000.,0.,-10000.))];T=[((-1000.,0.,0.),(300.,0.,0.)),((-500.,30000.,0.),(0.,-400.,0.))]
 r=p1.decide('A',0,F,E,T,['S'],5,False)
 assert (r['applied'],r['applied_target'],r['track_index'],r['reason'])==(True,1,0,'engage the assigned incoming track');n+=1
 assert abs(r['bearing']-math.atan2(0.,-1000.+300.*(11000./500.)-10000.))<1e-15;n+=1
 r=p1.decide('B',0,F,E,T,['S'],5,False);assert r['reason']=='assigned to another support fighter' and not r['applied'];n+=1
 assert p1.decide('S',0,F,E,T,['S'],5,False)['reason']=='striker' and p1.decide('A',0,F,E,T,None,5,False)['reason']=='no S1 roles';n+=2
 assert p1.decide('A',2,F,E,T,['S'],5,True)==dict(applied=False,applied_target=2,track_index=None,bearing=None,reason='own MWS');n+=1
 assert p1.decide('A',2,F,E,T,['S'],5,None)['reason']=='unknown own MWS';n+=1
 assert p1.decide('A',0,F,E,[((60000.,0.,0.),(-400.,0.,0.))]+T,['S'],1,False)['reason']=='no incoming track';n+=1
 r=p1.decide('A',2,F,E,T,['S'],5,False);assert r['applied'] and r['applied_target']==1;n+=1   # NNの標的が別の侵入航跡でも、担当の最寄りへ
 r=p1.decide('B',0,F,E,T,['A','S'],5,False);assert r['applied'] and r['applied_target']==1;n+=1
 r=p1.decide('A',0,[('A',(70000.,0.,0.)),('B',(0.,90000.,0.)),('S',(0.,0.,0.))],E,T,['S'],5,False);assert r['reason']=='incoming track beyond engage range';n+=1
 # 同点は名前の順：A と B が同じ距離なら A が担当
 G=[('B',(0.,10000.,0.)),('A',(0.,-10000.,0.)),('S',(90000.,0.,0.))];U=[((-1.,0.,0.),(300.,0.,0.))]
 assert p1.decide('A',0,G,E,U,['S'],5,False)['applied'] and not p1.decide('B',0,G,E,U,['S'],5,False)['applied'];n+=2
 r=p1.decide('A',0,F,E,[((-1000.,0.,0.),(300.,0.,0.))],['S'],5,False)
 tau=min(60.,11000./500.);assert abs(r['bearing']-math.atan2(0.,-1000.+300.*tau-10000.))<1e-15;n+=1
 far=p1.decide('A',0,[('A',(10000.,25000.,0.)),('S',(90000.,0.,0.))],E,[((-30000.,0.,0.),(400.,0.,0.))],['S'],5,False)
 assert abs(far['bearing']-math.atan2(0.-25000.,-30000.+400.*60.-10000.))<1e-15;n+=1   # 見越しは60秒まで
 for bad in ((True,5),(1.5,5),(0,0),(0,True)):
  try:p1.decide('A',bad[0],F,E,T,['S'],bad[1],False);raise AssertionError('invalid input accepted')
  except ValueError:n+=1
 try:p1.decide('C',0,F,E,T,['S'],5,False);raise AssertionError('missing own accepted')
 except ValueError:n+=1
 return n

def main():
 source=zipfile.ZipFile(BASE).read('R8ContestPyAgentSample01.py').decode();patched=transform(source)
 assert restore(patched)==source
 def deploy(tree):return next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
 ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:Vec([0]*shape[0]),array=lambda a:Vec(a),float32=float,inf=float('inf'),linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
  atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=fake_rnorm,_s1_apply_turn=adapter.apply_turn)
 functions=[]
 for tree in (ast.parse(source),ast.parse(patched)):
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-P1-deploy>','exec'),local);functions.append(local['deploy'])
 adapter.STRIKERS=1;adapter.INCOMING_RETARGET=True;s1_adapter.STRIKERS=1
 cases=retargeted=launched_new=striker_cases=turned=0;assigned=set()
 for layout,own,mws,turn,scene in itertools.product(LAYOUTS,('F1','F2','F3','F4'),(False,True),(5,9),SCENES):
  LAYOUT['name']=layout
  for target in range(0,min(len(SCENES[scene]),5)+2):
   if target>5:continue  # target行動は0〜maxEnemyNum
   CLOCK['t']=0.;incoming=dict(turn=turn,pitch=4,target=target,shotInterval=3,shotThreshold=2);before=copy.deepcopy(incoming)
   a0,name,raw=agent(own,'none',scene)
   if mws:a0.mws[0]=[types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))]
   want=dict(s1_adapter.apply_turn(a0,0,name,a0.ourMotion[0],a0.ourObservables[0],a0.mws[0],dict(incoming)))
   strikers=a0._s1_last_decision.get('strikers');strikers=None if strikers is None else list(strikers)
   new,new_turn=expected_action(own,scene,target,want['turn'],strikers,mws)
   applied_expected=expected_action(own,scene,target,-1,strikers,mws)[1]!=-1
   want['target']=new;want['turn']=new_turn
   outputs=[]
   for i,fn in enumerate(functions):
    a,name,raw=agent(own,'none',scene)
    if mws:a.mws[0]=[types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))]
    actual=[dict(want)] if i==0 else [dict(incoming)]
    fn(a,actual);outputs.append(output(a,name))
    if i==1:
     assert actual==[incoming] and incoming==before
     d=a._s1_last_decision['p1']
     assert d['applied']==applied_expected and d['nn_target']==target and d['applied_target']==new and d['applied_turn']==new_turn,(layout,own,scene,target,d,new,new_turn)
     assert a._s1_last_decision['applied_turn']==new_turn and not d['reason'].startswith('invalid'),d
   assert outputs[0]==outputs[1],(layout,own,mws,turn,scene,target)
   if applied_expected:
    retargeted+=new!=target;turned+=new_turn!=turn;assigned.add((layout,own))
    launched_new+=outputs[1]['info']['launchFlag'] and outputs[1]['info']['target']['id']==SCENES[scene][new-1]
   striker_cases+=strikers is not None and own in strikers
   cases+=1
 LAYOUT['name']='A'
 assert turned>0 and len({o for l,o in assigned})>=2,assigned
 assert retargeted>0 and launched_new>0 and striker_cases>0
 # 旗をfalseにすると、元のS1 adapterと返す行動・判断が完全一致（p1の記録も付かない）
 adapter.INCOMING_RETARGET=False;equal=0
 for own,mws,turn,scene in itertools.product(('F1','F2','F3','F4'),(False,True),range(11),SCENES):
  got=[]
  for mod in (adapter,s1_adapter):
   a,name,raw=agent(own,'none',scene)
   m=[types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))] if mws else []
   action=dict(turn=turn,pitch=4,target=min(1,len(SCENES[scene])),shotInterval=1,shotThreshold=2)
   result=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],m,action)
   got.append((result,a._s1_last_decision,result is action))
  assert got[0]==got[1];equal+=1
 adapter.INCOMING_RETARGET=True
 # 失敗の切り分け：判定が例外でも、S1aの行動（turnの差し替えを含む）のまま返す
 a,name,raw=agent('F1','none',2);a.maxEnemyNum=0;incoming=dict(turn=5,pitch=4,target=0,shotInterval=3,shotThreshold=2)
 a0,_,_=agent('F1','none',2);want=s1_adapter.apply_turn(a0,0,name,a0.ourMotion[0],a0.ourObservables[0],[],dict(incoming))
 r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],incoming)
 assert r==want and r['target']==0 and a._s1_last_decision['p1']['reason'].startswith('invalid:') and not a._s1_last_decision['p1']['applied']
 # 航跡一覧と合法snapshotが作れないときも何も変えない
 a,name,raw=agent('F1','none',2);del raw['F1']['spec']['weapon']['numMsls']
 r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(turn=5,pitch=4,target=0,shotInterval=3,shotThreshold=2))
 assert r['target']==0 and a._s1_last_decision['mode']=='R0_INVALID' and a._s1_last_decision['p1']['reason']=='no legal snapshot'
 # 担当の支援機には掛かり、自機MWS中・突破役には掛からない
 for own,m,exp in (('F1',[],1),('F1',[types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))],0),('F4',[],0)):
  a,name,raw=agent(own,'none',2);action=dict(turn=5,pitch=4,target=0,shotInterval=3,shotThreshold=2)
  r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],m,action)
  assert r['target']==exp and action['target']==0,(own,r,a._s1_last_decision)
  if own=='F4':assert a._s1_last_decision['p1']['reason']=='striker' and a._s1_last_decision['intervenes']
  if m:assert a._s1_last_decision['p1']['reason']=='own MWS' and r['turn']==5
 units=reference_units()
 imports=set()
 for f in ('p1_reference.py','s1_adapter.py'):
  tree=ast.parse((HERE/'helpers'/f).read_text())
  imports|={n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import)}|{n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math'},imports
 assert sha(HERE/'helpers/s1_reference.py')==sha(S1_HELPERS/'s1_reference.py')
 assert '.truth' not in (HERE/'helpers/s1_adapter.py').read_text() and '.truth' not in (HERE/'helpers/p1_reference.py').read_text() and 'isSame' not in (HERE/'helpers/p1_reference.py').read_text()
 checks=dict(status='passed',actual_complete_deploy_comparisons=cases,retargeted_cases=retargeted,turned_cases=turned,retargeted_cases_launched_at_new_target=launched_new,assigned_support_fighters=sorted(map(list,assigned)),
   striker_cases_unchanged=striker_cases,flags_off_equal_to_original_S1_adapter_cases=equal,reference_unit_checks=units,
   failure_isolation_checked=True,support_fighters_and_self_MWS_covered=True,
   stdlib_only_imports=sorted(imports),s1_reference_bytes_equal_S1=True,track_truth_not_referenced_in_submission_modules=True,
   native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py',*('helpers/'+h for h in HELPERS),'helpers/s1_arm.py')})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})

if __name__=='__main__':main()
