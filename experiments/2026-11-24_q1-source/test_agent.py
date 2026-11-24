"""Q1 adapterを、実R0 deploy全体（stdlibの境界stub）で照合する。native互換性は別途Kaggle。
期待値は「元のW2 adapter（W2 sourceの実bytes、W2の提出用ZIPと同一bytes、旗はW2D＝提出用ZIPと同じ）が返す行動」に、この検査内で独立に書いたQ1の規則
（S1の役割があり、自機が突破役でなく、target k>=1 が航跡一覧の範囲の航跡を指し、その航跡が護衛（ESC）でなく、
自機と航跡の3次元の位置・速度から計算した接近速度が300m/s未満のとき、targetを0にする。D2の担当の有無・残り弾・自機MWSによらない）を重ねたもの。
旗 SUPPORT_CLOSING_DISCIPLINE=false でW2 adapter と完全一致することも確かめる。"""
import ast,copy,itertools,math,sys,types,zipfile
from common import HERE,ROOT,save,sha
from package import BASE,transform,restore,ARMS,arm_source,HELPERS
W2_HELPERS=ROOT/'experiments/2026-11-23_w2-source/helpers'
for name,path in (('q1_test',HERE/'helpers'),('w2_orig',W2_HELPERS)):
 pkg=types.ModuleType(name);pkg.__path__=[str(path)];sys.modules[name]=pkg
import q1_test.s1_adapter as adapter
import q1_test.q1_reference as q1
import w2_orig.s1_adapter as w2_adapter

RANGE=dict(value=.1);CLOCK=dict(t=0.);BREAK=dict(ident=None)
def fake_rnorm(*args):return RANGE['value']
fake=types.ModuleType('q1_fake_agent_module');fake.calcRNorm=fake_rnorm;sys.modules['q1_fake_agent_module']=fake
class AgentStub(types.SimpleNamespace):pass
AgentStub.__module__='q1_fake_agent_module'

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
            ESC_LOW=((125000.,30000.,-9000.),(0.,250.,0.)),ESC_FAST=((125000.,-30000.,-10000.),(0.,400.,0.)),
            CLIMB=((45000.,3000.,-1000.),(-20.,0.,-250.)),HEAD_SLOW=((70000.,0.,-10000.),(-80.,0.,0.)),HEAD_MID=((80000.,5000.,-10000.),(-200.,0.,0.)))
SCENES={0:(),1:('FA',),2:('IN_NEAR',),3:('FA','IN_NEAR','ESC'),4:('IN_FAR','OUT_HALF','RECEDE','SLOW','EDGE_X'),
        5:('FA','IN_NEAR2','IN_NEAR','IN_FAR'),6:('FA','ESC','OUT_HALF','RECEDE','SLOW','IN_NEAR'),7:('IN_NEAR2','FA'),
        8:('ESC','ESC_LOW','ESC_FAST','FA'),9:('ESC_LOW','ESC'),10:('CLIMB','HEAD_SLOW','HEAD_MID','IN_NEAR')}
ESCORT_TRACKS={'ESC'}   # 独立の期待値：x 105〜155km・高度10000±500m・水平速度180〜330m/s を満たすのは ESC だけ（ESC_LOWは高度、ESC_FASTは速度で外れる）
AMMO=dict(v=4)
MISSILES={'none':()}
LAYOUTS={'A':dict(F1=(10000,0,-10000),F2=(20000,0,-10000),F3=(30000,0,-10000),F4=(40000,0,-10000),Escort=(0,0,-10000)),
         'B':dict(F1=(40000,30000,-10000),F2=(5000,-20000,-10000),F3=(30000,0,-10000),F4=(60000,0,-10000),Escort=(0,0,-10000))}
LAYOUT=dict(name='A');ALT=dict(v=None)
YAW=.7

def obs(ammo=4,initial=4,rcs=1,radar=True):
 o=dict(isAlive=True,weapon=dict(remMsls=ammo,missiles=[]),spec=dict(weapon=dict(numMsls=initial),stealth=dict(rcsScale=rcs),sensor={}),sensor=dict(mws=dict(track=[])))
 if radar:o['spec']['sensor']['radar']={}
 return o

def agent(own='F4',missiles='none',scene=0):
 order=('F1','F2','F3','F4','Escort')
 positions=dict(LAYOUTS[LAYOUT['name']])
 if ALT['v'] is not None:positions[own]=(positions[own][0],positions[own][1],-ALT['v'])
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



ALTITUDES=(None,2000.)
OWN_V=(300.,0.,0.)

def own_position(own):
 p=LAYOUTS[LAYOUT['name']][own]
 return (p[0],p[1],-ALT['v']) if ALT['v'] is not None else p

def independent_closing(own,k):
 """独立の期待値：自機と航跡の3次元の相対位置・相対速度から、距離が縮む速さ。"""
 op=own_position(own);p,v=TRACKS[k]
 d=[p[j]-op[j] for j in range(3)];r=math.sqrt(sum(x*x for x in d))
 return -sum((v[j]-OWN_V[j])*d[j] for j in range(3))/r

def expected_target(own,target,strikers,scene):
 """Q1の規則を独立に書いた期待値（target）。"""
 names=SCENES[scene]
 if strikers is None or own in strikers or target==0 or target>min(len(names),5):return target
 k=names[target-1]
 if k in ESCORT_TRACKS:return target
 return 0 if independent_closing(own,k)<300 else target

def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)

def reference_units():
 n=0
 esc=lambda p,v:p[0]>100000
 E=[((50000.,0.,-3000.),(-400.,0.,0.)),((120000.,0.,-10000.),(0.,250.,0.)),((20000.,0.,-3000.),(100.,0.,0.)),((math.nan,0.,0.),(0.,0.,0.)),((10000.,0.,-3000.),(0.,0.,0.))]
 op,ov=(10000.,0.,-3000.),(300.,0.,0.)
 keep=lambda r,reason,t=1:(not r['applied'] and r['reason']==reason and r['applied_target']==t)
 assert keep(q1.decide('A',1,None,op,ov,E,5,esc),'no S1 roles') and keep(q1.decide('S',3,['S'],op,ov,E,5,esc),'striker',3);n+=2
 assert keep(q1.decide('A',0,['S'],op,ov,E,5,esc),'no target',0);n+=1
 assert keep(q1.decide('A',6,['S'],op,ov,E,5,esc),'target outside the track list',6) and keep(q1.decide('A',2,['S'],op,ov,E,1,esc),'target outside the track list',2);n+=2
 assert keep(q1.decide('A',4,['S'],op,ov,E,5,esc),'non-finite target track',4);n+=1
 r=q1.decide('A',2,['S'],op,ov,E,5,esc);assert keep(r,'escort track',2) and r['escort_track'] is True;n+=1
 r=q1.decide('A',1,['S'],op,ov,E,5,esc);assert keep(r,'closing fast enough',1) and abs(r['closing']-700.)<1e-9,r;n+=1
 r=q1.decide('A',3,['S'],op,ov,E,5,esc);assert r==dict(applied=True,applied_target=0,closing=200.,escort_track=False,reason='hold fire on a slow-closing track'),r;n+=1
 # 境界：接近速度ちょうど300は撃てる（300未満だけ差し替える）
 r=q1.decide('A',1,['S'],op,ov,[((20000.,0.,-3000.),(0.,0.,0.))],5,esc);assert keep(r,'closing fast enough') and r['closing']==300.,r;n+=1
 r=q1.decide('A',1,['S'],op,ov,[((20000.,0.,-3000.),(1e-6,0.,0.))],5,esc);assert r['applied'] and r['closing']<300.,r;n+=1
 # 3次元：真上の航跡が近づいてくる
 r=q1.decide('A',1,['S'],op,(0.,0.,0.),[((10000.,0.,-13000.),(0.,0.,250.))],5,esc);assert r['applied'] and abs(r['closing']-250.)<1e-9,r;n+=1
 for bad in ((True,5),(1.5,5),(-1,5),(1,0),(1,True)):
  try:q1.decide('A',bad[0],['S'],op,ov,E,bad[1],esc);raise AssertionError('invalid input accepted %r'%(bad,))
  except ValueError:n+=1
 for bad_own in (((math.nan,0.,0.),ov),(op,(math.inf,0.,0.)),((0.,0.),ov)):
  try:q1.decide('A',1,['S'],bad_own[0],bad_own[1],E,5,esc);raise AssertionError('invalid own accepted')
  except ValueError:n+=1
 try:q1.decide('A',5,['S'],op,ov,E,5,esc);raise AssertionError('zero range accepted')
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
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-Q1-deploy>','exec'),local);functions.append(local['deploy'])
 def set_flags(hold,closing=True):
  for m in (adapter,w2_adapter):m.STRIKERS=1;m.INCOMING_RETARGET=True;m.AMMO_RESERVE=True;m.DUAL_ENGAGE=True;m.SUPPORT_ALTITUDE_HOLD=hold;m.SUPPORT_AMMO_RESERVE=True
  adapter.SUPPORT_CLOSING_DISCIPLINE=closing
 def mws_list(on):return [types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))] if on else []
 def full_deploy(hold,mutate=None):
  set_flags(hold)
  c=dict(cases=0,changed=0,changed_under_mws=0,changed_assigned=0,changed_after_w2_kept=0,kept_escort=0,kept_fast=0,kept_after_w2_hold=0,
         closing_bins={'<0':0,'0-150':0,'150-300':0,'300-450':0,'>=450':0},strikers=0,reaches_output=0)
  for layout,own,mws,scene,alt,ammo in itertools.product(LAYOUTS,('F1','F2','F3','F4'),(False,True),SCENES,ALTITUDES,(0,1,2,3,4)):
   LAYOUT['name']=layout;ALT['v']=alt;AMMO['v']=ammo
   for target in range(0,min(len(SCENES[scene]),5)+2):
    CLOCK['t']=0.;incoming=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2);before=copy.deepcopy(incoming)
    a0,name,raw=agent(own,'none',scene);a0.mws[0]=mws_list(mws)
    want=dict(w2_adapter.apply_turn(a0,0,name,a0.ourMotion[0],a0.ourObservables[0],a0.mws[0],dict(incoming)))
    dec=a0._s1_last_decision;strikers=dec.get('strikers');strikers=None if strikers is None else list(strikers)
    assigned=bool(dec['p1']['applied']);w2_held=bool(dec['w2']['applied']);base_only=dict(want)
    want['target']=expected_target(own,want['target'],strikers,scene)
    outputs=[]
    for k,fn in enumerate(functions):
     a,name,raw=agent(own,'none',scene);a.mws[0]=mws_list(mws)
     actual=[dict(want)] if k==0 else [dict(incoming)]
     fn(a,actual);outputs.append(output(a,name))
     if k==1:
      assert actual==[incoming] and incoming==before
      d=a._s1_last_decision;r=d['q1']
      assert d['w2']==dec['w2'] and r['nn_target']==base_only['target']==d['w2']['applied_target'] and r['applied_target']==want['target'] and not str(r['reason']).startswith('invalid'),(layout,own,mws,scene,ammo,target,r)
      assert r['applied']==(want['target']!=base_only['target']),r
      if r['closing'] is not None:
       x=r['closing'];c['closing_bins']['<0' if x<0 else '0-150' if x<150 else '150-300' if x<300 else '300-450' if x<450 else '>=450']+=1
       assert abs(x-independent_closing(own,SCENES[scene][base_only['target']-1]))<1e-9,(x,r)
      c['kept_escort']+=r['reason']=='escort track';c['kept_fast']+=r['reason']=='closing fast enough'
      c['kept_after_w2_hold']+=w2_held and r['reason']=='no target'
    if mutate is None:
     assert outputs[0]==outputs[1],(layout,own,mws,scene,alt,ammo,target)
     if want['target']!=base_only['target']:
      a,name,raw=agent(own,'none',scene);a.mws[0]=mws_list(mws);functions[0](a,[base_only]);c['reaches_output']+=output(a,name)!=outputs[0]
    elif outputs[0]!=outputs[1]:return 'detected'
    ch=want['target']!=base_only['target']
    c['changed']+=ch;c['changed_under_mws']+=mws and ch;c['changed_assigned']+=assigned and ch
    c['changed_after_w2_kept']+=ch and dec['w2']['reason'] in ('ammo above reserve','incoming track','D2 assigned')
    c['strikers']+=strikers is not None and own in strikers;c['cases']+=1
  return c
 results={}
 for hold in (False,True):
  c=full_deploy(hold);results['W2_base' if not hold else 'W2_with_N1_hold_flag']=c
  assert c['changed']>0 and c['changed_under_mws']>0 and c['changed_assigned']>0 and c['changed_after_w2_kept']>0 and c['kept_escort']>0 and c['kept_fast']>0 and c['kept_after_w2_hold']>0 and c['strikers']>0 and c['reaches_output']==c['changed'],c
  assert all(v>0 for v in c['closing_bins'].values()),c['closing_bins']
 LAYOUT['name']='A';ALT['v']=None;AMMO['v']=4
 # 変異：閾値・護衛の例外・3次元の接近速度・突破役の除外・D2担当の扱いを変えると、独立の期待値との食い違いで必ず検出される
 mutants={};orig_decide=q1.decide;orig_closing=q1.closing_speed
 def variant(**kw):
  def decide(own,t,s,op,ov,en,mx,esc):
   if kw.get('no_escort'):esc=lambda p,v:False
   if kw.get('strikers_too') and s is not None:s=[x for x in s if x!=own]
   return orig_decide(own,t,s,op,ov,en,mx,esc)
  return decide
 def closing_2d(op,ov,p,v):
  d=[float(p[j])-float(op[j]) for j in range(2)];r=math.hypot(*d)
  return -sum((float(v[j])-float(ov[j]))*d[j] for j in range(2))/r
 def skip_assigned_wrap(agent,snapshot,decision,action):
  if decision.get('p1',{}).get('applied'):return action,dict(applied=False,nn_target=int(action['target']),applied_target=int(action['target']),closing=None,escort_track=None,reason='D2 assigned')
  return orig_support(agent,snapshot,decision,action)
 orig_support=adapter._support_closing
 for label,setup in (('CLOSING_MIN=150',dict(attr=150.)),('CLOSING_MIN=450',dict(attr=450.)),('no escort exemption',dict(no_escort=True)),
                     ('strikers too',dict(strikers_too=True)),('horizontal closing',dict(closing=closing_2d)),('skip D2 assigned',dict(skip_assigned=True))):
  if 'attr' in setup:q1.CLOSING_MIN_MPS=setup['attr']
  elif 'closing' in setup:q1.closing_speed=setup['closing']
  elif 'skip_assigned' in setup:adapter._support_closing=skip_assigned_wrap
  else:q1.decide=variant(**setup)
  try:mutants[label]=full_deploy(False,mutate=label)
  except AssertionError:mutants[label]='detected'
  q1.CLOSING_MIN_MPS=300.;q1.decide=orig_decide;q1.closing_speed=orig_closing;adapter._support_closing=orig_support
 assert all(v=='detected' for v in mutants.values()),mutants
 # 旗：SUPPORT_CLOSING_DISCIPLINE=false ならW2 adapterと、返す行動・判断が完全一致（q1の記録も付かない）
 equal_w2=0
 for hold in (False,True):
  set_flags(hold,closing=False)
  for own,mws,turn,scene,ammo,alt in itertools.product(('F1','F2','F3','F4'),(False,True),range(0,11,5),SCENES,(0,1,2,4),(None,2000.)):
   AMMO['v']=ammo;ALT['v']=alt;got=[]
   for mod in (adapter,w2_adapter):
    a,name,raw=agent(own,'none',scene)
    action=dict(turn=turn,pitch=4,target=min(2,len(SCENES[scene])),shotInterval=1,shotThreshold=2)
    result=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],mws_list(mws),action)
    got.append((result,a._s1_last_decision,result is action))
   assert got[0]==got[1] and 'q1' not in got[0][1];equal_w2+=1
 set_flags(False);AMMO['v']=4;ALT['v']=None
 # 失敗の切り分け：Q1の判定が例外でも、土台（W2）の行動のまま返す。scene 4 の SLOW（F1から見て離れていく）を狙う
 incoming=dict(turn=5,pitch=4,target=4,shotInterval=3,shotThreshold=2)
 a0,name,raw=agent('F1','none',4)
 want=w2_adapter.apply_turn(a0,0,name,a0.ourMotion[0],a0.ourObservables[0],[],dict(incoming))
 a,name,raw=agent('F1','none',4)
 normal=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 assert want['target']==4 and normal['target']==0 and a._s1_last_decision['q1']['applied'],(want,normal,a._s1_last_decision['q1'])
 def boom(*args):raise ValueError('q1 failure')
 q1.decide=boom
 a,name,raw=agent('F1','none',4)
 r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 q1.decide=orig_decide
 assert r==want and a._s1_last_decision['q1']['reason'].startswith('invalid:') and not a._s1_last_decision['q1']['applied']
 # 合法snapshotが作れないときも何も変えない
 a,name,raw=agent('F1','none',4);del raw['F1']['spec']['weapon']['numMsls']
 r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 assert r['target']==4 and a._s1_last_decision['mode']=='R0_INVALID' and a._s1_last_decision['q1']['reason']=='no legal snapshot'
 units=reference_units()
 imports=set()
 for f in ('p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','s1_adapter.py'):
  tree=ast.parse((HERE/'helpers'/f).read_text())
  imports|={n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import)}|{n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math'},imports
 for f in ('s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py'):assert sha(HERE/'helpers'/f)==sha(W2_HELPERS/f),f
 for f in ('s1_adapter.py','q1_reference.py'):
  text=(HERE/'helpers'/f).read_text();assert '.truth' not in text and 'isSame' not in text,f
 checks=dict(status='passed',deploy=results,mutants=mutants,flag_off_equal_to_W2_adapter_cases=equal_w2,reference_unit_checks=units,failure_isolation_checked=True,stdlib_only_imports=sorted(imports),
   s1_p1_w1_d2_n1_w2_reference_bytes_equal_W2=True,track_truth_not_referenced_in_submission_modules=True,native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py',*('helpers/'+h for h in HELPERS),'helpers/s1_arm.py')})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})

if __name__=='__main__':main()
