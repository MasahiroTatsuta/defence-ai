"""Kaggle指定環境専用。既存実入力のNN厳密再生とnative座標変換の契約検査。"""
import ast,hashlib,itertools,json,math,os,sys,time,types,zipfile
from pathlib import Path
from codec import save


def native_contract():
 import numpy as np
 import SubmissionAgent.R8ContestPyAgentSample01 as module
 from ASRCAISim1.core import MotionState,Quaternion,nljson,PureFlatCRS,Time
 from BasicAgentUtility.util import TeamOrigin
 from SubmissionAgent.g1_adapter import apply_turn,nearest_turn,reset_agent
 klass=module.R8ContestPyAgentSample01
 crs=PureFlatCRS(None,None);crs.initialize();crs.validate()
 # The deployed original body is recoverable exactly by removing only the two hooks/import.
 source=Path(module.__file__).read_text()
 stripped=source.removeprefix('from .g1_adapter import apply_turn as _g1_apply_turn, reset_agent as _g1_reset_agent\n').replace('\t\t\tmyAction=_g1_apply_turn(self,pIdx,parentFullName,myMotion,myObs,myMWS,myAction)\n','').replace('\t\t_g1_reset_agent(self)\n','')
 assert hashlib.sha256(stripped.encode()).hexdigest()==SPEC['candidate']['base_members_sha256']['R8ContestPyAgentSample01.py']
 fn=next(n for c in ast.parse(stripped).body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
 ns=dict(vars(module));exec(compile(ast.Module(body=[fn],type_ignores=[]),'<original-deploy>','exec'),ns);original=ns['deploy']
 def build(own,east,order):
  team=TeamOrigin(east,100000.)
  positions=dict(F1=(10000.,0.,-10000.),F2=(20000.,0.,-10000.),F3=(30000.,0.,-10000.),F4=(40000.,0.,-10000.),Escort=(0.,0.,-10000.))
  raw={}
  for name in positions:
   escort=name=='Escort';spec=dict(weapon=dict(numMsls=0 if escort else 4),stealth=dict(rcsScale=16 if escort else 1),sensor={})
   if not escort:spec['sensor']['radar']={}
   raw[name]=dict(isAlive=True,weapon=dict(remMsls=0 if escort else 4),spec=spec,sensor=dict(mws=dict(track=[])))
  raw[own]['shared']=dict(fighter={n:raw[n] for n in order if n!=own})
  own_obs=nljson(raw[own]);names=[own]+[str(n) for n,obs in own_obs.at_p('/shared/fighter').items()];observations=[own_obs]+[own_obs.at_p('/shared/fighter').at(n) for n in names[1:]]
  yaw=team.getAZ()+.7;motions=[]
  for name in names:
   m=MotionState(crs,Time(),team.relBtoP(positions[name]),team.relBtoP([300.,0.,0.]),[0.,0.,0.],Quaternion.fromAzimuthElevationBank(yaw,.2,-.1),'FSD');motions.append(m)
  parent=types.SimpleNamespace(isAlive=lambda:True,getFullName=lambda:own,observables=own_obs,isLaunchableAt=lambda track:True)
  a=types.SimpleNamespace(parents={'0':parent},ourMotion=motions,ourObservables=observations,teamOrigin=team,
   manager=types.SimpleNamespace(getElapsedTime=lambda:0.,getTime=lambda:100.,getEpoch=lambda:0.),lastTrackInfo=[],
   dstAz_relative=True,turnTable=[math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15,30,45)],
   actionInfos={own:types.SimpleNamespace(velRecovery=False,lastShotTimes={})},mws=[[] for _ in names],use_action_mask=False,
   use_override_evasion=True,last_action_dim=10,no_vertical_maneuver=False,use_altitude_command=False,pitchTable=[math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15)],
   always_maxAB=True,minimumV=150,minimumRecoveryV=180,minimumRecoveryDstV=200,use_Rmax_fire=True,shotIntervalTable=[5,10,20,40,80],shotThresholdTable=[0,.1,.2,.3,.4,.5],maxSimulShot=4,observables={own:{}},evasion_turnTable=[math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15,30,45)])
  a.turnTable=np.asarray(a.turnTable,dtype=np.float64);a.evasion_turnTable=np.asarray(a.evasion_turnTable,dtype=np.float64)
  a._fixture_names=names
  for f in ('extractFriendObservables','extractFriendMissileObservables','extractEnemyMissileObservables'):setattr(a,f,lambda:None)
  return a
 def summary(a,own):
  i=a.actionInfos[own]
  return dict(dstDir=i.dstDir.tolist(),dstThrottle=i.dstThrottle,asThrottle=i.asThrottle,keepVel=i.keepVel,velRecovery=i.velRecovery,lastShotTimes=i.lastShotTimes,launchFlag=i.launchFlag,target_truth=str(i.target.truth),last=a.last_action_obs[own].tolist(),decision={k:str(v) for k,v in a.observables[own]['decision'].items() if k!='Fire'})
 count=0;rolecases=0;records=[]
 for east,own,enabled,mws,turn,pitch in itertools.product((False,True),('F1','F2'),(False,True),(False,True),range(11),(0,4,8)):
  outcomes=[]
  for new in (False,True):
   a=build(own,east,('F1','F2','F3','F4','Escort'));a.g1_enabled=enabled
   if mws:a.mws[0]=[types.SimpleNamespace(dir=lambda:np.array([1.,0.,0.]))]
   action=dict(turn=turn,pitch=pitch,target=0,shotInterval=0,shotThreshold=2);expected=dict(action)
   if not new and enabled and own=='F1' and not mws:
    # Team relative desired atan2(350,300), heading differs from velocity by .7rad.
    relative=math.atan2(350.,300.)-.7
    expected['turn']=min(range(11),key=lambda i:(abs(a.turnTable[i]-relative),i!=turn,i))
   (klass.deploy if new else original)(a,[action if new else expected])
   if new:
    assert action==dict(turn=turn,pitch=pitch,target=0,shotInterval=0,shotThreshold=2)
    if enabled and own=='F1' and not mws:assert a._g1_last_decision['intervenes'] and a._g1_last_decision['applied_turn']==7
    if enabled and own=='F1' and mws:assert a._g1_last_decision['mode']=='R0_EVADE'
   outcomes.append(summary(a,own))
  assert outcomes[0]==outcomes[1],(east,own,enabled,mws,turn,pitch)
  count+=1
 for order in itertools.permutations(('F1','F2','F3','F4')):
  for east in (False,True):
   ds=[]
   for own in ('F1','F2','F3','F4'):
    a=build(own,east,order+('Escort',));incoming=dict(turn=5,pitch=4,target=0)
    apply_turn(a,0,own,a.ourMotion[0],a.ourObservables[0],[],incoming);ds.append(a._g1_last_decision)
   assert {d['guard'] for d in ds}=={'F1'} and sum(d['intervenes'] for d in ds)==1
   rolecases+=1
 # Native wrapper types, deterministic state handoff and explicit validation reset.
 for east in (False,True):
  a=build('F2',east,('F1','F2','F3','F4','Escort'));action=dict(turn=5)
  apply_turn(a,0,'F2',a.ourMotion[0],a.ourObservables[0],[],action);assert a._g1_last_decision['guard']=='F1'
  f1=a.ourObservables[a._fixture_names.index('F1')];f1['weapon']['remMsls']=0
  a.manager.getElapsedTime=lambda:3.
  apply_turn(a,0,'F2',a.ourMotion[0],a.ourObservables[0],[],action);assert a._g1_last_decision['guard']=='F2' and a._g1_last_decision['intervenes']
  reset_agent(a);assert a._g1_switch.ranking is None
 return dict(status='passed',native_full_deploy_cases=count,native_friend_order_color_cases=rolecases,
   actual_MotionState_TeamOrigin_nljson=True,actual_numpy_radians_table=True,explicit_PureFlatCRS_fixture=True,cache_aligned_to_native_object_iteration=True,body_yaw_not_velocity=True,runtime_radians=True,self_MWS_priority=True,
   disabled_R0_exact=True,enabled_only_local_turn=True,original_shot_and_last_action_code_byte_exact=True,
   Agent_in_live_simulation=False,performance_samples_added=0)


def main():
 global SPEC
 assert sys.platform=='linux' and sys.version_info[:2]==(3,10)
 os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4])
 import torch
 assert torch.__version__.split('+')[0]=='2.7.0' and not torch.cuda.is_available()
 torch.set_num_threads(1);started=time.monotonic();SPEC=json.loads(Path(sys.argv[1]).read_bytes());dest=Path(sys.argv[2]);dest.mkdir()
 package=Path('SubmissionAgent')
 for n,h in SPEC['candidate']['members_sha256'].items():assert hashlib.sha256((package/n).read_bytes()).hexdigest()==h,n
 state=torch.load(package/'model.pth',map_location='cpu',weights_only=True)
 assert len(state)==315 and all(torch.isfinite(t).all().item() for t in state.values())
 save(dest/'native_math.json',native_contract())
 from d1_replay import replay
 fixture=Path(sys.argv[3]);assert hashlib.sha256(fixture.read_bytes()).hexdigest()==SPEC['fixture']['sha256']
 proof=replay(fixture);assert proof['status']=='passed' and all(p['calls']==128 for p in proof['proofs'])
 save(dest/'NN_replay.json',proof)
 save(dest/'contract.json',dict(status='passed',state_tensors=315,model_sha256=hashlib.sha256((package/'model.pth').read_bytes()).hexdigest(),
   policy_and_NN_bytes_unchanged=True,exact_saved_inputs_actions_logits_hidden_rng=True,
   native_math_passed=True,native_live_matches=0,performance_samples_added=0,wall_seconds=time.monotonic()-started,
   candidate_SHA256=SPEC['candidate']['sha256'],Source_SHA256=SPEC['source_sha256']))
 print('OUT G1 CPU contract passed; native live matches remain unreleased',flush=True)

if __name__=='__main__':main()
