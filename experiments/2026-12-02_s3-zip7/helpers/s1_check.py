"""stdlibで実入力から役割/状態/turnを独立再計算。Actor判断へは接続しない。L2・E1・Q2・S3：target以外はS1aと同じこと（通過阻止の担当支援機と、L2の守り役〈630秒以降〉はturnも、S3の介入中の突破役はpitchも）、
target・pitchの差し替えとL2の守り役のturnは s3_verify.check_match（D2の担当の規則＋W1の弾温存＋W2の支援機の弾温存＋Q1の接近速度の規律＋E1の相手護衛への遠距離射撃の禁止〈S3は高度で上限〉＋Q2の突破役の接近速度の規律＋時刻の条件つきのL1の守り役＋S3の突破役の高度保持、N1の記録が無いこと）で全行再計算。
L2の守り役のturnの機体基準への変換は、P1と同じく記録した基底で独立に確かめる。
全行で、deployが実際に使ったpitch（last_action_obs[1]）が適用した行動のpitch表の値と一致することも確かめる。"""
from collections import Counter,defaultdict
import hashlib,json,lzma,math,sys
from pathlib import Path
from s1_reference import Aircraft,StrikerSwitch
from s3_verify import check_match
ARM_STRIKERS={'S1a':1,'S1b':2,'W1':1,'D2':1,'N1':1,'W2':1,'Q1':1,'L1':1,'L2':1,'E1':1,'Q2':1,'S3':1}
CHANGEABLE={'W1':('target',),'D2':('target',),'N1':('target','pitch'),'W2':('target',),'Q1':('target',),'L1':('target',),'L2':('target',),'E1':('target',),'Q2':('target',),'S3':('target','pitch')}


def angle(x):return math.atan2(math.sin(x),math.cos(x))
def rows(path):
 with lzma.open(path,'rt') as f:
  for line in f:yield json.loads(line)
def decode_action(v):
 if not isinstance(v,dict):return v
 if v['@']=='dict':return {k:decode_action(x) for k,x in v['items']}
 if v['@'] in ('list','tuple'):return [decode_action(x) for x in v['items']]
 raise ValueError('native Policy action expected; opaque tensor action rejected')
def same_except_target(applied,incoming,card):
 if card['variant'] not in CHANGEABLE:return applied==incoming
 return set(applied)==set(incoming) and all(applied[k]==incoming[k] for k in incoming if k not in CHANGEABLE[card['variant']])
def aircraft(v):return Aircraft(v['name'],tuple(v['p']),tuple(v['v']),v['ammo'])
def nearest(table,relative,original):
 errors=[abs(v-relative) for v in table];low=min(errors);tie=[i for i,d in enumerate(errors) if abs(d-low)<=1e-12]
 return original if original in tie else min(tie)


def verify(dest):
 dest=Path(dest);manifest=json.loads((dest/'s1_probe_manifest.json').read_bytes());card=json.loads((dest/'card.json').read_bytes())
 assert not manifest['Agent_Source_bytes_changed'] and manifest['extra_NN_calls']==manifest['extra_shot_gate_evaluations']==0
 stream=dest/'s1_legal.jsonl.xz';h=hashlib.sha256();size=0;count=0
 with lzma.open(stream,'rb') as f:
  for line in f:h.update(line);size+=len(line);count+=1
 assert manifest['records']==manifest['RNG_checks']==count>0
 assert h.hexdigest()==manifest['stream']['uncompressed_sha256'] and size==manifest['stream']['uncompressed_bytes']
 traced_actors={r['agent'] for r in rows(stream)}
 expected=defaultdict(list)
 for row in rows(dest/'calls.jsonl.xz'):
  if row['kind']=='step' and row['agent'] in traced_actors:expected[row['agent']].append(decode_action(row['action'])[0])
 algorithms={};ordinal=Counter();modes=Counter();frames=defaultdict(list);changes=0;largest_pitch_error=0;changes_by_team=Counter();mws_calls=0;striker_mws=0;strike_calls=0;strike_changes=0;largest_body_error=0;largest_last_error=0
 for row in rows(stream):
  actor=row['agent'];assert expected[actor][ordinal[actor]]==row['nn_action'];ordinal[actor]+=1
  s=row['input'];decision=row['decision'];incoming=row['nn_action'];applied=row['applied_action'];original=incoming['turn']
  assert row['fighter']==s['own'] and s['t']>=0
  if card['variant'] in ('R0','S1a','S1b'):assert {k:v for k,v in incoming.items() if k!='turn'}=={k:v for k,v in applied.items() if k!='turn'}
  if row['S1']:
   k=[m['strikers'] for m in manifest['modules'].values() if m['S1']];assert len(set(k))==1 and k[0]==ARM_STRIKERS[card['variant']]
   switch=algorithms.setdefault(actor,StrikerSwitch(k[0]))
   actual=switch.step(s['t'],s['own'],[aircraft(f) for f in s['friends']],aircraft(s['escort']),[(tuple(p),tuple(v)) for p,v in s['enemies']],s['own_mws'])
   for key in ('mode','intervenes'):assert actual[key]==decision[key],(actor,s['t'],key,actual,decision)
   assert (None if actual['strikers'] is None else list(actual['strikers']))==decision['strikers'],(actor,s['t'],actual,decision)
   assert actual['mode'] not in ('R0_INVALID','R0_UNKNOWN_MWS'),(actor,actual)
   if actual['bearing'] is not None:assert abs(angle(actual['bearing']-decision['bearing']))<2e-12
   if actual['intervenes']:
    assert not s['own_mws']
    wanted=[math.cos(actual['bearing'])*a+math.sin(actual['bearing'])*b for a,b in zip(*row['team_basis'])]
    body=math.atan2(sum(a*b for a,b in zip(wanted,row['body_basis'][1])),sum(a*b for a,b in zip(wanted,row['body_basis'][0])));native=decision['body_relative_bearing'];error=abs(angle(body-native));largest_body_error=max(largest_body_error,error)
    assert error<2e-11,('body horizontal conversion',body,native,error)
    assert applied['turn']==nearest(row['turn_table'],native,original)
   elif card['variant'] in ('W1','D2','N1','W2','Q1','L1','L2','E1','Q2','S3') and decision.get('p1',{}).get('applied'):
    # P1/D2：担当の支援機のturnを見越し点の方位へ。S1の突破役と同じ機体基準への変換を、記録した基底で独立に確かめる
    e=decision['p1'];assert not s['own_mws'] and e['nn_turn']==original
    wanted=[math.cos(e['bearing'])*a+math.sin(e['bearing'])*b for a,b in zip(*row['team_basis'])]
    body=math.atan2(sum(a*b for a,b in zip(wanted,row['body_basis'][1])),sum(a*b for a,b in zip(wanted,row['body_basis'][0])));native=e['body_relative_bearing'];error=abs(angle(body-native));largest_body_error=max(largest_body_error,error)
    assert error<2e-11,('engage body horizontal conversion',body,native,error)
    assert applied['turn']==nearest(row['turn_table'],native,original)==e['applied_turn']
    assert {k:v for k,v in incoming.items() if k not in ('turn',)+CHANGEABLE[card['variant']]}=={k:v for k,v in applied.items() if k not in ('turn',)+CHANGEABLE[card['variant']]}
   elif card['variant'] in ('L2','E1','Q2','S3') and decision.get('l1',{}).get('applied'):
    # L2（630秒以降のL1）：守り役のturnを守りの位置の方位へ。P1と同じ機体基準への変換を、記録した基底で独立に確かめる
    e=decision['l1'];assert not s['own_mws'] and e['nn_turn']==original and not decision.get('p1',{}).get('applied')
    wanted=[math.cos(e['bearing'])*a+math.sin(e['bearing'])*b for a,b in zip(*row['team_basis'])]
    body=math.atan2(sum(a*b for a,b in zip(wanted,row['body_basis'][1])),sum(a*b for a,b in zip(wanted,row['body_basis'][0])));native=e['body_relative_bearing'];error=abs(angle(body-native));largest_body_error=max(largest_body_error,error)
    assert error<2e-11,('guard body horizontal conversion',body,native,error)
    assert applied['turn']==nearest(row['turn_table'],native,original)==e['applied_turn']
    assert {k:v for k,v in incoming.items() if k not in ('turn',)+CHANGEABLE[card['variant']]}=={k:v for k,v in applied.items() if k not in ('turn',)+CHANGEABLE[card['variant']]}
   else:assert same_except_target(applied,incoming,card)
   frames[(row['team'],s['t'])].append(decision)
  else:assert card['variant']=='R0' and applied==incoming
  assert row['turn_mask'][applied['turn']]==1
  assert decision['nn_turn']==original and decision['applied_turn']==applied['turn']
  if s['own_mws']:
   mws_calls+=1;striker_mws+=row['S1'] and decision['mode']=='R0_EVADE';assert not decision['intervenes'] and same_except_target(applied,incoming,card)
   x=sum(d[0] for d in row['mws_directions']);y=sum(d[1] for d in row['mws_directions'])
   expected_az=math.atan2(-y,-x)+row['evasion_turn_table'][original]
  else:
   delta=row['turn_table'][applied['turn']];direction=[math.cos(delta)*a+math.sin(delta)*b for a,b in zip(*row['body_basis'])]
   expected_az=math.atan2(direction[1],direction[0])
  error=abs(angle(expected_az-row['last_action_obs'][0]));largest_last_error=max(largest_last_error,error);assert error<5e-7,(error,row['last_action_obs'][0],expected_az)
  assert abs(angle(math.atan2(row['dstDir'][1],row['dstDir'][0])-row['last_action_obs'][0]))<5e-7
  assert row['launch_flag']==bool(any(row['last_action_obs'][4:]))
  # deployが実際に使ったpitch（目標ピッチ角）は、適用した行動のpitch表の値（N1の差し替えが実deployへ届いたこと）
  error=abs(row['last_action_obs'][1]-row['pitch_table'][applied['pitch']]);largest_pitch_error=max(largest_pitch_error,error);assert error<5e-7,('pitch not applied by deploy',error)
  strike_calls+=decision['mode']=='STRIKE';strike_changes+=decision['mode']=='STRIKE' and applied['turn']!=original
  changes+=applied['turn']!=original;changes_by_team[row['team']]+=applied['turn']!=original;modes[decision['mode']]+=1
 limit=ARM_STRIKERS.get(card['variant'],0)
 for key,ds in frames.items():
  assert len({tuple(d['strikers']) for d in ds if d['strikers'] is not None})<=1,('role disagreement',key,ds)
  assert sum(d['intervenes'] for d in ds)<=limit,('more than K overrides',key,ds)
 for actor,n in ordinal.items():assert n==len(expected[actor]),(actor,n,len(expected[actor]))
 assert len(ordinal)==(8 if card['opponent']=='self' else 4)
 # Q1・L2: targetの差し替え（D2の担当2機＋W1の弾温存＋W2の支援機の弾温存＋Q1の接近速度の規律）とL2の守り役のturn（630秒以降だけ）が規則どおりにだけ起き、pitchは変わらないかを全行再計算（l2_verify.check_match）
 p1=check_match(list(rows(stream)),card['variant']) if card['variant'] in ('Q2','S3') else None
 return dict(status='passed',rules=p1,records=count,actors=len(ordinal),team_frames=len(frames),mode_counts=dict(modes),actual_turn_changes=changes,actual_turn_changes_by_team=dict(changes_by_team),
  self_MWS_calls=mws_calls,striker_self_MWS_calls=striker_mws,STRIKE_calls=strike_calls,STRIKE_turn_changes=strike_changes,role_disagreement_frames=0,over_K_override_frames=0,
  max_body_conversion_error=largest_body_error,max_actual_last_action_error=largest_last_error,max_pitch_applied_error=largest_pitch_error,
  pure_reference_replay=True,NN_action_join_exact=True,only_turn_copy=card['variant'] not in CHANGEABLE,self_MWS_priority=True,full_trace_SHA256=hashlib.sha256(stream.read_bytes()).hexdigest(),performance_samples_added=0)

if __name__=='__main__':
 dest=Path(sys.argv[1]);(dest/'s1_check.json').write_text(json.dumps(verify(dest),indent=2)+'\n')
