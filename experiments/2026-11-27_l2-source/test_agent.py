"""L2 adapterを、L1 adapter（L1 sourceの実bytes、L1の検査 local_checks.json 合格）とQ1 adapter（Q1 sourceの実bytes、Q1の提出用ZIPと同一bytes）に対して照合する。
期待値：試合の経過時刻が630秒より前は「Q1 adapterの行動・判断」、630秒以降は「L1 adapterの行動・判断」（L1の守りの規則そのものはL1の検査で独立に照合済み）。
判断の記録は、それぞれに l1（630秒より前は reason='before the switch time'）と l2=dict(switch_time=630.0, active) が足されるだけ。
実R0 deploy（stdlibの境界stub）を通しても行動が出力まで届くこと、時刻の条件の変異（627秒・633秒・条件なし・条件の逆）を必ず検出すること、
旗 GUARD_AFTER_S=None でL1 adapterと、GUARD_STATION=false でQ1 adapterと完全一致することも確かめる。native互換性は別途Kaggle。"""
import ast,copy,itertools,math,sys,types,zipfile
from common import HERE,ROOT,save,sha
from package import BASE,transform,restore,ARMS,arm_source,HELPERS,SWITCH_TIME_S
Q1_HELPERS=ROOT/'experiments/2026-11-24_q1-source/helpers'
L1_HELPERS=ROOT/'experiments/2026-11-26_l1-source/helpers'
for name,path in (('l2_test',HERE/'helpers'),('l1_orig',L1_HELPERS),('q1_orig',Q1_HELPERS)):
 pkg=types.ModuleType(name);pkg.__path__=[str(path)];sys.modules[name]=pkg
import l2_test.s1_adapter as adapter
import l2_test.l2_reference as l2
import l2_test.l1_reference as l1
import l1_orig.s1_adapter as l1_adapter
import q1_orig.s1_adapter as q1_adapter

RANGE=dict(value=.1);CLOCK=dict(t=0.);BREAK=dict(ident=None)
def fake_rnorm(*args):return RANGE['value']
fake=types.ModuleType('l2_fake_agent_module');fake.calcRNorm=fake_rnorm;sys.modules['l2_fake_agent_module']=fake
class AgentStub(types.SimpleNamespace):pass
AgentStub.__module__='l2_fake_agent_module'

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
TIMES=(0.,3.,627.,629.999,630.,630.001,633.,900.)

def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)

def set_flags(hold,guard=True,after=SWITCH_TIME_S):
 for m in (adapter,l1_adapter,q1_adapter):
  m.STRIKERS=1;m.INCOMING_RETARGET=True;m.AMMO_RESERVE=True;m.DUAL_ENGAGE=True;m.SUPPORT_ALTITUDE_HOLD=hold;m.SUPPORT_AMMO_RESERVE=True;m.SUPPORT_CLOSING_DISCIPLINE=True
 l1_adapter.GUARD_STATION=True;adapter.GUARD_STATION=guard;adapter.GUARD_AFTER_S=after

def mws_list(on):return [types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))] if on else []

def run(mod,own,scene,mws,t,action):
 """t=0で1回呼んで（突破役の並びを決める）から、時刻tで行動を通す。戻り値は(結果, 判断, agent)。"""
 a,name,raw=agent(own,'none',scene);a.mws[0]=mws_list(mws)
 CLOCK['t']=0.;mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
 CLOCK['t']=t;result=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
 return dict(result),copy.deepcopy(a._s1_last_decision),a

def expected(own,scene,mws,t,action,switch=SWITCH_TIME_S):
 """独立の期待値：switch より前はQ1 adapter、以降はL1 adapter。判断は l1（切り替え前）・l2 を足したもの。"""
 if t<switch:
  r,d,_=run(q1_adapter,own,scene,mws,t,action)
  d=dict(d,l1=dict(applied=False,guard=None,station=None,distance=None,armed_supports=None,bearing=None,reason='before the switch time',nn_turn=int(r['turn']),applied_turn=int(r['turn'])))
 else:
  r,d,_=run(l1_adapter,own,scene,mws,t,action)
 d['l2']=dict(switch_time=SWITCH_TIME_S,active=t>=SWITCH_TIME_S)
 return r,d

def sweep(hold,mutate=None):
 set_flags(hold)
 c=dict(cases=0,before=0,after=0,l1_applied_after=0,turn_changed_after=0,before_kept=0)
 for layout,own,mws,scene,alt,ammo,zero in itertools.product(LAYOUTS,('F1','F2','F3','F4'),(False,True),SCENES,ALTITUDES,(0,1,4),(None,'F1')):
  if zero==own:continue
  LAYOUT['name']=layout;ALT['v']=alt;AMMO['v']=ammo;AMMO['zero']=zero
  for turn,t in itertools.product((0,5,10),TIMES):
   action=dict(turn=turn,pitch=4,target=min(1,len(SCENES[scene])),shotInterval=3,shotThreshold=2)
   want_r,want_d=expected(own,scene,mws,t,action)
   got_r,got_d,_=run(adapter,own,scene,mws,t,action)
   if mutate is not None:
    if (got_r,got_d)!=(want_r,want_d):return 'detected'
    continue
   assert got_r==want_r and got_d==want_d,(layout,own,mws,scene,alt,ammo,zero,turn,t,got_r,want_r,got_d.get('l1'),want_d.get('l1'))
   c['cases']+=1
   if t<SWITCH_TIME_S:
    c['before']+=1;c['before_kept']+=got_d['l1']['reason']=='before the switch time' and got_d['l1']['applied_turn']==got_d['l1']['nn_turn']
   else:
    c['after']+=1;c['l1_applied_after']+=got_d['l1']['applied'];c['turn_changed_after']+=got_d['l1']['applied'] and got_d['l1']['applied_turn']!=got_d['l1']['nn_turn']
 return c

def deploy_check(functions):
 """実R0 deploy（patched）にL2 adapterを通した出力が、元のdeployへ期待の行動を渡した出力と一致し、630秒以降の差し替えが出力まで届く。"""
 set_flags(False);n=dict(cases=0,changed_reaches_output=0,changed=0)
 for layout,own,scene,t in itertools.product(('C','D','E','F'),('F1','F2','F3'),(0,2,3,6),(627.,630.,900.)):
  LAYOUT['name']=layout;ALT['v']=None;AMMO['v']=4;AMMO['zero']=None
  incoming=dict(turn=5,pitch=4,target=min(1,len(SCENES[scene])),shotInterval=3,shotThreshold=2)
  want_r,want_d=expected(own,scene,False,t,incoming)
  outs=[]
  for k,fn in enumerate(functions):
   a,name,raw=agent(own,'none',scene)
   CLOCK['t']=0.;adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(incoming))
   CLOCK['t']=t;actual=[dict(want_r)] if k==0 else [dict(incoming)]
   fn(a,actual);outs.append(output(a,name))
   if k==1:assert a._s1_last_decision==want_d,(layout,own,scene,t)
  assert outs[0]==outs[1],(layout,own,scene,t)
  if want_d['l1']['applied'] and want_d['l1']['applied_turn']!=want_d['l1']['nn_turn']:
   n['changed']+=1
   a,name,raw=agent(own,'none',scene);CLOCK['t']=0.;adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(incoming))
   CLOCK['t']=t;functions[0](a,[dict(want_r,turn=want_d['l1']['nn_turn'])]);n['changed_reaches_output']+=output(a,name)!=outs[0]
  n['cases']+=1
 assert n['changed']>0 and n['changed_reaches_output']==n['changed'],n
 return n

def reference_units():
 n=0
 assert l2.SWITCH_TIME_S==SWITCH_TIME_S==630.0;n+=1
 assert l2.before_switch(0.,630.) and l2.before_switch(629.999,630.) and not l2.before_switch(630.,630.) and not l2.before_switch(630.001,630.) and not l2.before_switch(900,630.);n+=5
 for bad in ((math.nan,630.),(math.inf,630.),(True,630.),(630.,math.nan),(630.,False)):
  try:l2.before_switch(*bad);raise AssertionError('invalid time accepted %r'%(bad,))
  except ValueError:n+=1
 k=l2.keep();r=l1.decide('A',[('A',(0.,0.,0.),1),('S',(90000.,0.,0.),3)],(0.,0.,-10000.),['S'],False,False)
 assert set(k)==set(r) and not k['applied'] and k['reason']=='before the switch time' and all(k[x] is None for x in k if x not in ('applied','reason'));n+=1
 return n

def main():
 source=zipfile.ZipFile(BASE).read('R8ContestPyAgentSample01.py').decode();patched=transform(source)
 assert restore(patched)==source
 def deploy(tree):return next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
 ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:Vec([0]*shape[0]),array=lambda a:Vec(a),float32=float,inf=float('inf'),linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
  atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=fake_rnorm,_s1_apply_turn=adapter.apply_turn)
 functions=[]
 for tree in (ast.parse(source),ast.parse(patched)):
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-L2-deploy>','exec'),local);functions.append(local['deploy'])
 results={}
 for hold in (False,True):
  c=sweep(hold);results['Q1_base' if not hold else 'Q1_with_N1_hold_flag']=c
  assert c['before']>0 and c['before_kept']==c['before'] and c['after']>0 and c['l1_applied_after']>0 and c['turn_changed_after']>0,c
 deploy=deploy_check(functions)
 # 変異：時刻の条件を変えると、期待値（630秒の前はQ1、以降はL1）との食い違いで必ず検出される
 mutants={};orig=l2.before_switch
 for label,fn in (('switch at 627 s',lambda t,s:orig(t,627.)),('switch at 633 s',lambda t,s:orig(t,633.)),('no time gate',lambda t,s:False),
                  ('gate reversed',lambda t,s:not orig(t,s)),('strict at 630 s',lambda t,s:float(t)<=float(s)),('always before',lambda t,s:True)):
  l2.before_switch=fn
  try:mutants[label]=sweep(False,mutate=label)
  except AssertionError:mutants[label]='detected'
  l2.before_switch=orig
 assert all(v=='detected' for v in mutants.values()),mutants
 # 旗：GUARD_AFTER_S=None ならL1 adapterと、GUARD_STATION=false ならQ1 adapterと、返す行動・判断が完全一致（l2の記録も付かない）
 equal={}
 for label,guard,after,ref in (('GUARD_AFTER_S=None equals L1',True,None,l1_adapter),('GUARD_STATION=false equals Q1',False,SWITCH_TIME_S,q1_adapter)):
  n=0
  for hold in (False,True):
   set_flags(hold,guard=guard,after=after)
   for layout,own,mws,turn,scene,ammo,t in itertools.product(('A','C','F'),('F1','F2','F3','F4'),(False,True),(0,5,10),SCENES,(0,1,4),(0.,627.,630.,900.)):
    LAYOUT['name']=layout;AMMO['v']=ammo;ALT['v']=None;AMMO['zero']=None
    action=dict(turn=turn,pitch=4,target=min(2,len(SCENES[scene])),shotInterval=1,shotThreshold=2)
    a=run(adapter,own,scene,mws,t,action);b=run(ref,own,scene,mws,t,action)
    assert a[0]==b[0] and a[1]==b[1] and 'l2' not in a[1],(label,layout,own,t);n+=1
  equal[label]=n
 set_flags(False);LAYOUT['name']='C';AMMO['v']=4;ALT['v']=None;AMMO['zero']=None
 # 失敗の切り分け：時刻の判定が例外でも、土台（Q1）の行動のまま返す。layout C の守り役F1、630秒
 incoming=dict(turn=5,pitch=4,target=0,shotInterval=3,shotThreshold=2)
 want_r,_,_=run(q1_adapter,'F1',0,False,630.,incoming)
 normal_r,normal_d,_=run(adapter,'F1',0,False,630.,incoming)
 assert want_r['turn']==5 and normal_r['turn']!=5 and normal_d['l1']['applied'] and normal_d['l2']==dict(switch_time=630.,active=True),(want_r,normal_r,normal_d['l1'])
 def boom(*args):raise ValueError('l2 failure')
 l2.before_switch=boom
 r,d,_=run(adapter,'F1',0,False,630.,incoming)
 l2.before_switch=orig
 assert r==want_r and d['l1']['reason'].startswith('invalid:') and not d['l1']['applied'] and d['applied_turn']==5 and d['l2']['active']
 # 合法snapshotが作れないときも何も変えない（l2はactive=False）
 a,name,raw=agent('F1','none',0);del raw['F1']['spec']['weapon']['numMsls']
 CLOCK['t']=630.;r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 assert r['turn']==5 and a._s1_last_decision['mode']=='R0_INVALID' and a._s1_last_decision['l1']['reason']=='no legal snapshot' and a._s1_last_decision['l2']==dict(switch_time=630.,active=False)
 LAYOUT['name']='A'
 units=reference_units()
 imports=set()
 for f in ('p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','l1_reference.py','l2_reference.py','s1_adapter.py'):
  tree=ast.parse((HERE/'helpers'/f).read_text())
  imports|={n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import)}|{n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math'},imports
 for f in ('s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py'):assert sha(HERE/'helpers'/f)==sha(Q1_HELPERS/f),f
 assert sha(HERE/'helpers'/'l1_reference.py')==sha(L1_HELPERS/'l1_reference.py')
 for f in ('s1_adapter.py','l1_reference.py','l2_reference.py'):
  text=(HERE/'helpers'/f).read_text();assert '.truth' not in text and 'isSame' not in text,f
 text=(HERE/'helpers'/'l2_reference.py').read_text();assert 'enemies' not in text and 'track' not in text.lower(),'L2 must not read enemy tracks'
 checks=dict(status='passed',sweep=results,deploy=deploy,mutants=mutants,flag_equal_cases=equal,reference_unit_checks=units,failure_isolation_checked=True,stdlib_only_imports=sorted(imports),
   s1_p1_w1_d2_n1_w2_q1_reference_bytes_equal_Q1=True,l1_reference_bytes_equal_L1=True,track_truth_not_referenced_in_submission_modules=True,enemy_tracks_not_used_by_L2_gate=True,
   switch_time_s=SWITCH_TIME_S,native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py',*('helpers/'+h for h in HELPERS),'helpers/s1_arm.py')})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})

if __name__=='__main__':main()
