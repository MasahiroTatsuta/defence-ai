"""N1 adapterを、実R0 deploy全体（stdlibの境界stub）で照合する。native互換性は別途Kaggle。
期待値は「元のD2 adapter（D2 sourceの実bytes）が返す行動」に、この検査内で独立に書いたN1の規則
（S1の突破役でなく、自機MWSが無く、S1の役割があるとき、pitchを高度9,000m保持の指令にする。区切り e=9000−高度：>1500m +10°、>250m +5°、±250m 0°、<−250m −5°、<−1500m −10°）を重ねたもの。
旗 SUPPORT_ALTITUDE_HOLD=false でD2 adapterと完全一致することも確かめる。高度保持の指令はS2の s2_reference.pitch_index（9km）と全高度で一致することも確かめる。"""
import ast,copy,itertools,math,sys,types,zipfile
from common import HERE,ROOT,save,sha
from package import BASE,transform,restore,ARMS,arm_source,HELPERS
D2_HELPERS=ROOT/'experiments/2026-11-21_d2-source/helpers'
S2_HELPERS=ROOT/'experiments/2026-11-16_s2-source/helpers'
for name,path in (('n1_test',HERE/'helpers'),('d2_orig',D2_HELPERS),('s2_orig',S2_HELPERS)):
 pkg=types.ModuleType(name);pkg.__path__=[str(path)];sys.modules[name]=pkg
import n1_test.s1_adapter as adapter
import n1_test.n1_reference as n1
import d2_orig.s1_adapter as d2_adapter
import s2_orig.s2_reference as s2

RANGE=dict(value=.1);CLOCK=dict(t=0.);BREAK=dict(ident=None)
def fake_rnorm(*args):return RANGE['value']
fake=types.ModuleType('n1_fake_agent_module');fake.calcRNorm=fake_rnorm;sys.modules['n1_fake_agent_module']=fake
class AgentStub(types.SimpleNamespace):pass
AgentStub.__module__='n1_fake_agent_module'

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


PITCH_DEG=(-45,-30,-15,-10,-5,0,5,10,15)
ALTITUDES=(None,500.,2000.,7400.,7600.,8740.,8760.,9000.,9240.,9260.,10400.,10600.,14000.)

def expected_pitch(own,pitch,strikers,mws,altitude):
 """N1の規則を独立に書いた期待値（pitch）。"""
 if strikers is None or own in strikers or mws:return pitch
 e=9000.-altitude
 deg=10 if e>1500 else 5 if e>250 else 0 if e>=-250 else -5 if e>=-1500 else -10
 return PITCH_DEG.index(deg)

def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)

def reference_units():
 n=0
 assert n1.HOLD_ALTITUDE_M==9000. and 9000. in s2.PARAMS['hold_altitudes_m'];n+=1
 table=[math.radians(x) for x in PITCH_DEG]
 for k in range(-2000,26001,7):
  alt=k*1.0
  assert n1.pitch_command_deg(alt)==s2.pitch_command_deg(alt,9000.) and n1.pitch_index(table,alt)==s2.pitch_index(table,alt,9000.),alt;n+=1
 for bad in (math.nan,math.inf,-math.inf,None,True,'9000'):
  assert n1.pitch_command_deg(bad) is None;n+=1
 keep=lambda r,reason:(not r['applied'] and r['reason']==reason and r['applied_pitch']==4)
 assert keep(n1.decide('A',4,None,False,2000.,table),'no S1 roles') and keep(n1.decide('S',4,['S'],False,2000.,table),'striker');n+=2
 assert keep(n1.decide('A',4,['S'],None,2000.,table),'unknown own MWS') and keep(n1.decide('A',4,['S'],True,2000.,table),'own MWS');n+=2
 assert keep(n1.decide('A',4,['S'],False,math.nan,table),'non-finite altitude');n+=1
 r=n1.decide('A',1,['S'],False,2000.,[math.radians(x) for x in (-45,0,45)]);assert not r['applied'] and r['reason']=='no unique pitch table entry' and r['applied_pitch']==1 and r['command_deg']==10.;n+=1
 assert keep(n1.decide('A',4,['S'],False,2000.,table+[math.radians(10)]),'no unique pitch table entry');n+=1
 r=n1.decide('A',4,['S'],False,2000.,table);assert r==dict(applied=True,applied_pitch=7,command_deg=10.,reason='altitude_hold'),r;n+=1
 r=n1.decide('A',5,['S'],False,9000.,table);assert r['applied'] and r['applied_pitch']==5;n+=1   # 同じ番号でも規則が決めた行（applied）
 for bad in ((True,),(1.5,),(-1,),(9,)):
  try:n1.decide('A',bad[0],['S'],False,2000.,table);raise AssertionError('invalid input accepted %r'%(bad,))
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
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-N1-deploy>','exec'),local);functions.append(local['deploy'])
 adapter.STRIKERS=1;adapter.INCOMING_RETARGET=True;adapter.AMMO_RESERVE=True;adapter.DUAL_ENGAGE=True;adapter.SUPPORT_ALTITUDE_HOLD=True
 d2_adapter.STRIKERS=1;d2_adapter.INCOMING_RETARGET=True;d2_adapter.AMMO_RESERVE=True;d2_adapter.DUAL_ENGAGE=True
 def mws_list(on):return [types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))] if on else []
 def full_deploy(mutate=None):
  cases=held=0;changed=0;held_mws=0;strikers_seen=0;dstdir_changed=0
  for layout,own,mws,scene,alt,pitch in itertools.product(LAYOUTS,('F1','F2','F3','F4'),(False,True),(0,1,3,5,6),ALTITUDES,(0,4,8)):
   LAYOUT['name']=layout;ALT['v']=alt;AMMO['v']=2
   for target in range(0,min(len(SCENES[scene]),5)+1,2):
    CLOCK['t']=0.;incoming=dict(turn=5,pitch=pitch,target=target,shotInterval=3,shotThreshold=2);before=copy.deepcopy(incoming)
    a0,name,raw=agent(own,'none',scene);a0.mws[0]=mws_list(mws)
    want=dict(d2_adapter.apply_turn(a0,0,name,a0.ourMotion[0],a0.ourObservables[0],a0.mws[0],dict(incoming)))
    strikers=a0._s1_last_decision.get('strikers');strikers=None if strikers is None else list(strikers)
    altitude=-LAYOUTS[layout][own][2] if alt is None else alt
    assert want['pitch']==pitch
    d2_only=dict(want)
    want['pitch']=expected_pitch(own,pitch,strikers,mws,altitude)
    outputs=[]
    for k,fn in enumerate(functions):
     a,name,raw=agent(own,'none',scene);a.mws[0]=mws_list(mws)
     actual=[dict(want)] if k==0 else [dict(incoming)]
     fn(a,actual);outputs.append(output(a,name))
     if k==1:
      assert actual==[incoming] and incoming==before
      r=a._s1_last_decision['n1']
      rule=strikers is not None and own not in strikers and not mws
      assert r['nn_pitch']==pitch and r['applied_pitch']==want['pitch'] and r['applied']==rule and not str(r['reason']).startswith('invalid'),(layout,own,mws,alt,r)
      assert abs(r['altitude']-altitude)<1e-9 if r['altitude'] is not None else not rule
    if mutate is None:
     assert outputs[0]==outputs[1],(layout,own,mws,scene,alt,pitch,target)
     if want['pitch']!=pitch:
      # pitchの差し替えが実deployの出力（目標方向・最後の行動の観測）まで届くこと：D2だけの行動で同じdeployを通した出力と違う
      a,name,raw=agent(own,'none',scene);a.mws[0]=mws_list(mws);functions[0](a,[d2_only]);dstdir_changed+=output(a,name)!=outputs[0]
    elif outputs[0]!=outputs[1]:return 'detected'
    held+=want['pitch']!=pitch or (strikers is not None and own not in strikers and not mws)
    changed+=want['pitch']!=pitch;held_mws+=mws and strikers is not None and own not in strikers
    strikers_seen+=strikers is not None and own in strikers
    cases+=1
  return cases,held,changed,held_mws,strikers_seen,dstdir_changed
 cases,held,changed,held_mws,strikers_seen,dstdir_changed=full_deploy()
 LAYOUT['name']='A';ALT['v']=None;AMMO['v']=4
 assert held>0 and changed>0 and held_mws>0 and strikers_seen>0 and dstdir_changed==changed
 # 変異：目標高度・区切り・角度を変えると、独立の期待値との食い違いで必ず検出される
 mutants={}
 for label,attr,value in (('H=12000','HOLD_ALTITUDE_M',12000.),('H=8500','HOLD_ALTITUDE_M',8500.),('band_small=500','BAND_SMALL_M',500.),('band_large=1000','BAND_LARGE_M',1000.),('pitch_large=15','PITCH_LARGE_DEG',15.),('pitch_small=10','PITCH_SMALL_DEG',10.)):
  old=getattr(n1,attr);setattr(n1,attr,value)
  try:mutants[label]=full_deploy(mutate=label)
  except AssertionError:mutants[label]='detected'
  setattr(n1,attr,old)
 assert all(v=='detected' for v in mutants.values()),mutants
 # 旗：SUPPORT_ALTITUDE_HOLD=false ならD2 adapterと、返す行動・判断が完全一致（n1の記録も付かない）
 equal_d2=0
 adapter.SUPPORT_ALTITUDE_HOLD=False
 for own,mws,turn,scene,ammo,alt in itertools.product(('F1','F2','F3','F4'),(False,True),range(0,11,2),SCENES,(1,2,4),(None,2000.,12000.)):
  AMMO['v']=ammo;ALT['v']=alt;got=[]
  for mod in (adapter,d2_adapter):
   a,name,raw=agent(own,'none',scene)
   action=dict(turn=turn,pitch=4,target=min(2,len(SCENES[scene])),shotInterval=1,shotThreshold=2)
   result=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],mws_list(mws),action)
   got.append((result,a._s1_last_decision,result is action))
  assert got[0]==got[1] and 'n1' not in got[0][1];equal_d2+=1
 adapter.SUPPORT_ALTITUDE_HOLD=True;AMMO['v']=4;ALT['v']=None
 # 失敗の切り分け：N1の判定が例外（pitch表が壊れている）でも、D2の行動のまま返す
 a,name,raw=agent('F1','none',1);a.pitchTable=RuntimeTable([math.nan]*9);a0,_,_=agent('F1','none',1)
 incoming=dict(turn=5,pitch=4,target=1,shotInterval=3,shotThreshold=2)
 want=d2_adapter.apply_turn(a0,0,name,a0.ourMotion[0],a0.ourObservables[0],[],dict(incoming))
 r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 assert r==want and a._s1_last_decision['n1']['reason']=='no unique pitch table entry' and not a._s1_last_decision['n1']['applied']
 a,name,raw=agent('F1','none',1);a.pitchTable=None
 r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 assert r==want and a._s1_last_decision['n1']['reason'].startswith('invalid:') and not a._s1_last_decision['n1']['applied']
 # 合法snapshotが作れないときも何も変えない
 a,name,raw=agent('F1','none',1);del raw['F1']['spec']['weapon']['numMsls']
 r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 assert r['pitch']==4 and a._s1_last_decision['mode']=='R0_INVALID' and a._s1_last_decision['n1']['reason']=='no legal snapshot'
 # 高度の指令ではない行動の約束（no_vertical_maneuver / use_altitude_command）なら変えない
 for attr in ('no_vertical_maneuver','use_altitude_command'):
  a,name,raw=agent('F1','none',1);setattr(a,attr,True)
  r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
  assert r['pitch']==4 and a._s1_last_decision['n1']['reason']=='pitch action is not a pitch angle'
 units=reference_units()
 imports=set()
 for f in ('p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','s1_adapter.py'):
  tree=ast.parse((HERE/'helpers'/f).read_text())
  imports|={n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import)}|{n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math'},imports
 for f in ('s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py'):assert sha(HERE/'helpers'/f)==sha(D2_HELPERS/f),f
 for f in ('s1_adapter.py','n1_reference.py'):
  text=(HERE/'helpers'/f).read_text();assert '.truth' not in text and 'isSame' not in text,f
 checks=dict(status='passed',actual_complete_deploy_comparisons=cases,n1_rule_rows=held,pitch_changed_cases=changed,pitch_change_reaches_deploy_output_cases=dstdir_changed,support_under_own_MWS_kept=held_mws,striker_cases=strikers_seen,
   mutants=mutants,flag_off_equal_to_D2_adapter_cases=equal_d2,reference_unit_checks=units,failure_isolation_checked=True,stdlib_only_imports=sorted(imports),
   s1_p1_w1_d2_reference_bytes_equal_D2=True,pitch_command_equal_to_S2_reference_9km=True,
   track_truth_not_referenced_in_submission_modules=True,native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py',*('helpers/'+h for h in HELPERS),'helpers/s1_arm.py')})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})

if __name__=='__main__':main()
