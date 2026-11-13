"""実deploy全体をstdlibの境界stubで照合。native互換性は別途Kaggle。"""
import ast,copy,hashlib,importlib.util,itertools,math,sys,types,zipfile
from common import HERE,ROOT,save,sha
from package import BASE,transform,restore
pkg=types.ModuleType('g1_test');pkg.__path__=[str(HERE/'helpers')];sys.modules['g1_test']=pkg
from g1_test.g1_adapter import apply_turn,reset_agent,nearest_turn
from g1_test.g1_reference import Aircraft,PARAMS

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


def main():
 source=zipfile.ZipFile(BASE).read('R8ContestPyAgentSample01.py').decode();patched=transform(source)
 assert restore(patched)==source
 original_tree=ast.parse(source);patched_tree=ast.parse(patched)
 def deploy(tree):return next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
 class Track:
  def to_json(self):return {}
  def pos(self):return (150000.,0.,-10000.)
  def vel(self):return (300.,0.,0.)
 ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:Vec([0]*shape[0]),array=lambda a:Vec(a),float32=float,inf=float('inf'),linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
  atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=Track,calcRNorm=lambda *args:.1,_g1_apply_turn=apply_turn)
 functions=[]
 for tree in (original_tree,patched_tree):
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-G1-deploy>','exec'),local);functions.append(local['deploy'])
 cases=0
 for own,enabled,mws,turn,pitch,target in itertools.product(('F1','F2'),(False,True),(False,True),range(11),(0,4,8),(0,1)):
  incoming=[dict(turn=turn,pitch=pitch,target=target,shotInterval=0,shotThreshold=2)];before=copy.deepcopy(incoming);outputs=[];evidence=None
  for i,fn in enumerate(functions):
   a,name,raw=agent(own);a.g1_enabled=enabled
   if target:a.lastTrackInfo=[Track()];a.lastTrackInfo[0].truth='observed-track'
   if mws:a.mws[0]=[types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))]
   actual=copy.deepcopy(incoming)
   if i==0 and enabled and own=='F1' and not mws:
    # Independently derive the fixed patrol vector at 10km: (escortV=300, tangential=350).
    expected=math.atan2(350.,300.)-.7
    actual[0]['turn']=nearest_turn(a.turnTable,expected,turn)
   fn(a,actual);outputs.append(output(a,name))
   if i==1:
    assert actual==incoming
    evidence=a._g1_last_decision
    if enabled and own=='F1' and not mws:assert a.ourMotion[0].last_conversion_args==([0.,0.,0.],'FSD',False)
  assert outputs[0]==outputs[1],(own,enabled,mws,turn,pitch,target)
  assert before==incoming
  if enabled and mws and own=='F1':assert evidence['mode']=='R0_EVADE'
  cases+=1
 permutations=0
 for order in itertools.permutations(('F1','F2','F3','F4')):
  for angle in (0.,math.pi):
   guards=[];applied=[]
   for own in ('F1','F2','F3','F4'):
    a,name,raw=agent(own,angle,order+('Escort',));action=dict(turn=5,target=0,pitch=4)
    result=apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],action)
    guards.append(a._g1_last_decision['guard']);applied.append(a._g1_last_decision['intervenes'])
    assert action==dict(turn=5,target=0,pitch=4)
    if own=='F1':assert result['turn']==7
   assert set(guards)=={'F1'} and sum(applied)==1
   permutations+=1
 # Expiry, leash, handoff, reset: exact same reference module as the frozen design.
 assert (HERE/'helpers/g1_reference.py').read_bytes()==(ROOT/'experiments/2026-11-13_mission-switch-design/reference.py').read_bytes()
 for malformed in ('missing_mws','ambiguous_escort','missing_initial','nonfinite','duplicate_name'):
  a,name,raw=agent();action=dict(turn=5,target=0,pitch=4)
  if malformed=='missing_mws':raw['F1']['sensor']={}
  if malformed=='ambiguous_escort':raw['Escort']['spec']['sensor']['radar']={}
  if malformed=='missing_initial':a.manager.getElapsedTime=lambda:3.
  if malformed=='nonfinite':a.ourMotion[0].p=(math.nan,0,0)
  if malformed=='duplicate_name':a.parents['1']=a.parents['0']
  result=apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],action)
  assert result is action and not a._g1_last_decision['intervenes'],malformed
 # Separate instances and explicit reset, and rollback to a new initial formation.
 a,name,raw=agent();apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(turn=5));first=a._g1_switch
 reset_agent(a);assert a._g1_switch is not first and a._g1_switch.ranking is None
 assert nearest_turn([-.1,.1],0.,1)==1 and nearest_turn([-.1,.1],0.,5)==0
 assert nearest_turn([-.5,.5],math.pi,0)==1
 checks=dict(status='passed',actual_complete_deploy_comparisons=cases,friend_order_color_cases=permutations,malformed_fallbacks=5,
   disabled_exact_full_deploy=True,enabled_only_local_turn_copy=True,self_MWS_priority=True,non_guard_R0=True,
   firing_accessor_and_cooldown_last_action_preserved=True,reference_byte_exact=True,reset_and_per_instance_state=True,
   body_yaw_not_velocity=True,non_boolean_runtime_table_regression=True,native_or_ML_imports=False,native_compatibility_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','helpers/g1_adapter.py','helpers/g1_reference.py','test_agent.py')})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})

if __name__=='__main__':main()
