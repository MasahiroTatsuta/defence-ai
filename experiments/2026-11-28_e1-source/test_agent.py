"""E1 adapterを、L2 adapter（L2 sourceの実bytes、L2の検査 local_checks.json 合格）に対して照合する。native互換性は別途Kaggle。
期待値は「L2 adapterが返す行動・判断」に、この検査内で独立に書いたE1の規則を重ねたもの：
S1の役割がある行で、L2 adapterの後の target が k≥1 で、航跡一覧の k−1 番が相手護衛（この検査の配置では ESC・ESC_40・ESC_NEAR・ESC_FAR だけ）で、
自機からその航跡までの3次元距離が40,000mを越えるなら target を0にする。turn・pitch・射撃設定・L2の記録は変えない。判断には e1 の記録が足されるだけ。
実R0のdeployを通しても一致し、差し替えが出力まで届くこと、変異（35km・45km・水平距離・護衛以外にも適用・突破役を除外・ちょうど40kmも禁止）を必ず検出すること、
旗 ESCORT_RANGE_HOLD=false でL2 adapterと完全一致することも確かめる。"""
import ast,copy,itertools,math,sys,types,zipfile
from common import HERE,ROOT,save,sha
from package import BASE,transform,restore,ARMS,arm_source,HELPERS,HOLD_RANGE_M
L2_HELPERS=ROOT/'experiments/2026-11-27_l2-source/helpers'
for name,path in (('e1_test',HERE/'helpers'),('l2_orig',L2_HELPERS)):
 pkg=types.ModuleType(name);pkg.__path__=[str(path)];sys.modules[name]=pkg
import e1_test.s1_adapter as adapter
import e1_test.e1_reference as e1
import l2_orig.s1_adapter as l2_adapter

RANGE=dict(value=.1);CLOCK=dict(t=0.);BREAK=dict(ident=None)
def fake_rnorm(*args):return RANGE['value']
fake=types.ModuleType('e1_fake_agent_module');fake.calcRNorm=fake_rnorm;sys.modules['e1_fake_agent_module']=fake
class AgentStub(types.SimpleNamespace):pass
AgentStub.__module__='e1_fake_agent_module'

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
            CLIMB=((45000.,3000.,-1000.),(-20.,0.,-250.)),HEAD_SLOW=((70000.,0.,-10000.),(-80.,0.,0.)),HEAD_MID=((80000.,5000.,-10000.),(-200.,0.,0.)),
            ESC_40=((130000.,0.,-10000.),(0.,250.,0.)),ESC_NEAR=((110000.,8000.,-10200.),(0.,-250.,0.)),ESC_FAR=((150000.,40000.,-9800.),(200.,0.,0.)))
SCENES={0:(),1:('FA',),2:('IN_NEAR',),3:('FA','IN_NEAR','ESC'),4:('IN_FAR','OUT_HALF','RECEDE','SLOW','EDGE_X'),
        5:('FA','IN_NEAR2','IN_NEAR','IN_FAR'),6:('FA','ESC','OUT_HALF','RECEDE','SLOW','IN_NEAR'),7:('IN_NEAR2','FA'),
        8:('ESC','ESC_LOW','ESC_FAST','FA'),9:('ESC_LOW','ESC'),10:('CLIMB','HEAD_SLOW','HEAD_MID','IN_NEAR'),11:('ESC_40','FA','ESC_NEAR'),12:('ESC_FAR','ESC_NEAR','IN_NEAR','ESC'),13:('FA','ESC_40')}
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

def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)

def set_flags(hold,e1_on=True):
 for m in (adapter,l2_adapter):
  m.STRIKERS=1;m.INCOMING_RETARGET=True;m.AMMO_RESERVE=True;m.DUAL_ENGAGE=True;m.SUPPORT_ALTITUDE_HOLD=hold;m.SUPPORT_AMMO_RESERVE=True;m.SUPPORT_CLOSING_DISCIPLINE=True
  m.GUARD_STATION=True;m.GUARD_AFTER_S=630.0
 adapter.ESCORT_RANGE_HOLD=e1_on

def mws_list(on):return [types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))] if on else []

def run(mod,own,scene,mws,t,action):
 a,name,raw=agent(own,'none',scene);a.mws[0]=mws_list(mws)
 CLOCK['t']=0.;mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
 CLOCK['t']=t;result=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
 return dict(result),copy.deepcopy(a._s1_last_decision),a

STATE=dict(limit=40000.,metric='3d',escort_only=True,inclusive=False)
def independent(own,scene,result,decision):
 """独立の期待値：L2の後の target が相手護衛の航跡を指し、自機から3次元距離40km超なら0。"""
 k=int(result['target']);strikers=decision.get('strikers')
 rec=dict(applied=False,nn_target=k,applied_target=k)
 if strikers is None or k==0 or k>len(SCENES[scene]):return result,rec
 track=SCENES[scene][k-1];p=TRACKS[track][0]
 if STATE['escort_only'] and track not in ESCORT_TRACKS:return result,rec
 pos=LAYOUTS[LAYOUT['name']][own]
 if ALT['v'] is not None:pos=(pos[0],pos[1],-ALT['v'])
 d=math.dist(pos,p) if STATE['metric']=='3d' else math.hypot(pos[0]-p[0],pos[1]-p[1])
 if d>STATE['limit'] or (STATE['inclusive'] and d==STATE['limit']):return dict(result,target=0),dict(rec,applied=True,applied_target=0)
 return result,rec

def sweep(hold,mutate=False):
 set_flags(hold)
 c=dict(cases=0,applied=0,kept_escort_within=0,kept_not_escort=0,boundary_40km=0,strikers_applied=0,supports_applied=0,with_l2_turn=0)
 for layout,own,mws,scene,alt,ammo in itertools.product(LAYOUTS,('F1','F2','F3','F4'),(False,True),SCENES,ALTITUDES,(1,4)):
  LAYOUT['name']=layout;ALT['v']=alt;AMMO['v']=ammo;AMMO['zero']=None
  for target,t in itertools.product(range(0,len(SCENES[scene])+1),TIMES):
   action=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
   base_r,base_d,_=run(l2_adapter,own,scene,mws,t,action)
   want_r,rec=independent(own,scene,base_r,base_d)
   got_r,got_d,_=run(adapter,own,scene,mws,t,action)
   if mutate:
    if got_r!=want_r or bool(got_d.get('e1',{}).get('applied'))!=rec['applied']:return 'detected'
    continue
   e=got_d['e1']
   assert got_r==want_r,(layout,own,mws,scene,alt,ammo,target,t,got_r,want_r,e)
   assert {k:v for k,v in got_d.items() if k!='e1'}==base_d,(layout,own,scene,target,t)
   assert e['applied']==rec['applied'] and e['nn_target']==rec['nn_target'] and e['applied_target']==rec['applied_target'] and not str(e['reason']).startswith('invalid'),(e,rec)
   c['cases']+=1;c['applied']+=e['applied']
   c['kept_escort_within']+=e['reason']=='escort within range';c['kept_not_escort']+=e['reason']=='not an escort track'
   c['boundary_40km']+=e['range'] is not None and abs(e['range']-40000.)<1e-6
   strk=base_d.get('strikers') or []
   c['strikers_applied']+=e['applied'] and own in strk;c['supports_applied']+=e['applied'] and own not in strk
   c['with_l2_turn']+=e['applied'] and bool(base_d.get('l1',{}).get('applied'))
 return c

def deploy_check(functions):
 set_flags(False);n=dict(cases=0,changed=0,changed_reaches_output=0)
 for layout,own,scene in itertools.product(('A','D','F'),('F1','F2','F3','F4'),(3,8,11,12)):
  LAYOUT['name']=layout;ALT['v']=None;AMMO['v']=4;AMMO['zero']=None
  for target in range(1,len(SCENES[scene])+1):
   incoming=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
   base_r,base_d,_=run(l2_adapter,own,scene,False,0.,incoming);want_r,rec=independent(own,scene,base_r,base_d)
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
 E=[((130000.,0.,-10000.),(0.,250.,0.)),((50000.,0.,-3000.),(-300.,0.,0.)),((200000.,0.,-10000.),(0.,250.,0.))]
 keep=lambda r,reason:not r['applied'] and r['reason']==reason
 assert keep(e1.decide(1,None,(90000.,0.,-10000.),E,5,esc),'no S1 roles') and keep(e1.decide(0,['S'],(0.,0.,0.),E,5,esc),'no target');n+=2
 r=e1.decide(1,['S'],(90000.,0.,-10000.),E,5,esc);assert keep(r,'escort within range') and r['range']==40000.;n+=1      # ちょうど40kmは撃てる
 r=e1.decide(1,['S'],(89999.,0.,-10000.),E,5,esc);assert r['applied'] and r['applied_target']==0 and r['range']>40000.;n+=1
 r=e1.decide(1,['S'],(90000.,0.,-10000.+30001.),E,5,esc);assert r['applied'];n+=1   # 3次元距離（高度差だけでも越える）
 assert keep(e1.decide(2,['S'],(0.,0.,0.),E,5,esc),'not an escort track');n+=1
 assert keep(e1.decide(4,['S'],(0.,0.,0.),E,5,esc),'target outside the track list') and keep(e1.decide(3,['S'],(0.,0.,0.),E,2,esc),'target outside the track list');n+=2
 assert keep(e1.decide(1,['S'],(0.,0.,0.),[((math.nan,0.,0.),(0.,0.,0.))],5,esc),'non-finite target track');n+=1
 for bad in ((-1,['S'],(0.,0.,0.),E,5),(True,['S'],(0.,0.,0.),E,5),(1.5,['S'],(0.,0.,0.),E,5),(1,['S'],(math.nan,0.,0.),E,5),(1,['S'],(0.,0.),E,5),(1,['S'],(0.,0.,0.),E,0)):
  try:e1.decide(*bad,esc);raise AssertionError('invalid input accepted %r'%(bad,))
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
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-E1-deploy>','exec'),local);functions.append(local['deploy'])
 results={}
 for hold in (False,True):
  c=sweep(hold);results['L2_base' if not hold else 'L2_with_N1_hold_flag']=c
  assert c['applied']>0 and c['kept_escort_within']>0 and c['kept_not_escort']>0 and c['boundary_40km']>0 and c['strikers_applied']>0 and c['supports_applied']>0,c
 deploy_res=deploy_check(functions)
 # 変異：閾値・距離の測り方・対象を変えると、独立の期待値との食い違いで必ず検出される（期待値は本来の規則のまま、実装側を変える）
 mutants={};orig=e1.decide
 def variant(limit=40000.,metric='3d',escort_only=True,inclusive=False):
  def decide(nn_target,strikers,own_p,enemies,max_enemy,is_esc):
   r=orig(nn_target,strikers,own_p,enemies,max_enemy,(lambda p,v:True) if not escort_only else is_esc)
   if r['range'] is None and not r['applied']:return r
   p=enemies[nn_target-1][0]
   d=math.dist(own_p,p) if metric=='3d' else math.hypot(own_p[0]-p[0],own_p[1]-p[1])
   hold=d>limit or (inclusive and d==limit)
   return dict(r,applied=hold,applied_target=0 if hold else int(nn_target),range=d)
  return decide
 import e1_test.s1_adapter as ad
 for label,kw in (('limit 35 km',dict(limit=35000.)),('limit 45 km',dict(limit=45000.)),('horizontal distance',dict(metric='2d')),('all tracks',dict(escort_only=False)),('exactly 40 km held',dict(inclusive=True))):
  ad.e1.decide=variant(**kw)
  try:mutants[label]=sweep(False,mutate=True)
  except AssertionError:mutants[label]='detected'
  ad.e1.decide=orig
 # 突破役を除く変異（adapterの hook を、突破役なら何もしない版に差し替える）
 orig_range=ad._escort_range
 def skip_strikers(agent_,snapshot,decision,action):
  if snapshot is not None and decision.get('strikers') and snapshot[1] in decision['strikers']:
   return action,dict(applied=False,nn_target=int(action['target']),applied_target=int(action['target']),range=None,escort_track=None,reason='striker')
  return orig_range(agent_,snapshot,decision,action)
 ad._escort_range=skip_strikers
 try:mutants['strikers excluded']=sweep(False,mutate=True)
 except AssertionError:mutants['strikers excluded']='detected'
 finally:ad._escort_range=orig_range
 assert all(v=='detected' for v in mutants.values()),mutants
 # 旗 ESCORT_RANGE_HOLD=false ならL2 adapterと、返す行動・判断が完全一致（e1の記録も付かない）
 equal=0
 for hold in (False,True):
  set_flags(hold,e1_on=False)
  for layout,own,mws,scene,t in itertools.product(('A','D','F'),('F1','F2','F3','F4'),(False,True),SCENES,(0.,630.)):
   LAYOUT['name']=layout;AMMO['v']=4;ALT['v']=None
   for target in range(0,len(SCENES[scene])+1):
    action=dict(turn=5,pitch=4,target=target,shotInterval=1,shotThreshold=2)
    a=run(adapter,own,scene,mws,t,action);b=run(l2_adapter,own,scene,mws,t,action)
    assert a[0]==b[0] and a[1]==b[1] and 'e1' not in a[1];equal+=1
 set_flags(False);AMMO['v']=4;ALT['v']=None;AMMO['zero']=None
 # 失敗の切り分け：E1の判定が例外でも、土台（L2）の行動のまま返す。E1が実際に働く場面を探して使う
 case=None
 for layout,own,scene in itertools.product(LAYOUTS,('F1','F2','F3','F4'),SCENES):
  LAYOUT['name']=layout
  for target in range(1,len(SCENES[scene])+1):
   incoming=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
   normal_r,normal_d,_=run(adapter,own,scene,False,0.,incoming)
   if normal_d['e1']['applied']:case=(layout,own,scene,incoming);break
  if case:break
 assert case is not None
 layout,own,scene,incoming=case;LAYOUT['name']=layout
 want=run(l2_adapter,own,scene,False,0.,incoming)[0]
 assert want['target']>=1 and normal_r['target']==0 and normal_r=={**want,'target':0},(want,normal_r)
 def boom(*args):raise ValueError('e1 failure')
 ad.e1.decide=boom
 r,d,_=run(adapter,own,scene,False,0.,incoming)
 ad.e1.decide=orig
 assert r==want and d['e1']['reason'].startswith('invalid:') and not d['e1']['applied']
 a,name,raw=agent(own,'none',scene);del raw[own]['spec']['weapon']['numMsls']
 CLOCK['t']=0.;r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 assert r['target']==incoming['target'] and a._s1_last_decision['mode']=='R0_INVALID' and a._s1_last_decision['e1']['reason']=='no legal snapshot'
 LAYOUT['name']='A'
 units=reference_units()
 imports=set()
 for f in ('p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','l1_reference.py','l2_reference.py','e1_reference.py','s1_adapter.py'):
  tree=ast.parse((HERE/'helpers'/f).read_text())
  imports|={n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import)}|{n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math'},imports
 for f in ('s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','l1_reference.py','l2_reference.py'):assert sha(HERE/'helpers'/f)==sha(L2_HELPERS/f),f
 for f in ('s1_adapter.py','e1_reference.py'):
  text=(HERE/'helpers'/f).read_text();assert '.truth' not in text and 'isSame' not in text,f
 checks=dict(status='passed',sweep=results,deploy=deploy_res,mutants=mutants,flag_off_equal_to_L2_adapter_cases=equal,reference_unit_checks=units,failure_isolation_checked=True,stdlib_only_imports=sorted(imports),
   s1_p1_w1_d2_n1_w2_q1_l1_l2_reference_bytes_equal_L2=True,track_truth_not_referenced_in_submission_modules=True,hold_range_m=HOLD_RANGE_M,native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py',*('helpers/'+h for h in HELPERS),'helpers/s1_arm.py')})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})

if __name__=='__main__':main()
