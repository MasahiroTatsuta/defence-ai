"""G2（experiments/2026-12-03_g2-design）用：S3探索の s1_probe から、腕の組をG2の4腕（土台S3G・候補G2H、土台L1・候補L1H。どちらの組かはV2の結果で決める）にしたもの。
判断へ値を戻さない外部trace。元deploy/apply/snapshotを各1回だけ呼ぶ。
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


ARM_STRIKERS={'S3G':1,'G2H':1,'L1':1,'L1H':1}
ARM_FLAGS=('INCOMING_RETARGET','AMMO_RESERVE','DUAL_ENGAGE','SUPPORT_ALTITUDE_HOLD','SUPPORT_AMMO_RESERVE','SUPPORT_CLOSING_DISCIPLINE','GUARD_STATION','GUARD_AFTER_S','ESCORT_RANGE_HOLD','STRIKER_CLOSING_DISCIPLINE','ESCORT_RANGE_BY_ALTITUDE','STRIKER_HOLD_ALTITUDE_M','GUARD_HOLD_ALTITUDE_M')
_S3G=dict(INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=0.0,ESCORT_RANGE_HOLD=True,STRIKER_CLOSING_DISCIPLINE=True,ESCORT_RANGE_BY_ALTITUDE=True,STRIKER_HOLD_ALTITUDE_M=12000.0,GUARD_HOLD_ALTITUDE_M=None)
_L1=dict(INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=None,ESCORT_RANGE_HOLD=None,STRIKER_CLOSING_DISCIPLINE=None,ESCORT_RANGE_BY_ALTITUDE=None,STRIKER_HOLD_ALTITUDE_M=None,GUARD_HOLD_ALTITUDE_M=None)
EXPECTED_FLAGS={'S3G':_S3G,'G2H':dict(_S3G,GUARD_HOLD_ALTITUDE_M=12000.0),'L1':_L1,'L1H':dict(_L1,ESCORT_RANGE_HOLD=False,STRIKER_CLOSING_DISCIPLINE=False,ESCORT_RANGE_BY_ALTITUDE=False,GUARD_HOLD_ALTITUDE_M=12000.0)}
CHANGEABLE={'S3G':('turn','target','pitch'),'G2H':('turn','target','pitch'),'L1':('turn','target'),'L1H':('turn','target','pitch')}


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
  if s1:assert flags==EXPECTED_FLAGS[self.card['variant']],(self.card['variant'],flags)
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
