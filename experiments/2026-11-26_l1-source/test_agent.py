"""L1 adapterを、実R0 deploy全体（stdlibの境界stub）で照合する。native互換性は別途Kaggle。
期待値は「元のQ1 adapter（Q1 sourceの実bytes、Q1の提出用ZIPと同一bytes、旗はQ1の提出用ZIPと同じ）が返す行動」に、この検査内で独立に書いたL1の規則
（S1の役割があり、自機が突破役でなく、弾のある支援機のうち 自軍護衛＋(40km,0) に水平距離で最も近い機体〈同じ距離なら名前の順〉が自機で、
その距離が15kmより大きく、D2の担当でなく、自機MWSが無いとき、turn を守りの位置の方位に最も近い turn 表の値にする。target・pitch・射撃設定は変えない）を重ねたもの。
旗 GUARD_STATION=false でQ1 adapter と完全一致することも確かめる。"""
import ast,copy,itertools,math,sys,types,zipfile
from common import HERE,ROOT,save,sha
from package import BASE,transform,restore,ARMS,arm_source,HELPERS
Q1_HELPERS=ROOT/'experiments/2026-11-24_q1-source/helpers'
for name,path in (('l1_test',HERE/'helpers'),('q1_orig',Q1_HELPERS)):
 pkg=types.ModuleType(name);pkg.__path__=[str(path)];sys.modules[name]=pkg
import l1_test.s1_adapter as adapter
import l1_test.l1_reference as l1
import q1_orig.s1_adapter as q1_adapter

RANGE=dict(value=.1);CLOCK=dict(t=0.);BREAK=dict(ident=None)
def fake_rnorm(*args):return RANGE['value']
fake=types.ModuleType('l1_fake_agent_module');fake.calcRNorm=fake_rnorm;sys.modules['l1_fake_agent_module']=fake
class AgentStub(types.SimpleNamespace):pass
AgentStub.__module__='l1_fake_agent_module'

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
STATION_M=40000.;LEASH=15000.

def wrap(x):return math.atan2(math.sin(x),math.cos(x))

def independent_guard(own,strikers):
 """独立の期待値：弾のある支援機のうち、護衛＋(40km,0) に水平距離で最も近い機体（同じ距離なら名前の順）と、その距離・方位。"""
 pos=LAYOUTS[LAYOUT['name']];esc=pos['Escort'];S=(esc[0]+STATION_M,esc[1])
 ammo={n:(AMMO['v'] if n==own else 0 if n==AMMO['zero'] else 4) for n in ('F1','F2','F3','F4')}
 cands=sorted((math.hypot(pos[n][0]-S[0],pos[n][1]-S[1]),n) for n in ammo if n not in strikers and ammo[n]>=1)
 if not cands:return None,None,None
 d,name=cands[0];me=pos[own]
 return name,d,math.atan2(S[1]-me[1],S[0]-me[0])

TURNS=[math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15,30,45)]
def independent_turn(bearing,original):
 rel=wrap(bearing-YAW)   # 境界stubでは自チーム座標の向き0、機体の向き YAW
 err=[abs(v-rel) for v in TURNS];low=min(err);tie=[i for i,e in enumerate(err) if abs(e-low)<=1e-12]
 return original if original in tie else min(tie)

def expected_turn(own,turn,strikers,assigned,mws):
 """L1の規則を独立に書いた期待値（turn）。assigned は Q1 adapter の D2 の担当（無効な評価なら None）。"""
 if strikers is None or own in strikers:return turn,None
 g,d,b=independent_guard(own,strikers)
 if g!=own or assigned is None or assigned or mws or not d>LEASH:return turn,g
 return independent_turn(b,turn),g

def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)

def reference_units():
 n=0
 F=[('A',(10000.,0.,-1000.),2),('B',(60000.,0.,-1000.),4),('C',(40000.,30000.,-1000.),0),('S',(90000.,0.,-1000.),3)]
 esc=(0.,0.,-10000.)
 keep=lambda r,reason:(not r['applied'] and r['reason']==reason and r['bearing'] is None)
 assert keep(l1.decide('A',F,esc,None,False,False),'no S1 roles') and keep(l1.decide('S',F,esc,['S'],False,False),'striker');n+=2
 r=l1.decide('A',F,esc,['S'],False,False);assert keep(r,'not the guard') and r['guard']=='B' and r['distance']==20000.;n+=1
 r=l1.decide('B',F,esc,['S'],False,False);assert r['applied'] and r['guard']=='B' and r['distance']==20000. and r['station']==[40000.,0.] and abs(r['bearing']-math.pi)<1e-12 and r['armed_supports']==2,r;n+=1
 assert keep(l1.decide('B',F,esc,['S'],True,False),'D2 assigned') and keep(l1.decide('B',F,esc,['S'],None,False),'unknown D2 assignment');n+=2
 assert keep(l1.decide('B',F,esc,['S'],False,True),'own MWS') and keep(l1.decide('B',F,esc,['S'],False,None),'unknown own MWS');n+=2
 # 弾0の支援機Cは守り役にならない。A・Bとも弾0なら守り役なし
 F0=[('A',(10000.,0.,-1000.),0),('B',(60000.,0.,-1000.),0),('C',(40000.,30000.,-1000.),0),('S',(90000.,0.,-1000.),3)]
 r=l1.decide('A',F0,esc,['S'],False,False);assert keep(r,'no armed support') and r['armed_supports']==0;n+=1
 # 境界：ちょうど15kmは戻さない、少しでも超えれば戻す
 r=l1.decide('B',[('B',(55000.,0.,-1000.),1),('S',(90000.,0.,-1000.),3)],esc,['S'],False,False);assert keep(r,'within the leash') and r['distance']==15000.;n+=1
 r=l1.decide('B',[('B',(55000.001,0.,-1000.),1),('S',(90000.,0.,-1000.),3)],esc,['S'],False,False);assert r['applied'];n+=1
 # 同じ距離は名前の順
 r=l1.decide('B',[('B',(40000.,-20000.,0.),1),('A',(40000.,20000.,0.),1),('S',(90000.,0.,0.),3)],esc,['S'],False,False);assert keep(r,'not the guard') and r['guard']=='A';n+=1
 # 護衛とともに動く
 r=l1.decide('A',[('A',(0.,0.,0.),1),('S',(90000.,0.,0.),3)],(10000.,-30000.,-10000.),['S'],False,False);assert r['applied'] and r['station']==[50000.,-30000.] and abs(r['bearing']-math.atan2(-30000.,50000.))<1e-12;n+=1
 for bad in ([('A',(math.nan,0.,0.),1),('S',(0.,0.,0.),1)],[('A',(0.,0.,0.),-1),('S',(0.,0.,0.),1)],[('A',(0.,0.,0.),1.5),('S',(0.,0.,0.),1)],[('A',(0.,0.,0.),True),('S',(0.,0.,0.),1)],
             [('B',(0.,0.,0.),1),('S',(0.,0.,0.),1)],[('A',(0.,0.,0.),1),('A',(1.,0.,0.),1),('S',(0.,0.,0.),1)],[('A',(0.,0.),1),('S',(0.,0.,0.),1)]):
  try:l1.decide('A',bad,esc,['S'],False,False);raise AssertionError('invalid input accepted %r'%(bad,))
  except ValueError:n+=1
 try:l1.decide('A',F,(math.inf,0.,0.),['S'],False,False);raise AssertionError('invalid escort accepted')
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
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-L1-deploy>','exec'),local);functions.append(local['deploy'])
 def set_flags(hold,guard=True):
  for m in (adapter,q1_adapter):m.STRIKERS=1;m.INCOMING_RETARGET=True;m.AMMO_RESERVE=True;m.DUAL_ENGAGE=True;m.SUPPORT_ALTITUDE_HOLD=hold;m.SUPPORT_AMMO_RESERVE=True;m.SUPPORT_CLOSING_DISCIPLINE=True
  adapter.GUARD_STATION=guard
 def mws_list(on):return [types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))] if on else []
 def full_deploy(hold,mutate=None):
  set_flags(hold)
  c=dict(cases=0,changed=0,applied=0,applied_same_turn=0,kept_within_leash=0,kept_assigned_guard=0,kept_mws_guard=0,kept_not_guard=0,kept_no_armed=0,
         guard_by_layout={},strikers=0,reaches_output=0,applied_with_q1_target_change=0)
  for layout,own,mws,scene,alt,ammo,zero in itertools.product(LAYOUTS,('F1','F2','F3','F4'),(False,True),SCENES,ALTITUDES,(0,1,4),(None,'F1')):
   if zero==own:continue
   LAYOUT['name']=layout;ALT['v']=alt;AMMO['v']=ammo;AMMO['zero']=zero
   for turn in (0,5,10):
    CLOCK['t']=0.;target=min(1,len(SCENES[scene]));incoming=dict(turn=turn,pitch=4,target=target,shotInterval=3,shotThreshold=2);before=copy.deepcopy(incoming)
    a0,name,raw=agent(own,'none',scene);a0.mws[0]=mws_list(mws)
    want=dict(q1_adapter.apply_turn(a0,0,name,a0.ourMotion[0],a0.ourObservables[0],a0.mws[0],dict(incoming)))
    dec=a0._s1_last_decision;strikers=dec.get('strikers');strikers=None if strikers is None else list(strikers)
    p1r=dec['p1'];assigned=None if str(p1r.get('reason')).startswith('invalid') else bool(p1r['applied']);base_only=dict(want)
    want['turn'],guard=expected_turn(own,want['turn'],strikers,assigned,mws)
    outputs=[]
    for k,fn in enumerate(functions):
     a,name,raw=agent(own,'none',scene);a.mws[0]=mws_list(mws)
     actual=[dict(want)] if k==0 else [dict(incoming)]
     fn(a,actual);outputs.append(output(a,name))
     if k==1:
      assert actual==[incoming] and incoming==before
      d=a._s1_last_decision;r=d['l1']
      assert d['q1']==dec['q1'] and d['w2']==dec['w2'] and r['nn_turn']==base_only['turn'] and not str(r['reason']).startswith('invalid'),(layout,own,mws,scene,ammo,turn,r)
      if mutate is None:
       assert r['applied_turn']==want['turn'] and d['applied_turn']==want['turn'],(layout,own,mws,scene,ammo,turn,r,want)
       if strikers is not None and own not in strikers:assert r['guard']==guard,(r,guard)
      c['applied']+=r['applied'];c['applied_same_turn']+=r['applied'] and r['applied_turn']==r['nn_turn']
      c['kept_within_leash']+=r['reason']=='within the leash';c['kept_assigned_guard']+=r['reason']=='D2 assigned';c['kept_mws_guard']+=r['reason']=='own MWS'
      c['kept_not_guard']+=r['reason']=='not the guard';c['kept_no_armed']+=r['reason']=='no armed support'
      c['applied_with_q1_target_change']+=r['applied'] and d['q1']['applied']
      if r['applied']:c['guard_by_layout'].setdefault(layout,set()).add((own,ammo,zero or '-'))
    if mutate is None:
     assert outputs[0]==outputs[1],(layout,own,mws,scene,alt,ammo,turn)
     if want['turn']!=base_only['turn']:
      a,name,raw=agent(own,'none',scene);a.mws[0]=mws_list(mws);functions[0](a,[base_only]);c['reaches_output']+=output(a,name)!=outputs[0]
    elif outputs[0]!=outputs[1]:return 'detected'
    c['changed']+=want['turn']!=base_only['turn']
    c['strikers']+=strikers is not None and own in strikers;c['cases']+=1
  c['guard_by_layout']={k:sorted(v) for k,v in c['guard_by_layout'].items()}
  return c
 results={}
 for hold in (False,True):
  c=full_deploy(hold);results['Q1_base' if not hold else 'Q1_with_N1_hold_flag']=c
  assert c['changed']>0 and c['applied']>0 and c['kept_within_leash']>0 and c['kept_assigned_guard']>0 and c['kept_mws_guard']>0 and c['kept_not_guard']>0 and c['kept_no_armed']==0 and c['strikers']>0 and c['reaches_output']==c['changed'],c
  assert c['applied_with_q1_target_change']>0 and set(c['guard_by_layout'])=={'C','D','E','F'},c
  g=c['guard_by_layout'];assert ('F2',4,'F1') in g['E'] and not any(x[0]=='F1' for x in g['E']) and ('F2',4,'F1') in g['D'] and ('F2',4,'-') not in g['D'],g
 LAYOUT['name']='A';ALT['v']=None;AMMO['v']=4;AMMO['zero']=None
 # 変異：位置・ひもの長さ・守り役の選び方・D2担当／MWSの扱い・突破役・弾0・方位の向き先を変えると、独立の期待値との食い違いで必ず検出される
 mutants={};orig_decide=l1.decide;orig_guard=l1.guard_of
 def variant(**kw):
  def decide(own,friends,esc,strikers,assigned,mws):
   if kw.get('ignore_assigned'):assigned=False
   if kw.get('ignore_mws'):mws=False
   if kw.get('strikers_too') and strikers is not None:strikers=[x for x in strikers if x!=own]
   if kw.get('unarmed_too'):friends=[(n,p,max(1,a)) for n,p,a in friends]
   r=orig_decide(own,friends,esc,strikers,assigned,mws)
   if kw.get('to_escort') and r['applied']:
    me=next(p for n,p,_ in friends if n==own);r=dict(r,bearing=math.atan2(esc[1]-me[1],esc[0]-me[0]))
   return r
  return decide
 def farthest(friends,strikers,esc):
  s=l1.station(esc);armed=[(l1.horizontal(p,s),str(n)) for n,p,a in friends if n not in strikers and int(a)>=1]
  if not armed:return None,s,None,0
  d,n=max(armed);return n,s,d,len(armed)
 for label,setup in (('STATION=20km',dict(attr=('STATION_AHEAD_M',20000.))),('STATION=60km',dict(attr=('STATION_AHEAD_M',60000.))),('LEASH=0',dict(attr=('LEASH_M',0.))),
                     ('LEASH=35km',dict(attr=('LEASH_M',35000.))),('farthest guard',dict(guard=farthest)),('ignore D2 assignment',dict(ignore_assigned=True)),
                     ('ignore own MWS',dict(ignore_mws=True)),('strikers too',dict(strikers_too=True)),('unarmed supports too',dict(unarmed_too=True)),('bearing to the escort',dict(to_escort=True))):
  if 'attr' in setup:setattr(l1,*setup['attr'])
  elif 'guard' in setup:l1.guard_of=setup['guard']
  else:l1.decide=variant(**setup)
  try:mutants[label]=full_deploy(False,mutate=label)
  except AssertionError:mutants[label]='detected'
  l1.STATION_AHEAD_M=40000.;l1.LEASH_M=15000.;l1.decide=orig_decide;l1.guard_of=orig_guard
 assert all(v=='detected' for v in mutants.values()),mutants
 # 旗：GUARD_STATION=false ならQ1 adapterと、返す行動・判断が完全一致（l1の記録も付かない）
 equal_q1=0
 for hold in (False,True):
  set_flags(hold,guard=False)
  for layout,own,mws,turn,scene,ammo,alt in itertools.product(('A','C','F'),('F1','F2','F3','F4'),(False,True),range(0,11,5),SCENES,(0,1,4),(None,2000.)):
   LAYOUT['name']=layout;AMMO['v']=ammo;ALT['v']=alt;got=[]
   for mod in (adapter,q1_adapter):
    a,name,raw=agent(own,'none',scene)
    action=dict(turn=turn,pitch=4,target=min(2,len(SCENES[scene])),shotInterval=1,shotThreshold=2)
    result=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],mws_list(mws),action)
    got.append((result,a._s1_last_decision,result is action))
   assert got[0]==got[1] and 'l1' not in got[0][1];equal_q1+=1
 set_flags(False);LAYOUT['name']='C';AMMO['v']=4;ALT['v']=None
 # 失敗の切り分け：L1の判定が例外でも、土台（Q1）の行動のまま返す。layout C の守り役F1
 incoming=dict(turn=5,pitch=4,target=0,shotInterval=3,shotThreshold=2)
 a0,name,raw=agent('F1','none',0)
 want=q1_adapter.apply_turn(a0,0,name,a0.ourMotion[0],a0.ourObservables[0],[],dict(incoming))
 a,name,raw=agent('F1','none',0)
 normal=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 assert want['turn']==5 and normal['turn']!=5 and a._s1_last_decision['l1']['applied'] and a._s1_last_decision['applied_turn']==normal['turn'],(want,normal,a._s1_last_decision['l1'])
 def boom(*args):raise ValueError('l1 failure')
 l1.decide=boom
 a,name,raw=agent('F1','none',0)
 r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 l1.decide=orig_decide
 assert r==want and a._s1_last_decision['l1']['reason'].startswith('invalid:') and not a._s1_last_decision['l1']['applied'] and a._s1_last_decision['applied_turn']==5
 # 合法snapshotが作れないときも何も変えない
 a,name,raw=agent('F1','none',0);del raw['F1']['spec']['weapon']['numMsls']
 r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 assert r['turn']==5 and a._s1_last_decision['mode']=='R0_INVALID' and a._s1_last_decision['l1']['reason']=='no legal snapshot'
 LAYOUT['name']='A'
 units=reference_units()
 imports=set()
 for f in ('p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','l1_reference.py','s1_adapter.py'):
  tree=ast.parse((HERE/'helpers'/f).read_text())
  imports|={n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import)}|{n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math'},imports
 for f in ('s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py'):assert sha(HERE/'helpers'/f)==sha(Q1_HELPERS/f),f
 for f in ('s1_adapter.py','l1_reference.py'):
  text=(HERE/'helpers'/f).read_text();assert '.truth' not in text and 'isSame' not in text,f
 text=(HERE/'helpers'/'l1_reference.py').read_text();assert 'enemies' not in text and 'track' not in text.lower().replace('tracks',''),'L1 must not read enemy tracks'
 checks=dict(status='passed',deploy=results,mutants=mutants,flag_off_equal_to_Q1_adapter_cases=equal_q1,reference_unit_checks=units,failure_isolation_checked=True,stdlib_only_imports=sorted(imports),
   s1_p1_w1_d2_n1_w2_q1_reference_bytes_equal_Q1=True,track_truth_not_referenced_in_submission_modules=True,enemy_tracks_not_used_by_L1=True,native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py',*('helpers/'+h for h in HELPERS),'helpers/s1_arm.py')})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})

if __name__=='__main__':main()
