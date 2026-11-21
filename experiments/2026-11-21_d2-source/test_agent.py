"""D2 adapterを、実R0 deploy全体（stdlibの境界stub）で照合する。native互換性は別途Kaggle。
期待値は「元のS1 adapter（S1 sourceの実bytes）が返す行動」に、この検査内で独立に書いたD2の規則（侵入航跡ごとに近い順2機の支援機が担当）と
W1の規則（突破役・残り弾2発以下・護衛でない航跡ならtarget=0）をこの順に重ねたもの。旗の切り替えでW1・P1・S1のadapterと一致することも確かめる。"""
import ast,copy,itertools,math,sys,types,zipfile
from common import HERE,ROOT,save,sha
from package import BASE,transform,restore,ARMS,arm_source,HELPERS
S1_HELPERS=ROOT/'experiments/2026-11-14_s1-source/helpers'
P1_HELPERS=ROOT/'experiments/2026-11-19_p1-source/helpers'
W1_HELPERS=ROOT/'experiments/2026-11-20_w1-source/helpers'
for name,path in (('d2_test',HERE/'helpers'),('w1_orig',W1_HELPERS),('p1_orig',P1_HELPERS),('s1_orig',S1_HELPERS)):
 pkg=types.ModuleType(name);pkg.__path__=[str(path)];sys.modules[name]=pkg
import d2_test.s1_adapter as adapter
import d2_test.w1_reference as w1
import d2_test.d2_reference as d2
import d2_test.s1_reference as s1ref
import w1_orig.s1_adapter as w1_adapter
import p1_orig.s1_adapter as p1_adapter
import s1_orig.s1_adapter as s1_adapter

RANGE=dict(value=.1);CLOCK=dict(t=0.);BREAK=dict(ident=None)
def fake_rnorm(*args):return RANGE['value']
fake=types.ModuleType('d2_fake_agent_module');fake.calcRNorm=fake_rnorm;sys.modules['d2_fake_agent_module']=fake
class AgentStub(types.SimpleNamespace):pass
AgentStub.__module__='d2_fake_agent_module'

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
            RECEDE=((-5000.,5000.,-3000.),(-300.,300.,0.)),SLOW=((-5000.,0.,-3000.),(100.,0.,0.)),EDGE_X=((0.,8000.,-3000.),(0.,-400.,0.)),
            ESC_LOW=((125000.,30000.,-9000.),(0.,250.,0.)),ESC_FAST=((125000.,-30000.,-10000.),(0.,400.,0.)))
SCENES={0:(),1:('FA',),2:('IN_NEAR',),3:('FA','IN_NEAR','ESC'),4:('IN_FAR','OUT_HALF','RECEDE','SLOW','EDGE_X'),
        5:('FA','IN_NEAR2','IN_NEAR','IN_FAR'),6:('FA','ESC','OUT_HALF','RECEDE','SLOW','IN_NEAR'),7:('IN_NEAR2','FA'),
        8:('ESC','ESC_LOW','ESC_FAST','FA'),9:('ESC_LOW','ESC')}
ESCORT_TRACKS={'ESC'}   # 独立の期待値：x 105〜155km・高度10000±500m・水平速度180〜330m/s を満たすのは ESC だけ（ESC_LOWは高度、ESC_FASTは速度で外れる）
AMMO=dict(v=4)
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
 team=Origin(0);raw={n:obs() if n!='Escort' else obs(0,0,16,False) for n in positions};raw[own]=obs(AMMO['v'])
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

def expected_d2(own,scene,target,turn,strikers,mws,assignees=2):
 """D2の規則を独立に書いた期待値 (target, turn)：突破役でなく自機MWSが無いとき、先頭5つの航跡のうち x<0 で護衛対象機（原点）への
 水平接近速度>150m/s のものごとに、近い順に assignees 機の支援機（同点は名前順）のうち50km以内の機を担当。自機が担当の航跡のうち最寄りへ
 target を向け、turn を見越し点（位置＋速度×min(60, 距離/500)）の方位を機体基準にした値に最も近い表の番号にする。"""
 if strikers is None or own in strikers or mws:return target,turn
 P=LAYOUTS[LAYOUT['name']];tracks=SCENES[scene][:5];E=P['Escort'];support=sorted(n for n in ('F1','F2','F3','F4') if n not in strikers);mine=[]
 for k,n in enumerate(tracks):
  (x,y,_),(vx,vy,_)=TRACKS[n];d=math.hypot(E[0]-x,E[1]-y)
  if not (x<0 and (vx*(E[0]-x)+vy*(E[1]-y))/d>150):continue
  for dist,who in sorted((math.hypot(P[f][0]-x,P[f][1]-y),f) for f in support)[:assignees]:
   if dist<=50000 and who==own:mine.append((dist,k))
 if not mine:return target,turn
 dist,k=min(mine);(x,y,_),(vx,vy,_)=TRACKS[tracks[k]];tau=min(60.,dist/500.);me=P[own]
 bearing=math.atan2(y+vy*tau-me[1],x+vx*tau-me[0]);rel=math.atan2(math.sin(bearing-YAW),math.cos(bearing-YAW))
 table=[math.radians(v) for v in (-45,-30,-15,-10,-5,0,5,10,15,30,45)];err=[abs(v-rel) for v in table];low=min(err)
 ties=[i for i,e in enumerate(err) if abs(e-low)<=1e-12]
 return k+1,(turn if turn in ties else min(ties))

def expected_w1(own,scene,target,strikers,ammo):
 """W1の規則を独立に書いた期待値（target）：S1の突破役で、残り弾が2発以下、targetが航跡一覧（先頭5つ）の中の護衛でない航跡を指すなら0。"""
 if strikers is None or own not in strikers or ammo>2 or target==0:return target
 tracks=SCENES[scene][:5]
 if target>len(tracks):return target
 return target if tracks[target-1] in ESCORT_TRACKS else 0

def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)

def reference_units():
 n=0
 assert w1.RESERVE==2;n+=1
 esc=s1ref.is_escort_track
 E=[((125000.,0.,-10000.),(0.,250.,0.)),((60000.,0.,-3000.),(-400.,0.,0.)),((125000.,0.,-9000.),(0.,250.,0.))]
 assert esc(*E[0]) and not esc(*E[1]) and not esc(*E[2]);n+=3
 keep=lambda r,reason:(not r['applied'] and r['reason']==reason)
 assert keep(w1.decide('S',2,None,1,E,5,esc),'no S1 roles') and keep(w1.decide('A',2,['S'],1,E,5,esc),'not striker');n+=2
 assert keep(w1.decide('S',2,['S'],3,E,5,esc),'ammo above reserve') and keep(w1.decide('S',0,['S'],1,E,5,esc),'no target');n+=2
 r=w1.decide('S',1,['S'],2,E,5,esc);assert keep(r,'escort track') and r['escort_track'] is True and r['applied_target']==1;n+=1
 for target,ammo in ((2,2),(3,1),(2,0)):
  r=w1.decide('S',target,['S'],ammo,E,5,esc);assert r==dict(applied=True,applied_target=0,ammo=ammo,escort_track=False,reason='hold fire for the escort'),r;n+=1
 assert keep(w1.decide('S',4,['S'],1,E,5,esc),'target outside the track list') and keep(w1.decide('S',3,['S'],1,E,2,esc),'target outside the track list');n+=2
 assert keep(w1.decide('S',1,['S'],1,[((math.nan,0.,0.),(0.,0.,0.))],5,esc),'non-finite target track');n+=1
 assert w1.decide('S',2,['A','S'],2,E,5,esc)['applied'];n+=1   # K=2でも突破役なら掛かる
 for bad in ((True,5,1),(1.5,5,1),(-1,5,1),(1,0,1),(1,True,1),(1,5,-1),(1,5,1.5),(1,5,True)):
  try:w1.decide('S',bad[0],['S'],bad[2],E,bad[1],esc);raise AssertionError('invalid input accepted %r'%(bad,))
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
 adapter.STRIKERS=1;adapter.INCOMING_RETARGET=True;adapter.AMMO_RESERVE=True;adapter.DUAL_ENGAGE=True;w1_adapter.STRIKERS=1;w1_adapter.INCOMING_RETARGET=True;w1_adapter.AMMO_RESERVE=True;p1_adapter.STRIKERS=1;p1_adapter.INCOMING_RETARGET=True;s1_adapter.STRIKERS=1
 def mws_list(on):return [types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))] if on else []
 def full_deploy(mutate=None):
  cases=held=striker_cases=escort_kept=0;held_mws=0;launch_blocked=0;dual_extra=0
  for layout,own,mws,turn,scene,ammo in itertools.product(LAYOUTS,('F1','F2','F3','F4'),(False,True),(5,9),SCENES,(1,2,3,4)):
   LAYOUT['name']=layout;AMMO['v']=ammo
   for target in range(0,min(len(SCENES[scene]),5)+1):
    CLOCK['t']=0.;incoming=dict(turn=turn,pitch=4,target=target,shotInterval=3,shotThreshold=2);before=copy.deepcopy(incoming)
    a0,name,raw=agent(own,'none',scene);a0.mws[0]=mws_list(mws)
    want=dict(s1_adapter.apply_turn(a0,0,name,a0.ourMotion[0],a0.ourObservables[0],a0.mws[0],dict(incoming)))
    strikers=a0._s1_last_decision.get('strikers');strikers=None if strikers is None else list(strikers)
    after_p1,want['turn']=expected_d2(own,scene,target,want['turn'],strikers,mws)
    engaged_d2=expected_d2(own,scene,target,-1,strikers,mws)[1]!=-1;engaged_p1=expected_d2(own,scene,target,-1,strikers,mws,1)[1]!=-1
    dual_extra+=engaged_d2 and not engaged_p1
    new=expected_w1(own,scene,after_p1,strikers,ammo);want['target']=new
    outputs=[]
    for k,fn in enumerate(functions):
     a,name,raw=agent(own,'none',scene);a.mws[0]=mws_list(mws)
     actual=[dict(want)] if k==0 else [dict(incoming)]
     fn(a,actual);outputs.append(output(a,name))
     if k==1:
      assert actual==[incoming] and incoming==before
      d=a._s1_last_decision;r=d['w1']
      assert r['nn_target']==after_p1 and r['applied_target']==new and r['applied']==(new!=after_p1) and not r['reason'].startswith('invalid'),(layout,own,scene,target,ammo,r,new)
      assert d['p1']['applied_target']==after_p1 and d['p1']['applied']==engaged_d2,(layout,own,scene,target,d['p1'])
    if mutate is None:assert outputs[0]==outputs[1],(layout,own,mws,turn,scene,target,ammo)
    elif outputs[0]!=outputs[1]:return 'detected'
    if new!=after_p1:
     held+=1;held_mws+=mws;launch_blocked+=not outputs[1]['info']['launchFlag']
    striker_cases+=strikers is not None and own in strikers
    escort_kept+=strikers is not None and own in strikers and ammo<=2 and after_p1>0 and SCENES[scene][after_p1-1] in ESCORT_TRACKS
    cases+=1
  return cases,held,held_mws,striker_cases,escort_kept,launch_blocked,dual_extra
 cases,held,held_mws,striker_cases,escort_kept,launch_blocked,dual_extra=full_deploy()
 LAYOUT['name']='A';AMMO['v']=4
 assert held>0 and held_mws>0 and escort_kept>0 and striker_cases>0 and dual_extra>0
 # 変異：温存の発数を1・3に変えると、独立の期待値との食い違いで必ず検出される
 mutants={}
 for value in (1,3):
  w1.RESERVE=value
  try:mutants[value]=full_deploy(mutate=value)
  except AssertionError:mutants[value]='detected'
  w1.RESERVE=2
 for value in (1,3):
  d2.ASSIGNEES=value
  try:mutants['ASSIGNEES=%d'%value]=full_deploy(mutate=value)
  except AssertionError:mutants['ASSIGNEES=%d'%value]='detected'
  d2.ASSIGNEES=2
 assert all(v=='detected' for v in mutants.values()),mutants
 # 旗：AMMO_RESERVE=false ならP1 adapterと、両方falseならS1 adapterと、返す行動・判断が完全一致（w1の記録も付かない）
 equal_p1=equal_s1=0
 equal_w1=0
 for flags,ref,counter in (((True,True,False),w1_adapter,'w1'),((True,False,False),p1_adapter,'p1'),((False,False,False),s1_adapter,'s1')):
  adapter.INCOMING_RETARGET,adapter.AMMO_RESERVE,adapter.DUAL_ENGAGE=flags;p1_adapter.INCOMING_RETARGET=True;w1_adapter.INCOMING_RETARGET=True;w1_adapter.AMMO_RESERVE=True
  for own,mws,turn,scene,ammo in itertools.product(('F1','F2','F3','F4'),(False,True),range(11),SCENES,(1,2,4)):
   AMMO['v']=ammo;got=[]
   for mod in (adapter,ref):
    a,name,raw=agent(own,'none',scene)
    action=dict(turn=turn,pitch=4,target=min(2,len(SCENES[scene])),shotInterval=1,shotThreshold=2)
    result=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],mws_list(mws),action)
    got.append((result,a._s1_last_decision,result is action))
   assert got[0]==got[1] and (counter=='w1' or 'w1' not in got[0][1])
   if counter=='p1':equal_p1+=1
   elif counter=='w1':equal_w1+=1
   else:equal_s1+=1
 adapter.INCOMING_RETARGET,adapter.AMMO_RESERVE,adapter.DUAL_ENGAGE=True,True,True;AMMO['v']=4
 # 失敗の切り分け：W1の判定が例外でも、P1の行動のまま返す
 AMMO['v']=1;a,name,raw=agent('F4','none',1);a.maxEnemyNum=0;incoming=dict(turn=5,pitch=4,target=1,shotInterval=3,shotThreshold=2)
 a0,_,_=agent('F4','none',1);a0.maxEnemyNum=0;want=w1_adapter.apply_turn(a0,0,name,a0.ourMotion[0],a0.ourObservables[0],[],dict(incoming));want['target']=incoming['target']
 r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],incoming)
 assert r==want and r['target']==1 and a._s1_last_decision['w1']['reason'].startswith('invalid:') and not a._s1_last_decision['w1']['applied']
 # 合法snapshotが作れないときも何も変えない
 a,name,raw=agent('F4','none',1);del raw['F4']['spec']['weapon']['numMsls']
 r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(turn=5,pitch=4,target=1,shotInterval=3,shotThreshold=2))
 assert r['target']==1 and a._s1_last_decision['mode']=='R0_INVALID' and a._s1_last_decision['w1']['reason']=='no legal snapshot'
 # 突破役で残り1発：戦闘機の航跡へは撃たない、護衛の航跡へは撃つ。支援機・残り3発には掛からない
 for own,ammo,scene,target,exp in (('F4',1,1,1,0),('F4',1,3,3,3),('F1',1,1,1,1),('F4',3,1,1,1),('F4',2,8,2,0),('F4',2,8,3,0),('F4',2,8,1,1)):
  AMMO['v']=ammo;a,name,raw=agent(own,'none',scene);action=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
  r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],action)
  assert r['target']==exp and action['target']==target,(own,ammo,scene,target,r,a._s1_last_decision)
 AMMO['v']=4
 units=reference_units()
 imports=set()
 for f in ('p1_reference.py','w1_reference.py','d2_reference.py','s1_adapter.py'):
  tree=ast.parse((HERE/'helpers'/f).read_text())
  imports|={n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import)}|{n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math'},imports
 assert sha(HERE/'helpers/s1_reference.py')==sha(S1_HELPERS/'s1_reference.py')
 assert sha(HERE/'helpers/p1_reference.py')==sha(P1_HELPERS/'p1_reference.py') and sha(HERE/'helpers/w1_reference.py')==sha(W1_HELPERS/'w1_reference.py')
 for f in ('s1_adapter.py','p1_reference.py','w1_reference.py','d2_reference.py'):
  text=(HERE/'helpers'/f).read_text();assert '.truth' not in text and 'isSame' not in text,f
 checks=dict(status='passed',actual_complete_deploy_comparisons=cases,held_fire_cases=held,held_fire_cases_under_own_MWS=held_mws,held_fire_cases_launch_blocked=launch_blocked,
   escort_target_kept_cases=escort_kept,striker_cases=striker_cases,dual_extra_engaged_cases=dual_extra,mutants=mutants,dual_off_equal_to_W1_adapter_cases=equal_w1,only_P1_equal_to_P1_adapter_cases=equal_p1,all_flags_off_equal_to_S1_adapter_cases=equal_s1,
   reference_unit_checks=units,failure_isolation_checked=True,stdlib_only_imports=sorted(imports),s1_reference_bytes_equal_S1=True,p1_reference_bytes_equal_P1=True,w1_reference_bytes_equal_W1=True,
   track_truth_not_referenced_in_submission_modules=True,native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py',*('helpers/'+h for h in HELPERS),'helpers/s1_arm.py')})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})

if __name__=='__main__':main()
