"""Q2 adapterを、E1 adapter（E1 sourceの実bytes、E1の検査 local_checks.json 合格）に対して照合する。native互換性は別途Kaggle。
期待値は「E1 adapterが返す行動・判断」に、この検査内で独立に書いたQ2の規則を重ねたもの：
S1の役割がある行で、自機が突破役で、E1 adapterの後の target が k≥1 で、航跡一覧の k−1 番が相手護衛でない航跡（この検査の配置では ESC・ESC_40・ESC_NEAR・ESC_FAR 以外）で、
その接近速度（自機と航跡の3次元の位置・速度、距離が縮む速さ）が300m/s未満なら target を0にする。turn・pitch・射撃設定・E1までの記録は変えない。判断には q2 の記録が足されるだけ。
実R0のdeployを通しても一致し、差し替えが出力まで届くこと、変異（250m/s・350m/s・水平の接近速度・護衛も対象・ちょうど300m/sも禁止・自機の速度を無視・支援機に当てる）を必ず検出すること、
旗 STRIKER_CLOSING_DISCIPLINE=false でE1 adapterと完全一致することも確かめる。"""
import ast,copy,itertools,math,sys,types,zipfile
from common import HERE,ROOT,save,sha
from package import BASE,transform,restore,ARMS,arm_source,HELPERS,CLOSING_MIN_MPS
E1_HELPERS=ROOT/'experiments/2026-11-28_e1-source/helpers'
for name,path in (('q2_test',HERE/'helpers'),('e1_orig',E1_HELPERS)):
 pkg=types.ModuleType(name);pkg.__path__=[str(path)];sys.modules[name]=pkg
import q2_test.s1_adapter as adapter
import q2_test.q2_reference as q2
import q2_test.q1_reference as q1ref
import e1_orig.s1_adapter as e1_adapter

RANGE=dict(value=.1);CLOCK=dict(t=0.);BREAK=dict(ident=None)
def fake_rnorm(*args):return RANGE['value']
fake=types.ModuleType('q2_fake_agent_module');fake.calcRNorm=fake_rnorm;sys.modules['q2_fake_agent_module']=fake
class AgentStub(types.SimpleNamespace):pass
AgentStub.__module__='q2_fake_agent_module'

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
            CLIMB=((45000.,3000.,-1000.),(-20.,0.,-250.)),HEAD_SLOW=((70000.,1000.,-10000.),(-80.,0.,0.)),HEAD_MID=((80000.,5000.,-10000.),(-200.,0.,0.)),
            ESC_40=((130000.,0.,-10000.),(0.,250.,0.)),ESC_NEAR=((110000.,8000.,-10200.),(0.,-250.,0.)),ESC_FAR=((150000.,40000.,-9800.),(200.,0.,0.)),
            PERP300=((75000.,0.,-10000.),(0.,500.,0.)),CHASE=((62000.,1000.,-10000.),(250.,0.,0.)),CHASE_UP=((55000.,0.,-14000.),(0.,0.,-400.)),
            NEAR_SLOW=((45000.,3000.,-10000.),(150.,0.,0.)),FAST_HEAD=((90000.,-10000.,-9000.),(-450.,30.,0.)))
SCENES={0:(),1:('FA',),2:('IN_NEAR',),3:('FA','IN_NEAR','ESC'),4:('IN_FAR','OUT_HALF','RECEDE','SLOW','EDGE_X'),
        5:('FA','IN_NEAR2','IN_NEAR','IN_FAR'),6:('FA','ESC','OUT_HALF','RECEDE','SLOW','IN_NEAR'),7:('IN_NEAR2','FA'),
        8:('ESC','ESC_LOW','ESC_FAST','FA'),9:('ESC_LOW','ESC'),10:('CLIMB','HEAD_SLOW','HEAD_MID','IN_NEAR'),11:('ESC_40','FA','ESC_NEAR'),12:('ESC_FAR','ESC_NEAR','IN_NEAR','ESC'),13:('FA','ESC_40'),
        14:('PERP300','CHASE','HEAD_SLOW','ESC'),15:('RECEDE','FA','PERP300','NEAR_SLOW'),16:('CHASE_UP','FAST_HEAD','ESC_NEAR','CHASE','SLOW')}
ESCORT_TRACKS={'ESC','ESC_40','ESC_NEAR','ESC_FAR'}   # 独立の期待値：x 105〜155km・高度10000±500m・水平速度180〜330m/s を満たすのは ESC だけ（ESC_LOWは高度、ESC_FASTは速度で外れる）
AMMO=dict(v=4,zero=None)   # zero：自機以外で弾0にする味方（守り役の入れ替わりの検査）
MISSILES={'none':()}
# 守りの位置 S＝護衛＋(40km,0)。A・B：守り役F3は10km（ひもの内側）。C：護衛が(0,5km)、守り役F1は30km（F1の弾0ならF2の36km）。
# D：F1・F2がSから同じ20km（名前の順でF1）。E：F1がSからちょうど15km（戻さない）、F1の弾0ならF2の30km。F：守り役F2がSから60km（後方）。
LAYOUTS={'A':dict(F1=(10000,0,-10000),F2=(20000,0,-10000),F3=(30000,0,-10000),F4=(40000,0,-10000),Escort=(0,0,-10000)),
         'B':dict(F1=(40000,30000,-10000),F2=(5000,-20000,-10000),F3=(30000,0,-10000),F4=(60000,0,-10000),Escort=(0,0,-10000)),
         'C':dict(F1=(10000,5000,-10000),F2=(20000,-25000,-10000),F3=(-20000,15000,-10000),F4=(60000,0,-10000),Escort=(0,5000,-10000)),
         'D':dict(F1=(40000,20000,-10000),F2=(40000,-20000,-10000),F3=(80000,30000,-10000),F4=(90000,0,-10000),Escort=(0,0,-10000)),
         'E':dict(F1=(25000,0,-10000),F2=(10000,0,-10000),F3=(0,50000,-10000),F4=(70000,0,-10000),Escort=(0,0,-10000)),
         'F':dict(F1=(-30000,-40000,-10000),F2=(-20000,0,-10000),F3=(-10000,60000,-10000),F4=(50000,0,-10000),Escort=(0,0,-10000))}
LAYOUT=dict(name='A');ALT=dict(v=None)
# 航跡が自機と同じ位置だと距離0（接近速度が定義できない）。配置と航跡が重ならないことを先に確かめる
assert all(TRACKS[k][0]!=pos and TRACKS[k][0]!=(pos[0],pos[1],-2000.) for L in LAYOUTS.values() for pos in L.values() for k in TRACKS)
YAW=.7

def obs(ammo=4,initial=4,rcs=1,radar=True):
 o=dict(isAlive=True,weapon=dict(remMsls=ammo,missiles=[]),spec=dict(weapon=dict(numMsls=initial),stealth=dict(rcsScale=rcs),sensor={}),sensor=dict(mws=dict(track=[])))
 if radar:o['spec']['sensor']['radar']={}
 return o

def agent(own='F4',missiles='none',scene=0):
 order=('F1','F2','F3','F4','Escort')
 positions=dict(LAYOUTS[LAYOUT['name']])
 if ALT['v'] is not None:positions[own]=(positions[own][0],positions[own][1],-ALT['v'])
 team=Origin(0);raw={n:(obs(0) if n==AMMO['zero'] else obs()) if n!='Escort' else obs(0,0,16,False) for n in positions};raw[own]=obs(AMMO['v'])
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
TIMES=(0.,630.)
OWN_V=(300.,0.,0.)   # 自チーム座標の自機速度（agent() の Motion と同じ。チーム原点の向きは0）

def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)

def set_flags(hold,q2_on=True):
 for m in (adapter,e1_adapter):
  m.STRIKERS=1;m.INCOMING_RETARGET=True;m.AMMO_RESERVE=True;m.DUAL_ENGAGE=True;m.SUPPORT_ALTITUDE_HOLD=hold;m.SUPPORT_AMMO_RESERVE=True;m.SUPPORT_CLOSING_DISCIPLINE=True
  m.GUARD_STATION=True;m.GUARD_AFTER_S=630.0;m.ESCORT_RANGE_HOLD=True
 adapter.STRIKER_CLOSING_DISCIPLINE=q2_on

def mws_list(on):return [types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))] if on else []

def run(mod,own,scene,mws,t,action):
 a,name,raw=agent(own,'none',scene);a.mws[0]=mws_list(mws)
 CLOCK['t']=0.;mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
 CLOCK['t']=t;result=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
 return dict(result),copy.deepcopy(a._s1_last_decision),a

def own_position(own):
 pos=LAYOUTS[LAYOUT['name']][own]
 return (pos[0],pos[1],-ALT['v']) if ALT['v'] is not None else pos

def independent_closing(pos,p,v):
 dx=[p[j]-pos[j] for j in range(3)];r=math.sqrt(sum(x*x for x in dx))
 return -sum((v[j]-OWN_V[j])*dx[j] for j in range(3))/r

def independent(own,scene,result,decision):
 """独立の期待値：突破役で、E1の後の target が相手護衛でない航跡を指し、接近速度が300m/s未満なら0。"""
 k=int(result['target']);strikers=decision.get('strikers')
 rec=dict(applied=False,nn_target=k,applied_target=k,closing=None)
 if strikers is None or own not in strikers or k==0 or k>min(len(SCENES[scene]),5):return result,rec   # target行動で指定できるのは maxEnemyNum=5 本まで
 track=SCENES[scene][k-1]
 if track in ESCORT_TRACKS:return result,rec
 p,v=TRACKS[track];c=independent_closing(own_position(own),p,v);rec['closing']=c
 if c<CLOSING_MIN_MPS:return dict(result,target=0),dict(rec,applied=True,applied_target=0)
 return result,rec

def sweep(hold,mutate=False):
 set_flags(hold)
 c=dict(cases=0,applied=0,kept_fast=0,kept_escort=0,kept_not_striker=0,boundary_300=0,opening_applied=0,strikers_applied=0,supports_applied=0,with_l2_turn=0,under_mws_applied=0)
 for layout,own,mws,scene,alt,ammo in itertools.product(LAYOUTS,('F1','F2','F3','F4'),(False,True),SCENES,ALTITUDES,(1,4)):
  LAYOUT['name']=layout;ALT['v']=alt;AMMO['v']=ammo;AMMO['zero']=None
  for target,t in itertools.product(range(0,len(SCENES[scene])+1),TIMES):
   action=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
   base_r,base_d,_=run(e1_adapter,own,scene,mws,t,action)
   want_r,rec=independent(own,scene,base_r,base_d)
   got_r,got_d,_=run(adapter,own,scene,mws,t,action)
   if mutate:
    if got_r!=want_r or bool(got_d.get('q2',{}).get('applied'))!=rec['applied']:return 'detected'
    continue
   e=got_d['q2']
   assert got_r==want_r,(layout,own,mws,scene,alt,ammo,target,t,got_r,want_r,e)
   assert {k:v for k,v in got_d.items() if k!='q2'}==base_d,(layout,own,scene,target,t)
   assert e['applied']==rec['applied'] and e['nn_target']==rec['nn_target'] and e['applied_target']==rec['applied_target'] and not str(e['reason']).startswith('invalid'),(e,rec)
   if rec['closing'] is not None:assert abs(e['closing']-rec['closing'])<=1e-9*max(1.,abs(rec['closing'])),(e,rec)
   c['cases']+=1;c['applied']+=e['applied']
   c['kept_fast']+=e['reason']=='closing fast enough';c['kept_escort']+=e['reason']=='escort track';c['kept_not_striker']+=e['reason']=='not a striker'
   c['boundary_300']+=e['closing'] is not None and abs(e['closing']-300.)<1e-6
   c['opening_applied']+=e['applied'] and e['closing']<0
   strk=base_d.get('strikers') or []
   c['strikers_applied']+=e['applied'] and own in strk;c['supports_applied']+=e['applied'] and own not in strk
   c['with_l2_turn']+=e['applied'] and bool(base_d.get('l1',{}).get('applied'));c['under_mws_applied']+=e['applied'] and mws
 return c

def deploy_check(functions):
 set_flags(False);n=dict(cases=0,changed=0,changed_reaches_output=0)
 for layout,own,scene in itertools.product(('A','D','F'),('F1','F2','F3','F4'),(4,6,14,15,16)):
  LAYOUT['name']=layout;ALT['v']=None;AMMO['v']=4;AMMO['zero']=None
  for target in range(1,len(SCENES[scene])+1):
   incoming=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
   base_r,base_d,_=run(e1_adapter,own,scene,False,0.,incoming);want_r,rec=independent(own,scene,base_r,base_d)
   outs=[]
   for k,fn in enumerate(functions):
    a,name,raw=agent(own,'none',scene)
    CLOCK['t']=0.;actual=[dict(want_r)] if k==0 else [dict(incoming)]
    fn(a,actual);outs.append(output(a,name))
   assert outs[0]==outs[1],(layout,own,scene,target)
   if rec['applied']:
    n['changed']+=1;a,name,raw=agent(own,'none',scene);CLOCK['t']=0.;functions[0](a,[dict(base_r)]);n['changed_reaches_output']+=output(a,name)!=outs[0]
   n['cases']+=1
 assert n['changed']>0 and n['changed_reaches_output']==n['changed'],n
 return n

def reference_units():
 n=0;esc=lambda p,v:p[0]>100000
 E=[((130000.,0.,-10000.),(0.,250.,0.)),((50000.,0.,-10000.),(0.,0.,0.)),((50000.,0.,-10000.),(1.,0.,0.)),((20000.,0.,-10000.),(500.,0.,0.))]
 own_p,own_v=(20000.,0.,-10000.),(300.,0.,0.)
 keep=lambda r,reason:not r['applied'] and r['reason']==reason
 assert keep(q2.decide('S',1,None,own_p,own_v,E,5,esc),'no S1 roles') and keep(q2.decide('X',2,['S'],own_p,own_v,E,5,esc),'not a striker');n+=2
 assert keep(q2.decide('S',0,['S'],own_p,own_v,E,5,esc),'no target') and keep(q2.decide('S',1,['S'],own_p,own_v,E,5,esc),'escort track');n+=2
 r=q2.decide('S',2,['S'],own_p,own_v,E,5,esc);assert keep(r,'closing fast enough') and r['closing']==300.;n+=1     # ちょうど300m/sは撃てる
 r=q2.decide('S',3,['S'],own_p,own_v,E,5,esc);assert r['applied'] and r['applied_target']==0 and r['closing']==299.;n+=1   # 航跡が1m/sで離れる向き→299m/s
 r=q2.decide('S',2,['S'],own_p,(299.,0.,0.),E,5,esc);assert r['applied'] and r['closing']==299.;n+=1
 r=q2.decide('S',2,['S'],own_p,(300.,0.,10.),E,5,esc);assert keep(r,'closing fast enough');n+=1   # 垂直速度は視線に直交なら影響しない
 r=q2.decide('S',2,['S'],(20000.,0.,-40000.),own_v,E,5,esc);assert r['applied'] and r['closing']<300.;n+=1   # 3次元（高度差で視線が傾く）
 assert keep(q2.decide('S',5,['S'],own_p,own_v,E,5,esc),'target outside the track list') and keep(q2.decide('S',3,['S'],own_p,own_v,E,2,esc),'target outside the track list');n+=2
 assert keep(q2.decide('S',1,['S'],own_p,own_v,[((math.nan,0.,0.),(0.,0.,0.))],5,esc),'non-finite target track');n+=1
 for bad in (('S',-1,['S'],own_p,own_v,E,5),('S',True,['S'],own_p,own_v,E,5),('S',1.5,['S'],own_p,own_v,E,5),('S',2,['S'],(math.nan,0.,0.),own_v,E,5),
             ('S',2,['S'],own_p,(0.,math.inf,0.),E,5),('S',2,['S'],(0.,0.),own_v,E,5),('S',2,['S'],own_p,own_v,E,0),('S',4,['S'],own_p,own_v,E,5)):
  try:q2.decide(*bad,esc);raise AssertionError('invalid input accepted %r'%(bad,))
  except ValueError:n+=1    # 最後の1件は距離0（自機と同じ位置の航跡）
 # 接近速度の式はQ1と同一（ランダムな位置・速度で一致）
 import random;rng=random.Random(7)
 for _ in range(2000):
  a=[rng.uniform(-2e5,2e5) for _ in range(3)];b=[rng.uniform(-2e5,2e5) for _ in range(3)];va=[rng.uniform(-600,600) for _ in range(3)];vb=[rng.uniform(-600,600) for _ in range(3)]
  assert q2.closing_speed(a,va,b,vb)==q1ref.closing_speed(a,va,b,vb)
 n+=1
 return n

def main():
 source=zipfile.ZipFile(BASE).read('R8ContestPyAgentSample01.py').decode();patched=transform(source)
 assert restore(patched)==source
 def deploy(tree):return next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
 ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:Vec([0]*shape[0]),array=lambda a:Vec(a),float32=float,inf=float('inf'),linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
  atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=fake_rnorm,_s1_apply_turn=adapter.apply_turn)
 functions=[]
 for tree in (ast.parse(source),ast.parse(patched)):
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-Q2-deploy>','exec'),local);functions.append(local['deploy'])
 results={}
 for hold in (False,True):
  c=sweep(hold);results['E1_base' if not hold else 'E1_with_N1_hold_flag']=c
  assert c['applied']>0 and c['kept_fast']>0 and c['kept_escort']>0 and c['kept_not_striker']>0 and c['boundary_300']>0 and c['opening_applied']>0 and c['strikers_applied']>0 and c['supports_applied']==0 and c['under_mws_applied']>0,c
 deploy_res=deploy_check(functions)
 # 変異：閾値・接近速度の測り方・対象を変えると、独立の期待値との食い違いで必ず検出される（期待値は本来の規則のまま、実装側を変える）
 mutants={};orig=q2.decide
 import q2_test.s1_adapter as ad
 def variant(limit=300.,metric='3d',escort_exempt=True,inclusive=False,own_velocity=True,role='striker'):
  def decide(own_name,nn_target,strikers,own_p,own_v,enemies,max_enemy,is_esc):
   r=orig(own_name if role=='striker' else ('__striker__' if strikers and own_name not in strikers else '__support__'),nn_target,
          (list(strikers)+['__striker__']) if strikers is not None else None,own_p,own_v,enemies,max_enemy,(lambda p,v:False) if not escort_exempt else is_esc)
   if r['closing'] is None:return dict(r,reason=r['reason'] if r['reason']!='not a striker' else 'not a striker')
   p,v=enemies[nn_target-1];ov=own_v if own_velocity else (0.,0.,0.)
   dims=3 if metric=='3d' else 2
   dx=[p[j]-own_p[j] for j in range(dims)];rr=math.sqrt(sum(x*x for x in dx))
   c=-sum((v[j]-ov[j])*dx[j] for j in range(dims))/rr
   hold=c<limit or (inclusive and c==limit)
   return dict(r,applied=hold,applied_target=0 if hold else int(nn_target),closing=c)
  return decide
 for label,kw in (('limit 250 m/s',dict(limit=250.)),('limit 350 m/s',dict(limit=350.)),('horizontal closing',dict(metric='2d')),('escort tracks too',dict(escort_exempt=False)),
                  ('exactly 300 m/s held',dict(inclusive=True)),('own velocity ignored',dict(own_velocity=False)),('supports instead of the striker',dict(role='support'))):
  ad.q2.decide=variant(**kw)
  try:mutants[label]=sweep(False,mutate=True)
  except AssertionError:mutants[label]='detected'
  ad.q2.decide=orig
 assert all(v=='detected' for v in mutants.values()),mutants
 # 旗 STRIKER_CLOSING_DISCIPLINE=false ならE1 adapterと、返す行動・判断が完全一致（q2の記録も付かない）
 equal=0
 for hold in (False,True):
  set_flags(hold,q2_on=False)
  for layout,own,mws,scene,t in itertools.product(('A','D','F'),('F1','F2','F3','F4'),(False,True),SCENES,(0.,630.)):
   LAYOUT['name']=layout;AMMO['v']=4;ALT['v']=None
   for target in range(0,len(SCENES[scene])+1):
    action=dict(turn=5,pitch=4,target=target,shotInterval=1,shotThreshold=2)
    a=run(adapter,own,scene,mws,t,action);b=run(e1_adapter,own,scene,mws,t,action)
    assert a[0]==b[0] and a[1]==b[1] and 'q2' not in a[1];equal+=1
 set_flags(False);AMMO['v']=4;ALT['v']=None;AMMO['zero']=None
 # 失敗の切り分け：E1の判定が例外でも、土台（L2）の行動のまま返す。E1が実際に働く場面を探して使う
 case=None
 for layout,own,scene in itertools.product(LAYOUTS,('F1','F2','F3','F4'),SCENES):
  LAYOUT['name']=layout
  for target in range(1,len(SCENES[scene])+1):
   incoming=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
   normal_r,normal_d,_=run(adapter,own,scene,False,0.,incoming)
   if normal_d['q2']['applied']:case=(layout,own,scene,incoming);break
  if case:break
 assert case is not None
 layout,own,scene,incoming=case;LAYOUT['name']=layout
 want=run(e1_adapter,own,scene,False,0.,incoming)[0]
 assert want['target']>=1 and normal_r['target']==0 and normal_r=={**want,'target':0},(want,normal_r)
 def boom(*args):raise ValueError('q2 failure')
 ad.q2.decide=boom
 r,d,_=run(adapter,own,scene,False,0.,incoming)
 ad.q2.decide=orig
 assert r==want and d['q2']['reason'].startswith('invalid:') and not d['q2']['applied']
 a,name,raw=agent(own,'none',scene);del raw[own]['spec']['weapon']['numMsls']
 CLOCK['t']=0.;r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 assert r['target']==incoming['target'] and a._s1_last_decision['mode']=='R0_INVALID' and a._s1_last_decision['q2']['reason']=='no legal snapshot'
 LAYOUT['name']='A'
 units=reference_units()
 imports=set()
 for f in ('p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','l1_reference.py','l2_reference.py','e1_reference.py','q2_reference.py','s1_adapter.py'):
  tree=ast.parse((HERE/'helpers'/f).read_text())
  imports|={n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import)}|{n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math'},imports
 for f in ('s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','l1_reference.py','l2_reference.py','e1_reference.py'):assert sha(HERE/'helpers'/f)==sha(E1_HELPERS/f),f
 for f in ('s1_adapter.py','q2_reference.py'):
  text=(HERE/'helpers'/f).read_text();assert '.truth' not in text and 'isSame' not in text,f
 checks=dict(status='passed',sweep=results,deploy=deploy_res,mutants=mutants,flag_off_equal_to_E1_adapter_cases=equal,reference_unit_checks=units,failure_isolation_checked=True,stdlib_only_imports=sorted(imports),
   s1_p1_w1_d2_n1_w2_q1_l1_l2_e1_reference_bytes_equal_E1=True,track_truth_not_referenced_in_submission_modules=True,closing_min_mps=CLOSING_MIN_MPS,native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py',*('helpers/'+h for h in HELPERS),'helpers/s1_arm.py')})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})

if __name__=='__main__':main()
