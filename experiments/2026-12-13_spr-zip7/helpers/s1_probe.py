"""SPR（experiments/2026-12-13_spr-design）用：LCD 探索の s1_probe から、腕の組を LC（提出ZIP）・SPR（候補ZIP＝LCD＋SPR の段）にし、SPR の定数 SPRINT を腕の定数の名前に足したもの。
SPR の判断（decision['spr']）も同じ decision の写しに入る。以下は LCD 探索の s1_probe の説明。
LCD（experiments/2026-12-13_lcd-design）用：LCR 探索の s1_probe から、腕の組を LC（提出ZIP）・LCD（候補ZIP＝LC＋HG＋HR＋上昇の遅れ）にし、
上昇の遅れの定数 RAID_STRIKER_CLIMB_DELAY_S を腕の定数の名前に足したもの（以下は LCR 探索の s1_probe の説明：HR の定数 RAID_STRIKER・RAID_STRIKER_DEADLINE_S、HG の RAID_GUARD）。判断へ値を戻さない外部trace。元deploy/apply/snapshot/control/hookを各1回だけ呼ぶ。
P1/D2・W1・W2・Q1・E2・L1・L2・HG・G2H・HR・PD・RC の判断（decision['p1']・['w1']・['w2']・['q1']・['e1']・['l1']・['l2']・['hg']・['g2']・['hr']・['hr_hold']・['pd']・['rc']）は、
記録した合法入力だけからHostで再計算する（PD・RC は NN の入力と照合、HG の引き金は機体ごとに記録の順で記録した航跡から）。
EVF（どちらの腕も）：control の hook の評価の記録と control 後の dstDir を evf_control.jsonl.xz へ残す（Host は evf_verify で全行を再計算する）。
行動の写しで変わってよい項目（LC は turn・target・射撃閾値、LCD はそれに高度保持の行の pitch）の判定は s1_check に任せる。"""
import functools,hashlib,importlib,json,math
from pathlib import Path
from codec import digest,rng
from stage_io import Stream


def clone(v):return json.loads(json.dumps(v,allow_nan=False))

def snapshot_plain(s):
 t,own,friends,escort,enemies,mws=s
 def aircraft(f):return dict(name=f.name,p=list(f.p),v=list(f.v),ammo=f.ammo)
 return dict(t=t,own=own,friends=[aircraft(f) for f in friends],escort=aircraft(escort),enemies=[[list(p),list(v)] for p,v in enemies],own_mws=mws)


ARM_STRIKERS={'LC':1,'SPR':1}
ARM_FLAGS=('INCOMING_RETARGET','AMMO_RESERVE','DUAL_ENGAGE','SUPPORT_ALTITUDE_HOLD','SUPPORT_AMMO_RESERVE','SUPPORT_CLOSING_DISCIPLINE','GUARD_STATION','GUARD_AFTER_S','ESCORT_RANGE_HOLD','STRIKER_CLOSING_DISCIPLINE','ESCORT_RANGE_BY_ALTITUDE','STRIKER_HOLD_ALTITUDE_M','GUARD_HOLD_ALTITUDE_M','STRIKER_THREAT_DESCENT','EVASION_TOWARD_NOSE','ESCORT_RANGE_M','EVASION_FAST','POST_LAUNCH_DRAG','SHOT_RANGE_CAP','RAID_GUARD','RAID_STRIKER','RAID_STRIKER_DEADLINE_S','RAID_STRIKER_CLIMB_DELAY_S','SPRINT')
_Q1=dict(INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=None,ESCORT_RANGE_HOLD=None,STRIKER_CLOSING_DISCIPLINE=None,ESCORT_RANGE_BY_ALTITUDE=None,STRIKER_HOLD_ALTITUDE_M=None,GUARD_HOLD_ALTITUDE_M=None,STRIKER_THREAT_DESCENT=None,EVASION_TOWARD_NOSE=None,ESCORT_RANGE_M=None,EVASION_FAST=None,POST_LAUNCH_DRAG=None,SHOT_RANGE_CAP=None,RAID_GUARD=None,RAID_STRIKER=None,RAID_STRIKER_DEADLINE_S=None,RAID_STRIKER_CLIMB_DELAY_S=None,SPRINT=None)
_LC=dict(_Q1,GUARD_AFTER_S=630.0,ESCORT_RANGE_HOLD=True,ESCORT_RANGE_M=30000.0,EVASION_FAST=True,POST_LAUNCH_DRAG=True,SHOT_RANGE_CAP=True)
EXPECTED_FLAGS={'LC':_LC,'SPR':dict(_LC,RAID_GUARD=True,RAID_STRIKER=True,RAID_STRIKER_DEADLINE_S=240.0,RAID_STRIKER_CLIMB_DELAY_S=60.0,SPRINT=True)}
EVF_ARMS=('LC','SPR')
CHANGEABLE={'LC':('turn','target','shotThreshold'),'SPR':('turn','target','shotThreshold','pitch')}


class Probe:
 def __init__(self,dest,mode):
  self.mode=mode;self.card=json.loads((Path(dest)/'card.json').read_bytes());self.stream=Stream(Path(dest)/'s1_legal.jsonl.xz',1024**2)
  self.pending={};self.modules={};self.count=0;self.rng_checks=0;self.manager=None
  self.control_stream=Stream(Path(dest)/'evf_control.jsonl.xz',1024**2);self.control_pending={};self.control_rows=0;self.control_calls=0;self.control_rng_checks=0
 def register(self,manager):self.manager=manager
 def install(self,module):
  klass=module.R8ContestPyAgentSample01;previous=klass.deploy;s1=hasattr(module,'_s1_apply_turn');probe=self
  assert s1==(self.card['variant'] in ARM_STRIKERS)
  arm=importlib.import_module(module.__package__+'.s1_arm') if s1 else None
  strikers=arm.STRIKERS if s1 else None
  if s1:assert strikers==ARM_STRIKERS[self.card['variant']]
  flags={k:getattr(arm,k,None) for k in ARM_FLAGS} if s1 else None
  if s1:assert flags==EXPECTED_FLAGS[self.card['variant']],(self.card['variant'],flags)
  evf=hasattr(module,'_s1_control_evasion');assert evf==(self.card['variant'] in EVF_ARMS),(self.card['variant'],evf)
  name=module.__name__;assert name not in self.modules
  self.modules[name]=dict(Agent_source_SHA256=hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest(),S1=s1,strikers=strikers,
    arm_flags=flags,EVF_control_hook=evf,original_deploy_body_retained=True,wrapper_undo_identity=True)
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
  if evf:
   original_hook=module._s1_control_evasion;previous_control=klass.control
   @functools.wraps(original_hook)
   def capture_hook(agent):
    record=probe.control_pending.get(id(agent))
    assert record is not None and 'records' not in record,'EVF hook called outside control or more than once'
    before=digest(rng())
    result=original_hook(agent)
    assert digest(rng())==before,'EVF control hook advanced Python/numpy/torch RNG'
    probe.control_rng_checks+=1
    record['records']=clone(agent._evf_records)
    return result
   module._s1_control_evasion=capture_hook
   @functools.wraps(previous_control)
   def control(agent):
    probe.control_pending[id(agent)]={}
    try:
     result=previous_control(agent)
     record=probe.control_pending[id(agent)];assert 'records' in record,'EVF hook not called in control'
     for rec in record['records']:
      parent=rec.get('parent')
      info=agent.actionInfos[parent] if parent in agent.actionInfos else None
      probe.control_stream.write(dict(kind='evf_control',agent=agent.getFullName(),team=agent.getTeam(),record=rec,
        post_dir=[float(x) for x in info.dstDir] if info is not None else None))   # agent.commands（C++のjson）は読まない：中身がobjectでないと get が TypeError になり試合が止まるため
      probe.control_rows+=1
     probe.control_calls+=1
     return result
    finally:probe.control_pending.pop(id(agent),None)
   klass.control=control
   assert klass.control.__wrapped__ is previous_control and module._s1_control_evasion.__wrapped__ is original_hook
 def close(self,dest):
  control_proof=self.control_stream.close()
  proof=self.stream.close()
  (Path(dest)/'s1_probe_manifest.json').write_text(json.dumps(dict(status='closed',mode=self.mode,records=self.count,RNG_checks=self.rng_checks,
   stream=proof,control_rows=self.control_rows,control_calls=self.control_calls,control_RNG_checks=self.control_rng_checks,control_stream=control_proof,
   modules=self.modules,Agent_Source_bytes_changed=False,extra_NN_calls=0,extra_shot_gate_evaluations=0,external_values_used_for_Agent_decisions=False,
   note_p1='P1/D2, W1, W2, Q1, E2, L1, L2, PD and RC decisions are recomputed on the Host from the recorded legal input only (PD: own missiles cross-checked against the NN input friend_missile; RC: the final target, the NN shot threshold and the recorded tracks, launches cross-checked against the own RNorm in the NN input friend_enemy_relative); no identifiers are recorded',
   note_evf='EVF control rows (both arms LC and SPR): the hook record and the post-control dstDir (agent.commands is not read), checked on the Host by evf_verify against the deploy records of the same match'),indent=2)+'\n')
