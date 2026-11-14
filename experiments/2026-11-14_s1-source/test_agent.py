"""実R0 deploy全体をstdlibの境界stubで照合（G1 test_agent.pyと同じstub）。native互換性は別途Kaggle。"""
import ast,copy,importlib,itertools,math,sys,types,zipfile
from common import HERE,ROOT,save,sha
from package import BASE,transform,restore,ARMS,arm_source
pkg=types.ModuleType('s1_test');pkg.__path__=[str(HERE/'helpers')];sys.modules['s1_test']=pkg
import s1_test.s1_adapter as adapter
from s1_test.s1_adapter import apply_turn,reset_agent,nearest_turn
from s1_test.s1_reference import Aircraft,PARAMS,StrikerSwitch,Capsule,is_escort_track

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
 def dirPtoH(self,v,*args):
  self.last_conversion_args=args
  return Vec([math.cos(self.yaw)*v[0]+math.sin(self.yaw)*v[1],-math.sin(self.yaw)*v[0]+math.cos(self.yaw)*v[1],v[2]])

class Origin:
 def __init__(self,angle=0):self.motion=Motion((0,0,0),yaw=angle)
 def relPtoB(self,v):return self.motion.dirPtoH(v)
 def relBtoP(self,v):return self.motion.dirHtoP(v)


def obs(ammo=4,initial=4,rcs=1,radar=True):
 o=dict(isAlive=True,weapon=dict(remMsls=ammo),spec=dict(weapon=dict(numMsls=initial),stealth=dict(rcsScale=rcs),sensor={}),sensor=dict(mws=dict(track=[])))
 if radar:o['spec']['sensor']['radar']={}
 return o

def agent(own='F1',angle=0,order=('F1','F2','F3','F4','Escort')):
 positions=dict(F1=(10000,0,-10000),F2=(20000,0,-10000),F3=(30000,0,-10000),F4=(40000,0,-10000),Escort=(0,0,-10000))
 team=Origin(angle);raw={n:obs() if n!='Escort' else obs(0,0,16,False) for n in positions}
 raw[own]['shared']=dict(fighter={n:raw[n] for n in order if n!=own})
 names=[own]+[n for n in order if n!=own];motions=[Motion(team.relBtoP(positions[n]),team.relBtoP((300,0,0)),yaw=angle+.7) for n in names]
 parent=types.SimpleNamespace(isAlive=lambda:True,getFullName=lambda:own,observables=Obs(raw[own]),isLaunchableAt=lambda track:True)
 a=types.SimpleNamespace(parents={'0':parent},ourMotion=motions,ourObservables=[Obs(raw[n]) for n in names],teamOrigin=team,
  manager=types.SimpleNamespace(getElapsedTime=lambda:0.,getTime=lambda:100.,getEpoch=lambda:0.),lastTrackInfo=[],
  dstAz_relative=True,turnTable=[math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15,30,45)],
  actionInfos={own:types.SimpleNamespace(velRecovery=False,lastShotTimes={})},mws=[[] for n in names],use_action_mask=False,
  use_override_evasion=True,last_action_dim=10,no_vertical_maneuver=False,use_altitude_command=False,pitchTable=[math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15)],
  always_maxAB=True,minimumV=150,minimumRecoveryV=180,minimumRecoveryDstV=200,use_Rmax_fire=True,shotIntervalTable=[5,10,20,40,80],shotThresholdTable=[0,.1,.2,.3,.4,.5],maxSimulShot=4,observables={own:{}},evasion_turnTable=[math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15,30,45)])
 a.turnTable=RuntimeTable(a.turnTable)
 for f in ('extractFriendObservables','extractFriendMissileObservables','extractEnemyMissileObservables'):setattr(a,f,lambda:None)
 return a,own,raw


def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)


class Track:
 def __init__(self,p=(150000.,0.,-10000.),v=(300.,0.,0.)):self.p=p;self.v=v;self.truth='observed-track'
 def to_json(self):return {}
 def pos(self):return self.p
 def vel(self):return self.v

def set_k(k):adapter.STRIKERS=k

def reference_units():
 n=0
 # 航跡判定：位置・高度・速度
 assert is_escort_track((120000,0,-10000),(0,250,0));assert not is_escort_track((120000,0,-10000),(0,450,0))
 assert not is_escort_track((120000,0,-5000),(0,250,0));assert not is_escort_track((90000,0,-10000),(0,250,0))
 assert not is_escort_track((120000,0,-10000),(0,150,0));n+=5
 # 軌道モデル：直線区間/弧の点と位相の推定
 c=Capsule();q,tg=c.point(100000.);assert abs(q[0]-125000)<1e-6 and abs(q[1])<1e-6 and tg==(0.,1.)
 u,s,d=c.locate((125000.,0.),(0.,250.));assert s==1 and d<=c.STEP/2+1e-6 and abs(c.point(u)[0][1])<=c.STEP/2+1e-6
 u,s,d=c.locate((115000.,0.),(0.,250.));assert s==-1 and d<=c.STEP/2+1e-6  # 西側の直線を北向き＝時計回り
 q,_=c.point(c.LEG+c.ARC/2);assert abs(q[0]-120000)<1e-6 and abs(q[1]-105000)<1e-6;n+=4
 # 会合点：東側直線を北へ250m/s、自機(75km,0)・速度300m/s。独立に4回反復した値と一致
 F=[Aircraft(f'F{i}',(75000.-i*1000,0.,-5000.),(300.,0.,0.),4) for i in range(4)];E=Aircraft('E',(-120000.,0.,-10000.),(0.,0.,0.),0)
 sw=StrikerSwitch(1);r=sw.step(0.,'F0',F,E,[((125000.,0.,-10000.),(0.,250.,0.))],False)
 u0=sw.memory[1];tau=0.;tgt=c.point(u0)[0]
 for _ in range(4):tau=math.hypot(tgt[0]-75000,tgt[1])/300;tgt=c.point(u0+250*tau)[0]
 assert r['mode']=='STRIKE' and abs(r['target'][0]-tgt[0])<1e-6 and abs(r['target'][1]-tgt[1])<1e-6 and abs(r['bearing']-math.atan2(tgt[1],tgt[0]-75000))<1e-12;n+=1
 # 未探知時の探索目標（yは±100kmに制限）
 F2=[Aircraft(f'F{i}',(0.-i*1000,130000.,-5000.),(300.,0.,0.),4) for i in range(4)]
 r=StrikerSwitch(1).step(0.,'F0',F2,E,[],False);assert r['mode']=='SEARCH' and r['target']==(120000.,100000.);n+=1
 # 役の固定・交代・K=2・非突破役/MWS/不明MWS
 for k in (1,2):
  sw=StrikerSwitch(k);r=[sw.step(0.,f.name,F,E,[],False) for f in F]
  assert [x['intervenes'] for x in r]==[True]*k+[False]*(4-k) and r[0]['strikers']==tuple(f'F{i}' for i in range(k))
  G=[F[0]._replace(ammo=0) if hasattr(F[0],'_replace') else Aircraft('F0',F[0].p,F[0].v,0)]+F[1:]
  r=sw.step(3.,'F1',G,E,[],False);assert r['strikers'][0]=='F1' and r['intervenes'];n+=2
  r=sw.step(3.,'F1',G,E,[],True);assert r['mode']=='R0_EVADE' and not r['intervenes']
  r=sw.step(3.,'F1',G,E,[],None);assert r['mode']=='R0_UNKNOWN_MWS' and not r['intervenes'];n+=2
 # 記憶：別時刻の新観測は予測位置に最も近い航跡を採用、同時刻は更新しない、時刻巻戻りでreset
 sw=StrikerSwitch(1);sw.step(0.,'F0',F,E,[((125000.,0.,-10000.),(0.,250.,0.))],False);m0=sw.memory
 sw.step(0.,'F1',F,E,[((115000.,50000.,-10000.),(0.,-250.,0.))],False);assert sw.memory==m0
 sw.step(10.,'F0',F,E,[((115000.,50000.,-10000.),(0.,-250.,0.)),((125000.,2600.,-10000.),(0.,250.,0.))],False)
 assert sw.memory[0]==10. and sw.memory[2]==1;n+=2
 sw.step(5.,'F0',F,E,[],False);assert sw.memory is None and sw.ranking is None;n+=1
 # 非有限・重複名・初期隊形なし
 assert not StrikerSwitch(1).step(3.,'F0',F,E,[],False)['intervenes']
 assert not StrikerSwitch(1).step(0.,'F0',F+[F[0]],E,[],False)['intervenes']
 bad=[Aircraft('F0',(math.nan,0.,0.),(300.,0.,0.),4)]+F[1:];assert not StrikerSwitch(1).step(0.,'F0',bad,E,[],False)['intervenes']
 r=StrikerSwitch(1).step(0.,'F0',F,E,[((math.nan,0.,-10000.),(0.,250.,0.)),((125000.,0.,-10000.),(0.,250.,0.))],False);assert r['mode']=='STRIKE';n+=4
 return n

def main():
 source=zipfile.ZipFile(BASE).read('R8ContestPyAgentSample01.py').decode();patched=transform(source)
 assert restore(patched)==source
 original_tree=ast.parse(source);patched_tree=ast.parse(patched)
 def deploy(tree):return next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
 ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:Vec([0]*shape[0]),array=lambda a:Vec(a),float32=float,inf=float('inf'),linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
  atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=Track,calcRNorm=lambda *args:.1,_s1_apply_turn=apply_turn)
 functions=[]
 for tree in (original_tree,patched_tree):
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-S1-deploy>','exec'),local);functions.append(local['deploy'])
 cases=0
 for k in (1,2):
  set_k(k);strikers={1:('F4',),2:('F4','F3')}[k]
  for own,enabled,mws,turn,pitch,target in itertools.product(('F1','F3','F4'),(False,True),(False,True),range(11),(0,4,8),(0,1)):
   incoming=[dict(turn=turn,pitch=pitch,target=target,shotInterval=0,shotThreshold=2)];before=copy.deepcopy(incoming);outputs=[];evidence=None
   for i,fn in enumerate(functions):
    a,name,raw=agent(own);a.s1_enabled=enabled
    if target:a.lastTrackInfo=[Track(p=(60000.,20000.,-3000.),v=(-400.,0.,0.))]  # 戦闘機の航跡（護衛判定に掛からない）
    if mws:a.mws[0]=[types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))]
    actual=copy.deepcopy(incoming)
    if i==0 and enabled and own in strikers and not mws:
     # 未探知の探索目標(120km, y=0)へ。stub位置F3=30km/F4=40km、y=0なので team方位0、機体yaw .7
     actual[0]['turn']=nearest_turn(a.turnTable,0.-.7,turn)
    fn(a,actual);outputs.append(output(a,name))
    if i==1:
     assert actual==incoming
     evidence=a._s1_last_decision
     if enabled and own in strikers and not mws:assert a.ourMotion[0].last_conversion_args==([0.,0.,0.],'FSD',False) and evidence['mode']=='SEARCH'
   assert outputs[0]==outputs[1],(k,own,enabled,mws,turn,pitch,target)
   assert before==incoming
   if enabled and mws and own in strikers:assert evidence['mode']=='R0_EVADE'
   if enabled and own not in strikers:assert evidence['mode']=='R0_SUPPORT' and not evidence['intervenes']
   if not enabled:assert evidence['mode']=='R0_DISABLED'
   cases+=1
 permutations=0
 for k in (1,2):
  set_k(k)
  for order in itertools.permutations(('F1','F2','F3','F4')):
   for angle in (0.,math.pi):
    sets=[];applied=[]
    for own in ('F1','F2','F3','F4'):
     a,name,raw=agent(own,angle,order+('Escort',));action=dict(turn=5,target=0,pitch=4)
     result=apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],action)
     sets.append(a._s1_last_decision['strikers']);applied.append(a._s1_last_decision['intervenes'])
     assert action==dict(turn=5,target=0,pitch=4)
     if a._s1_last_decision['intervenes']:assert result['turn']==nearest_turn(a.turnTable,-.7,5)==0
    assert len(set(sets))==1 and sets[0]==('F4','F3')[:k] and sum(applied)==k
    permutations+=1
 set_k(1)
 # 敵護衛航跡あり：deploy経由でSTRIKEになり、turnは参照の方位から
 a,name,raw=agent('F4');a.lastTrackInfo=[Track(p=(125000.,0.,-10000.),v=(0.,250.,0.))]
 apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(turn=5));d=a._s1_last_decision
 assert d['mode']=='STRIKE' and d['escort_tracks']==1 and d['applied_turn']==nearest_turn(a.turnTable,d['bearing']-.7,5)
 for malformed in ('missing_mws','ambiguous_escort','missing_initial','nonfinite','duplicate_name'):
  a,name,raw=agent('F4');action=dict(turn=5,target=0,pitch=4)
  if malformed=='missing_mws':raw['F4']['sensor']={}
  if malformed=='ambiguous_escort':raw['Escort']['spec']['sensor']['radar']={}
  if malformed=='missing_initial':a.manager.getElapsedTime=lambda:3.
  if malformed=='nonfinite':a.ourMotion[0].p=(math.nan,0,0)
  if malformed=='duplicate_name':a.parents['1']=a.parents['0']
  result=apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],action)
  assert result is action and not a._s1_last_decision['intervenes'],malformed
 a,name,raw=agent('F4');apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(turn=5));first=a._s1_switch
 reset_agent(a);assert a._s1_switch is not first and a._s1_switch.ranking is None
 units=reference_units()
 # 2候補で異なるのはarm定数だけ
 assert arm_source(1)!=arm_source(2) and ARMS=={'S1a':1,'S1b':2}
 imports={n.names[0].name.split('.')[0] for f in ('s1_reference.py','s1_adapter.py') for n in ast.walk(ast.parse((HERE/'helpers'/f).read_text())) if isinstance(n,ast.Import)}
 imports|={n.module for f in ('s1_reference.py','s1_adapter.py') for n in ast.walk(ast.parse((HERE/'helpers'/f).read_text())) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math','dataclasses'},imports
 checks=dict(status='passed',actual_complete_deploy_comparisons=cases,friend_order_color_cases=permutations,malformed_fallbacks=5,reference_unit_checks=units,
   disabled_exact_full_deploy=True,enabled_only_local_turn_copy=True,self_MWS_priority=True,non_striker_R0=True,escort_track_strike_via_deploy=True,
   firing_accessor_and_cooldown_last_action_preserved=True,reset_and_per_instance_state=True,stdlib_only_imports=sorted(imports),
   native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','helpers/s1_adapter.py','helpers/s1_reference.py','test_agent.py')})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})

if __name__=='__main__':main()
