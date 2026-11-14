"""stdlibで実入力から役割/状態/turnを独立再計算。Actor判断へは接続しない。"""
from collections import Counter,defaultdict
import hashlib,json,lzma,math,sys
from pathlib import Path
from g1_reference import Aircraft,MissionSwitch


def angle(x):return math.atan2(math.sin(x),math.cos(x))
def rows(path):
 with lzma.open(path,'rt') as f:
  for line in f:yield json.loads(line)
def decode_action(v):
 if not isinstance(v,dict):return v
 if v['@']=='dict':return {k:decode_action(x) for k,x in v['items']}
 if v['@'] in ('list','tuple'):return [decode_action(x) for x in v['items']]
 raise ValueError('native Policy action expected; opaque tensor action rejected')
def aircraft(v):return Aircraft(v['name'],tuple(v['p']),tuple(v['v']),v['ammo'])
def nearest(table,relative,original):
 errors=[abs(v-relative) for v in table];low=min(errors);tie=[i for i,d in enumerate(errors) if abs(d-low)<=1e-12]
 return original if original in tie else min(tie)


def verify(dest):
 dest=Path(dest);manifest=json.loads((dest/'g1_probe_manifest.json').read_bytes());card=json.loads((dest/'card.json').read_bytes())
 assert not manifest['Agent_Source_bytes_changed'] and manifest['extra_NN_calls']==manifest['extra_shot_gate_evaluations']==0
 stream=dest/'g1_legal.jsonl.xz';h=hashlib.sha256();size=0;count=0
 with lzma.open(stream,'rb') as f:
  for line in f:h.update(line);size+=len(line);count+=1
 assert manifest['records']==manifest['RNG_checks']==count>0
 assert h.hexdigest()==manifest['stream']['uncompressed_sha256'] and size==manifest['stream']['uncompressed_bytes']
 traced_actors={r['agent'] for r in rows(stream)}
 expected=defaultdict(list)
 for row in rows(dest/'calls.jsonl.xz'):
  if row['kind']=='step' and row['agent'] in traced_actors:expected[row['agent']].append(decode_action(row['action'])[0])
 algorithms={};ordinal=Counter();modes=Counter();frames=defaultdict(list);changes=0;changes_by_team=Counter();mws_calls=0;guard_mws=0;largest_body_error=0;largest_last_error=0
 for row in rows(stream):
  actor=row['agent'];assert expected[actor][ordinal[actor]]==row['nn_action'];ordinal[actor]+=1
  s=row['input'];decision=row['decision'];incoming=row['nn_action'];applied=row['applied_action'];original=incoming['turn']
  assert row['fighter']==s['own'] and s['t']>=0
  assert {k:v for k,v in incoming.items() if k!='turn'}=={k:v for k,v in applied.items() if k!='turn'}
  if row['G1']:
   switch=algorithms.setdefault(actor,MissionSwitch())
   actual=switch.step(s['t'],s['own'],[aircraft(f) for f in s['friends']],aircraft(s['escort']),[(tuple(p),tuple(v)) for p,v in s['enemies']],s['own_mws'])
   for k in ('mode','guard','intervenes'):assert actual[k]==decision[k],(actor,s['t'],k,actual,decision)
   assert actual['mode'] not in ('R0_INVALID','R0_UNKNOWN_MWS'),(actor,actual)
   if actual['bearing'] is not None:assert abs(angle(actual['bearing']-decision['bearing']))<2e-12
   if actual['intervenes']:
    assert not s['own_mws']
    wanted=[math.cos(actual['bearing'])*a+math.sin(actual['bearing'])*b for a,b in zip(*row['team_basis'])]
    body=math.atan2(sum(a*b for a,b in zip(wanted,row['body_basis'][1])),sum(a*b for a,b in zip(wanted,row['body_basis'][0])));native=decision['body_relative_bearing'];error=abs(angle(body-native));largest_body_error=max(largest_body_error,error)
    assert error<2e-11,('body horizontal conversion',body,native,error)
    assert applied['turn']==nearest(row['turn_table'],native,original)
   else:assert applied==incoming
   frames[(row['team'],s['t'])].append(decision)
  else:assert card['variant']=='R0' and applied==incoming
  assert row['turn_mask'][applied['turn']]==1
  assert decision['nn_turn']==original and decision['applied_turn']==applied['turn']
  if s['own_mws']:
   mws_calls+=1;guard_mws+=row['G1'] and decision['mode']=='R0_EVADE';assert not decision['intervenes'] and applied==incoming
   x=sum(d[0] for d in row['mws_directions']);y=sum(d[1] for d in row['mws_directions'])
   expected_az=math.atan2(-y,-x)+row['evasion_turn_table'][original]
  else:
   delta=row['turn_table'][applied['turn']];direction=[math.cos(delta)*a+math.sin(delta)*b for a,b in zip(*row['body_basis'])]
   expected_az=math.atan2(direction[1],direction[0])
  error=abs(angle(expected_az-row['last_action_obs'][0]));largest_last_error=max(largest_last_error,error);assert error<5e-7,(error,row['last_action_obs'][0],expected_az)
  assert abs(angle(math.atan2(row['dstDir'][1],row['dstDir'][0])-row['last_action_obs'][0]))<5e-7
  assert row['launch_flag']==bool(any(row['last_action_obs'][4:]))
  changes+=applied['turn']!=original;changes_by_team[row['team']]+=applied['turn']!=original;modes[decision['mode']]+=1
 for key,ds in frames.items():
  assert len({d['guard'] for d in ds})==1,('role disagreement',key,ds)
  assert sum(d['intervenes'] for d in ds)<=1,('multiple overrides',key,ds)
 for actor,n in ordinal.items():assert n==len(expected[actor]),(actor,n,len(expected[actor]))
 assert len(ordinal)==(8 if card['opponent']=='self' else 4)
 return dict(status='passed',records=count,actors=len(ordinal),team_frames=len(frames),mode_counts=dict(modes),actual_turn_changes=changes,actual_turn_changes_by_team=dict(changes_by_team),
  self_MWS_calls=mws_calls,guard_self_MWS_calls=guard_mws,role_disagreement_frames=0,multiple_override_frames=0,
  max_body_conversion_error=largest_body_error,max_actual_last_action_error=largest_last_error,
  pure_reference_replay=True,NN_action_join_exact=True,only_turn_copy=True,self_MWS_priority=True,full_trace_SHA256=hashlib.sha256(stream.read_bytes()).hexdigest(),performance_samples_added=0)

if __name__=='__main__':
 dest=Path(sys.argv[1]);(dest/'g1_check.json').write_text(json.dumps(verify(dest),indent=2)+'\n')
