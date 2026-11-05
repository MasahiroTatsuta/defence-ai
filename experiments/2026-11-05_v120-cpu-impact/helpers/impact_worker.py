"""Kaggle限定の隔離診断。公式対戦や提出Agentへ変更・観測を注入しない。"""
import copy,hashlib,json,math,os,random,sys
from pathlib import Path

def native(v):
 if hasattr(v,'tolist'):return native(v.tolist())
 if isinstance(v,dict):return {str(k):native(w) for k,w in v.items()}
 if isinstance(v,(list,tuple)):return [native(w) for w in v]
 return v
def digest(v):return hashlib.sha256(json.dumps(native(v),sort_keys=True,allow_nan=False).encode()).hexdigest()
def unwrap(v):return v() if callable(v) and not hasattr(v,'getFullName') else v

def main():
 assert sys.platform=='linux' and sys.version_info[:2]==(3,10)
 dest=Path(sys.argv[1]);seed=int(sys.argv[2]);version=sys.argv[3]
 os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4])
 import numpy as np
 import torch
 from ASRCAISim1.core import Fighter,IRSTV2,Track2D,nljson
 from ASRCAISim1.plugins.HandyRLUtility.util import map_r
 from src.fight import Fight
 from src.utils import make_match_info
 import SubmissionAgent as module
 torch.set_num_threads(1);repeats=[]
 for repetition in ([int(sys.argv[4])] if len(sys.argv)>4 else range(3)):
  random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
  red=dict(userModelID='ProbeR0',userModuleID='SubmissionAgent',args=json.loads(Path('SubmissionAgent/args.json').read_text()))
  blue=dict(userModelID='ProbeBM',userModuleID='Agents.BenchMark',args=json.loads(Path('Agents/BenchMark/args.json').read_text()))
  config=make_match_info(red,blue,False,'',3.,'common','',False,False,False);config['seed']=seed
  f=Fight(config);f.make_matchInfo();f.set_match();obs,_=f.env.reset()
  fighters=sorted([a() for a in f.env.manager.getAssets(lambda a:isinstance(a,Fighter))],key=lambda a:a.getFullName())
  initial={a.getFullName():dict(pos=native(a.motion.pos()),vel=native(a.motion.vel())) for a in fighters}
  agents=sorted([a() for a in f.env.manager.getAgents() if hasattr(a(),'makeEnemy2DObservation')],key=lambda a:a.getFullName());assert agents
  agent=agents[0];permissions={}
  for method,args in [('getCRSes',()),('getCRS',('__diagnostic_nonexistent__',))]:
   try:getattr(agent.manager,method)(*args);permissions[method]='allowed'
   except RuntimeError as exc:permissions[method]='blocked_for_agent' if 'not allowed for Agent' in str(exc) else 'other_runtime_error'
  assert agent.manager.getRootCRS() is not None and agent.getLocalCRS() is not None
  if version=='1.2.0':assert all(v=='blocked_for_agent' for v in permissions.values())
  fighter=next(a for a in fighters if a.getTeam()=='Red' and 'F1' in a.getFullName());controller=unwrap(fighter.controllers['FlightController'])
  original=fighter.motion.copy();turns=[]
  try:
   for down_deg in [0,20]:
    for yaw_deg in [-90,-30,30,90]:
     fighter.motion=original.copy();controller.setMode('fromDirAndVel')
     forward=np.asarray(fighter.motion.vel(),dtype=float);forward/=np.linalg.norm(forward)
     down=np.asarray(fighter.motion.dirHtoP(np.array([0.,0.,1.]),np.zeros(3),'NED',False));down/=np.linalg.norm(down)
     right=np.cross(down,forward);right/=np.linalg.norm(right)
     yaw,pitch=np.deg2rad([yaw_deg,down_deg]);target=math.cos(pitch)*(math.cos(yaw)*forward+math.sin(yaw)*right)+math.sin(pitch)*down
     cmd=nljson(dict(dstDir=target.tolist(),dstV=float(np.linalg.norm(np.asarray(original.vel())))))
     output=controller.calc(cmd);first=native(output())
     # 単機のnative運動積分だけ。時計/Ruler/交戦を進めた公式対戦ではない。
     for step in range(100):
      controller.commands=nljson(dict(motion=native(controller.calc(cmd)())))
      fighter.calcMotion(.05)
     turns.append(dict(yaw_deg=yaw_deg,down_deg=down_deg,first_control=first,final_pos=native(fighter.motion.pos()),final_vel=native(fighter.motion.vel()),altitude_drop=float(original.getHeight()-fighter.motion.getHeight()),isolated_integration_seconds=5.))
  finally:fighter.motion=original.copy()
  sensors=sorted([a() for a in f.env.manager.getAssets(lambda a:isinstance(a,IRSTV2) and a.getTeam()=='Red')],key=lambda a:a.getFullName());assert sensors
  sensor=sensors[0];sensor.Lref=-1.;sensor.thetaFOR=-1.;sensor.perceive(True)
  raw=native(sensor.observables['track']());assert len(raw)>=2
  tracks=[Track2D(nljson(v)).transformTo(agent.getLocalCRS()) for v in raw]
  vectors=[native(t.dir()) for t in tracks]
  features=[agent.makeEnemy2DObservation(t) for t in tracks]
  observation=copy.deepcopy(obs[agent.getFullName()]);assert 'enemy_2d' in observation
  count=min(len(features),len(observation['enemy_2d']));observation['enemy_2d'][:]=0.;observation['enemy_2d'][:count]=features[:count]
  observation['observation_mask']['enemy_2d'][:]=0;observation['observation_mask']['enemy_2d'][:count]=1
  policy=module.getUserPolicy({});space=f.env.get_observation_space()[agent.getFullName()];action=f.env.get_action_space()[agent.getFullName()]
  model=policy.model_class(space,action,policy.actionDistributionClassGetter(action),policy.model_config)
  model.load_state_dict(torch.load(policy.model_weight,map_location='cpu',weights_only=True),strict=True);model.eval()
  tensor=lambda x:torch.from_numpy(np.array(x)).contiguous().unsqueeze(0) if x is not None else None
  hidden=map_r(model.init_hidden(),tensor)
  outputs=[];permutations=[list(range(count)),list(reversed(range(count))),np.random.default_rng(42).permutation(count).tolist()]
  with torch.no_grad(),policy._static_mask_scope:
   for perm in permutations:
    value=copy.deepcopy(observation);value['enemy_2d'][:count]=observation['enemy_2d'][perm];value['observation_mask']['enemy_2d'][:count]=observation['observation_mask']['enemy_2d'][perm]
    outputs.append(model(map_r(value,tensor),copy.deepcopy(hidden)))
  permutation_checks=[]
  for output in outputs[1:]:
   a,b=outputs[0]['policy'],output['policy'];finite=torch.isfinite(a)
   assert torch.equal(finite,torch.isfinite(b)) and bool(finite.any())
   assert bool(torch.isfinite(a[finite]).all()) and bool(torch.isfinite(b[finite]).all())
   permutation_checks.append(dict(max_finite_logit_delta=float((a[finite]-b[finite]).abs().max()),logits_close=bool(torch.allclose(a[finite],b[finite],atol=1e-5,rtol=1e-5))))
  input_file=dest.with_name(dest.stem+'_input_'+str(repetition)+'.json');input_file.write_text(json.dumps(native(observation),allow_nan=False)+'\n')
  def uuid_key(v):
   value=v['truth']
   return ''.join(f'{x:02x}' for x in value) if isinstance(value,list) else str(value).replace('-','').lower()
  uuids=[uuid_key(v) for v in raw];assert all(uuids)
  repeats.append(dict(repetition=repetition,seed=seed,initial_physics_sha256=digest(initial),initial_physics=initial,coordinate_permissions=permissions,turns=turns,IRST=dict(track_count=len(raw),raw_UUIDs=uuids,UUID_sorted=uuids==sorted(uuids),raw_direction_vectors=vectors,canonical_direction_vectors=sorted(vectors),raw_direction_order_sha256=digest(vectors),canonical_direction_sha256=digest(sorted(vectors)),forced_unlimited_sensor_range_for_isolated_diagnostic=True),R0_permutation=dict(rows=count,permutations=permutations,checks=permutation_checks,input_sha256=digest(observation))))
  f.env.close()
 result=dict(status='native_impact_probe_complete',distribution_version=version,seed=seed,repeats=repeats,cpu_affinity=sorted(os.sched_getaffinity(0)),cpu_models=sorted({line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name')}),performance_samples_added=0,official_matches=0,Agent_package_modified=False,isolated_diagnostics_only=True,NN_tolerance=dict(atol=1e-5,rtol=1e-5),long_horizon_hidden_sensitivity_measured=False)
 dest.write_text(json.dumps(native(result),indent=2,allow_nan=False)+'\n')

if __name__=='__main__':main()
