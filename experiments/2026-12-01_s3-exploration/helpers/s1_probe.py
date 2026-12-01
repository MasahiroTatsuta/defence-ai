"""判断へ値を戻さない外部trace。元deploy/apply/snapshotを各1回だけ呼ぶ。
D2・N1・W2・Q1・L1・L2：腕の定数を記録する。P1/D2・W1・N1・W2・Q1・L1・L2の判断（decision['p1']・['w1']・['n1']・['w2']・['q1']・['l1']・['l2']）は記録した合法入力だけからHostで再計算するので、追加の照合用の記録はない。
行動の写しで変わってよい項目の判定は s1_check（verify_reference）に任せる。"""
import functools,hashlib,importlib,json,math
from pathlib import Path
from codec import digest,rng
from stage_io import Stream


def clone(v):return json.loads(json.dumps(v,allow_nan=False))

def snapshot_plain(s):
 t,own,friends,escort,enemies,mws=s
 def aircraft(f):return dict(name=f.name,p=list(f.p),v=list(f.v),ammo=f.ammo)
 return dict(t=t,own=own,friends=[aircraft(f) for f in friends],escort=aircraft(escort),enemies=[[list(p),list(v)] for p,v in enemies],own_mws=mws)


ARM_STRIKERS={'S1a':1,'S1b':2,'W1':1,'D2':1,'N1':1,'W2':1,'Q1':1,'L1':1,'L2':1,'E1':1,'Q2':1,'S3':1}
ARM_FLAGS=('INCOMING_RETARGET','AMMO_RESERVE','DUAL_ENGAGE','SUPPORT_ALTITUDE_HOLD','SUPPORT_AMMO_RESERVE','SUPPORT_CLOSING_DISCIPLINE','GUARD_STATION','GUARD_AFTER_S','ESCORT_RANGE_HOLD','STRIKER_CLOSING_DISCIPLINE','ESCORT_RANGE_BY_ALTITUDE','STRIKER_HOLD_ALTITUDE_M')
CHANGEABLE={'W1':('turn','target'),'D2':('turn','target'),'N1':('turn','target','pitch'),'W2':('turn','target'),'Q1':('turn','target'),'L1':('turn','target'),'L2':('turn','target'),'E1':('turn','target'),'Q2':('turn','target'),'S3':('turn','target','pitch')}


class Probe:
 def __init__(self,dest,mode):
  self.mode=mode;self.card=json.loads((Path(dest)/'card.json').read_bytes());self.stream=Stream(Path(dest)/'s1_legal.jsonl.xz',1024**2)
  self.pending={};self.modules={};self.count=0;self.rng_checks=0;self.manager=None
 def register(self,manager):self.manager=manager
 def install(self,module):
  klass=module.R8ContestPyAgentSample01;previous=klass.deploy;s1=hasattr(module,'_s1_apply_turn');probe=self
  assert s1==(self.card['variant'] in ARM_STRIKERS)
  arm=importlib.import_module(module.__package__+'.s1_arm') if s1 else None
  strikers=arm.STRIKERS if s1 else None
  if s1:assert strikers==ARM_STRIKERS[self.card['variant']]
  flags={k:getattr(arm,k,None) for k in ARM_FLAGS} if s1 else None
  if s1:assert flags['INCOMING_RETARGET'] is True and flags['AMMO_RESERVE'] is True and flags['DUAL_ENGAGE'] is True and flags['SUPPORT_ALTITUDE_HOLD'] is not True and flags['SUPPORT_AMMO_RESERVE'] is True and flags['SUPPORT_CLOSING_DISCIPLINE'] is True and flags['GUARD_STATION'] is True and flags['GUARD_AFTER_S']==630.0 and flags['ESCORT_RANGE_HOLD'] is True and flags['STRIKER_CLOSING_DISCIPLINE'] is True and (flags['ESCORT_RANGE_BY_ALTITUDE'] is True)==(flags['STRIKER_HOLD_ALTITUDE_M']==12000.0)==(self.card['variant']=='S3') and self.card['variant'] in ('Q2','S3')
  name=module.__name__;assert name not in self.modules
  self.modules[name]=dict(Agent_source_SHA256=hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest(),S1=s1,strikers=strikers,
    arm_flags=flags,original_deploy_body_retained=True,wrapper_undo_identity=True)
  if s1:
   adapter=importlib.import_module(module.__package__+'.s1_adapter');original_snapshot=adapter._snapshot;original_apply=module._s1_apply_turn
   @functools.wraps(original_snapshot)
   def capture_snapshot(agent,*args,**kwargs):
    result=original_snapshot(agent,*args,**kwargs);record=probe.pending[id(agent)]
    assert 'input' not in record,'snapshot evaluated more than once'
    record['input']=snapshot_plain(result)
    return result
   adapter._snapshot=capture_snapshot
   @functools.wraps(original_apply)
   def capture_apply(agent,pidx,own,motion,obs,mws,action):
    record=probe.pending[id(agent)];before=clone(action)
    result=original_apply(agent,pidx,own,motion,obs,mws,action)
    assert action==before and set(before)==set(result)
    if probe.card['variant'] in ('S1a','S1b'):assert {k:v for k,v in before.items() if k!='turn'}=={k:v for k,v in result.items() if k!='turn'}
    if probe.card['variant'] in CHANGEABLE:keep=CHANGEABLE[probe.card['variant']];assert {k:v for k,v in before.items() if k not in keep}=={k:v for k,v in result.items() if k not in keep}
    assert 'decision' not in record,'apply evaluated more than once'
    decision=clone(agent._s1_last_decision)
    record.update(applied_action=clone(result),decision=decision)
    return result
   module._s1_apply_turn=capture_apply
  @functools.wraps(previous)
  def deploy(agent,actions):
   assert len(agent.parents)==len(actions)==1
   before_rng=digest(rng());incoming=clone(actions);record=dict(kind='deploy',module=name,agent=agent.getFullName(),team=agent.getTeam(),S1=s1,nn_action=incoming[0])
   probe.pending[id(agent)]=record
   try:
    result=previous(agent,actions)
    assert actions==incoming
    parent=next(iter(agent.parents.values()));own=parent.getFullName()
    if not parent.isAlive():return result
    motion=agent.ourMotion[0];obs=agent.ourObservables[0];mws=agent.mws[0]
    if not s1:
     # Baseline gets a read-only legal snapshot after its unchanged deployment.
     from S1Code.s1_adapter import _snapshot
     record['input']=snapshot_plain(_snapshot(agent,own,obs,mws))
     record['applied_action']=incoming[0];record['decision']=dict(mode='R0_BASELINE',strikers=None,intervenes=False,nn_turn=incoming[0]['turn'],applied_turn=incoming[0]['turn'])
    assert 'input' in record and 'decision' in record
    info=agent.actionInfos[own]
    record.update(fighter=own,turn_table=[float(x) for x in agent.turnTable],evasion_turn_table=[float(x) for x in agent.evasion_turnTable],pitch_table=[float(x) for x in agent.pitchTable],
      body_yaw=float(motion.getAZ()),team_yaw=float(agent.teamOrigin.getAZ()),
      body_basis=[[float(x) for x in motion.dirHtoP(v,[0.,0.,0.],'FSD',False)] for v in ([1.,0.,0.],[0.,1.,0.])],
      team_basis=[[float(x) for x in agent.teamOrigin.relBtoP(v)] for v in ([1.,0.,0.],[0.,1.,0.])],mws_directions=[[float(x) for x in track.dir()] for track in mws],
      turn_mask=[int(x) for x in agent.action_mask[0]['turn']] if agent.use_action_mask else [1]*len(agent.turnTable),
      last_action_obs=[float(x) for x in agent.last_action_obs[own]],dstDir=[float(x) for x in info.dstDir],launch_flag=bool(info.launchFlag))
    assert digest(rng())==before_rng,'S1 deploy or external observer advanced Python/numpy/torch RNG'
    probe.rng_checks+=1;probe.stream.write(record);probe.count+=1
    return result
   finally:probe.pending.pop(id(agent),None)
  klass.deploy=deploy
  assert klass.deploy.__wrapped__ is previous and previous.__code__ is klass.deploy.__wrapped__.__code__
 def close(self,dest):
  proof=self.stream.close()
  (Path(dest)/'s1_probe_manifest.json').write_text(json.dumps(dict(status='closed',mode=self.mode,records=self.count,RNG_checks=self.rng_checks,
   stream=proof,modules=self.modules,Agent_Source_bytes_changed=False,extra_NN_calls=0,extra_shot_gate_evaluations=0,external_values_used_for_Agent_decisions=False,
   note_p1='P1/D2, W1, N1, W2, Q1, E1, Q2, L1, L2 and S3 decisions are recomputed on the Host from the recorded legal input only; no identifiers are recorded'),indent=2)+'\n')
