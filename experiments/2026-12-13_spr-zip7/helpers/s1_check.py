"""SPR（experiments/2026-12-13_spr-design）用：LCD 探索の s1_check から、腕の組を LC（提出ZIP）・SPR（候補ZIP＝LCD＋SPR の段）にし、SPR の腕の各行は
spr_verify.SprCheck が記録 decision['spr'] を全行で再計算して確かめたうえで SPR を元へ戻した写し（LCD の行と同じ形）を、以下の LCD の検査（turn の変換・lcd_verify・EVF）に通すもの。
deploy が実際に使った方位・pitch（last_action_obs）・turn の mask は、戻す前の行動（SPR の後の実際の行動）で確かめる。以下は LCD 探索の s1_check の説明。
LCD（experiments/2026-12-13_lcd-design）用：LCR 探索の s1_check から、腕の組を LC（提出ZIP）・LCD（候補ZIP＝LC＋HG＋HR＋上昇の遅れ）にし、
LCD の deploy の行を lcd_verify（lcr_verify の HR(a) の段に上昇の遅れ〈引き金＋60秒より前は 'climb delay' で pitch を変えない〉を足したもの）で検査するもの。以下は LCR 探索の s1_check の説明。
- LC の deploy の行：lc_verify.check_match(·,('E2','EVF','PD','RC'),NNの自機の RNorm,NNの friend_missile)（RC → PD → E2 → L2。hg・g2・hr・hr_hold の記録が無いこと）。
- LCD の deploy の行：lcd_verify.check_match(·,NNの自機の RNorm,NNの friend_missile)（RC → PD → HR → E2 → HG → L2。HR は gate・高い機体の相手護衛の距離の上限・
  突破役の高度保持〈hr_hold〉を照合してから LCH の形へ戻し、HG は機体ごとの引き金の再計算、働いている行の守り役の高度保持〈g2〉と630秒より前の L1 を照合してから戻す）。
  NN の入力は calls.jsonl.xz の同じ機体の同じ順番の step の行から読む。
- どちらの腕も control の行：evf_verify.check_match(deploy の行, control の行, toward_nose=False)。外部traceの行数・SHAも照合する。
stdlibで実入力から役割/状態/turnを独立再計算。Actor判断へは接続しない。突破役・D2の担当の支援機・守り役（630秒より前の HG の行を含む）・PD のturnの機体基準への変換は、
記録した基底で独立に確かめる。自機MWSの行では、deployが実際に向けた方位（last_action_obs[0]）が「誘導弾を背にする方位＋evasion_turnTable[適用した turn]」と一致することを確かめる
（どちらの腕も、自機MWSの行では target・射撃閾値以外を変えない。PD・HG・HR の高度保持は自機MWSの行では当たらない）。
全行で、deployが実際に使ったpitch（last_action_obs[1]）が適用した行動のpitch表の値と一致することも確かめる（HG・HR の高度保持の pitch が deploy へ届いたこと）。"""
from collections import Counter,defaultdict
import hashlib,json,lzma,math,sys
from pathlib import Path
from s1_reference import Aircraft,StrikerSwitch
import l2_verify,rc_verify,pd_verify,evf_verify,lc_verify,lcd_verify,spr_verify
ARM_STRIKERS={'LC':1,'SPR':1}
CHANGEABLE={'LC':('target','shotThreshold'),'SPR':('target','shotThreshold','pitch')}
FACTORS=('E2','EVF','PD','RC')
EVF_TOWARD_NOSE={'LC':False,'SPR':False}
L2_SWITCH_S=630.0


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


def evf_rows(dest,manifest,legal,variant):
 """EVF の control の行（evf_control.jsonl.xz）：外部traceの行数・SHAを照合し、候補（LC）は evf_verify で全行を再計算する。
 土台（L2）は行が0。戻り値は (evf_ を頭に付けた整数の集計〈土台は evf_rows=0 だけ〉, 実数の最大値〈土台は空〉)。
 実数の最大値（再計算とのずれ・回した角度）は macOS/Linux の三角関数の丸めで Host と Kaggle がわずかに違いうるので、rules（完全一致で照合）に入れず別に返す。"""
 stream=Path(dest)/'evf_control.jsonl.xz';h=hashlib.sha256();size=0;count=0
 with lzma.open(stream,'rb') as f:
  for line in f:h.update(line);size+=len(line);count+=1
 proof=manifest['control_stream']
 assert manifest['control_rows']==count==proof['rows'] and h.hexdigest()==proof['uncompressed_sha256'] and size==proof['uncompressed_bytes']
 if variant not in EVF_TOWARD_NOSE:
  assert count==0 and manifest['control_calls']==0 and manifest['control_RNG_checks']==0,('control rows in a base arm',variant,count)
  return dict(evf_rows=0),{}
 assert manifest['control_calls']>0 and manifest['control_RNG_checks']==manifest['control_calls']
 c=evf_verify.check_match([r for r in legal if r.get('kind')=='deploy'],list(rows(stream)),EVF_TOWARD_NOSE[variant])
 assert c['rows']==count
 floats={k:c.pop(k) for k in ('max_dev','max_deploy_dev','max_turn_change_deg')}
 return {'evf_'+k:v for k,v in c.items()},{'evf_'+k:v for k,v in floats.items()}


def verify(dest):
 dest=Path(dest);manifest=json.loads((dest/'s1_probe_manifest.json').read_bytes());card=json.loads((dest/'card.json').read_bytes())
 assert not manifest['Agent_Source_bytes_changed'] and manifest['extra_NN_calls']==manifest['extra_shot_gate_evaluations']==0
 stream=dest/'s1_legal.jsonl.xz';h=hashlib.sha256();size=0;count=0
 with lzma.open(stream,'rb') as f:
  for line in f:h.update(line);size+=len(line);count+=1
 assert manifest['records']==manifest['RNG_checks']==count>0
 assert h.hexdigest()==manifest['stream']['uncompressed_sha256'] and size==manifest['stream']['uncompressed_bytes']
 traced_actors={r['agent'] for r in rows(stream)}
 expected=defaultdict(list);nn_inputs=defaultdict(list)
 for row in rows(dest/'calls.jsonl.xz'):
  if row['kind']=='step' and row['agent'] in traced_actors:
   expected[row['agent']].append(decode_action(row['action'])[0])
   if card['variant'] in ('LC','SPR'):nn_inputs[row['agent']].append((rc_verify.nn_own_rnorms(row['input']),pd_verify.nn_friend_missiles(row['input'])))   # RC・PD の照合に使う NN の入力（自機の RNorm・friend_missile、同じ順番）
 algorithms={};ordinal=Counter();modes=Counter();frames=defaultdict(list);changes=0;largest_pitch_error=0;changes_by_team=Counter();mws_calls=0;striker_mws=0;strike_calls=0;strike_changes=0;largest_body_error=0;largest_last_error=0
 sprc=spr_verify.SprCheck() if card['variant']=='SPR' else None;legal=[]
 for row in rows(stream):
  real=row['applied_action']   # 実際の行動（SPR の腕では SPR の後）：last_action_obs・turn の mask はこれで確かめる
  if sprc is not None:row=sprc.row(row)   # SPR の記録を全行再計算で確かめ、SPR を元へ戻した写し（LCD の行と同じ形）
  else:assert 'spr' not in row['decision'],'spr record in the LC arm'
  legal.append(row)
  actor=row['agent'];assert expected[actor][ordinal[actor]]==row['nn_action'];ordinal[actor]+=1
  s=row['input'];decision=row['decision'];incoming=row['nn_action'];applied=row['applied_action'];original=incoming['turn']
  assert row['fighter']==s['own'] and s['t']>=0
  assert card['variant'] in ARM_STRIKERS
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
   elif card['variant'] in ARM_STRIKERS and decision.get('p1',{}).get('applied'):
    # P1/D2：担当の支援機のturnを見越し点の方位へ。S1の突破役と同じ機体基準への変換を、記録した基底で独立に確かめる
    e=decision['p1'];assert not s['own_mws'] and e['nn_turn']==original
    wanted=[math.cos(e['bearing'])*a+math.sin(e['bearing'])*b for a,b in zip(*row['team_basis'])]
    body=math.atan2(sum(a*b for a,b in zip(wanted,row['body_basis'][1])),sum(a*b for a,b in zip(wanted,row['body_basis'][0])));native=e['body_relative_bearing'];error=abs(angle(body-native));largest_body_error=max(largest_body_error,error)
    assert error<2e-11,('engage body horizontal conversion',body,native,error)
    assert applied['turn']==nearest(row['turn_table'],native,original)==e['applied_turn']
    assert {k:v for k,v in incoming.items() if k not in ('turn',)+CHANGEABLE[card['variant']]}=={k:v for k,v in applied.items() if k not in ('turn',)+CHANGEABLE[card['variant']]}
   elif card['variant'] in ARM_STRIKERS and decision.get('l1',{}).get('applied'):
    # L2（630秒以降）・G2H・T1・L1H（開始から）：守り役のturnを守りの位置の方位へ。P1と同じ機体基準への変換を、記録した基底で独立に確かめる
    e=decision['l1'];assert not s['own_mws'] and e['nn_turn']==original and not decision.get('p1',{}).get('applied')
    wanted=[math.cos(e['bearing'])*a+math.sin(e['bearing'])*b for a,b in zip(*row['team_basis'])]
    body=math.atan2(sum(a*b for a,b in zip(wanted,row['body_basis'][1])),sum(a*b for a,b in zip(wanted,row['body_basis'][0])));native=e['body_relative_bearing'];error=abs(angle(body-native));largest_body_error=max(largest_body_error,error)
    assert error<2e-11,('guard body horizontal conversion',body,native,error)
    assert applied['turn']==nearest(row['turn_table'],native,original)==e['applied_turn']
    assert {k:v for k,v in incoming.items() if k not in ('turn',)+CHANGEABLE[card['variant']]}=={k:v for k,v in applied.items() if k not in ('turn',)+CHANGEABLE[card['variant']]}
   elif card['variant'] in ('LC','SPR') and decision.get('pd',{}).get('applied'):
    # PD：撃った支援機のturnを推定目標の真後ろの方位へ。P1・守り役と同じ機体基準への変換を、記録した基底で独立に確かめる
    e=decision['pd'];assert not s['own_mws'] and e['nn_turn']==original
    assert not decision.get('p1',{}).get('applied') and not decision.get('l1',{}).get('applied')
    wanted=[math.cos(e['bearing'])*a+math.sin(e['bearing'])*b for a,b in zip(*row['team_basis'])]
    body=math.atan2(sum(a*b for a,b in zip(wanted,row['body_basis'][1])),sum(a*b for a,b in zip(wanted,row['body_basis'][0])));native=e['body_relative_bearing'];error=abs(angle(body-native));largest_body_error=max(largest_body_error,error)
    assert error<2e-11,('drag body horizontal conversion',body,native,error)
    assert applied['turn']==nearest(row['turn_table'],native,original)==e['applied_turn']
    assert {k:v for k,v in incoming.items() if k not in ('turn',)+CHANGEABLE[card['variant']]}=={k:v for k,v in applied.items() if k not in ('turn',)+CHANGEABLE[card['variant']]}
   else:assert same_except_target(applied,incoming,card),('action changed (other than target) on a row without an applied turn rule',actor,s['t'])
   frames[(row['team'],s['t'])].append(decision)
  else:raise AssertionError('V3 arms all carry S1')
  assert row['turn_mask'][applied['turn']]==1 and row['turn_mask'][real['turn']]==1
  assert decision['nn_turn']==original and decision['applied_turn']==applied['turn']
  if s['own_mws']:
   mws_calls+=1;striker_mws+=row['S1'] and decision['mode']=='R0_EVADE';assert not decision['intervenes']
   assert same_except_target(applied,incoming,card)
   x=sum(d[0] for d in row['mws_directions']);y=sum(d[1] for d in row['mws_directions'])
   assert real['turn']==applied['turn'];expected_az=math.atan2(-y,-x)+row['evasion_turn_table'][real['turn']]
  else:
   delta=row['turn_table'][real['turn']];direction=[math.cos(delta)*a+math.sin(delta)*b for a,b in zip(*row['body_basis'])]
   expected_az=math.atan2(direction[1],direction[0])
  error=abs(angle(expected_az-row['last_action_obs'][0]));largest_last_error=max(largest_last_error,error);assert error<5e-7,(error,row['last_action_obs'][0],expected_az)
  assert abs(angle(math.atan2(row['dstDir'][1],row['dstDir'][0])-row['last_action_obs'][0]))<5e-7
  assert row['launch_flag']==bool(any(row['last_action_obs'][4:]))
  # deployが実際に使ったpitch（目標ピッチ角）は、適用した行動のpitch表の値（N1の差し替えが実deployへ届いたこと）
  error=abs(row['last_action_obs'][1]-row['pitch_table'][real['pitch']]);largest_pitch_error=max(largest_pitch_error,error);assert error<5e-7,('pitch not applied by deploy',error)
  strike_calls+=decision['mode']=='STRIKE';strike_changes+=decision['mode']=='STRIKE' and applied['turn']!=original
  changes+=applied['turn']!=original;changes_by_team[row['team']]+=applied['turn']!=original;modes[decision['mode']]+=1
 limit=ARM_STRIKERS.get(card['variant'],0)
 for key,ds in frames.items():
  assert len({tuple(d['strikers']) for d in ds if d['strikers'] is not None})<=1,('role disagreement',key,ds)
  assert sum(d['intervenes'] for d in ds)<=limit,('more than K overrides',key,ds)
 for actor,n in ordinal.items():assert n==len(expected[actor]),(actor,n,len(expected[actor]))
 assert len(ordinal)==(8 if card['opponent']=='self' else 4)
 # 規則の全行再計算：腕ごとの検査器へ（docstring）。どちらの腕にも s3・t1・ev1 の記録が無いこと、LC には hg・g2・hr・hr_hold の記録も無いこと（4因子・HG・HR の記録の有無は lc_verify・lcd_verify が確かめる）
 v=card['variant'];assert len(legal)==count
 assert all(r['decision'].get('s3') is None and not any(k in r['decision'] for k in ('t1','ev1')) for r in legal),'S3/T1/EV1 record in the LC/LCD arm'
 seen=Counter();rn=[];pdm=[]
 for r in legal:x,y=nn_inputs[r['agent']][seen[r['agent']]];rn.append(x);pdm.append(y);seen[r['agent']]+=1
 if v=='LC':
  assert all(not any(k in r['decision'] for k in ('hg','hr','hr_hold')) and r['decision'].get('g2') is None for r in legal),'hg/g2/hr record in the LC arm'
  p1=lc_verify.check_match(legal,FACTORS,rn,pdm)
 elif v=='SPR':
  p1=dict(lcd_verify.check_match(legal,rn,pdm),**sprc.counts())   # SPR を戻した行は LCD の行：LCD の全行再計算（RC → PD → HR → E2 → HG → L2）に通す
 else:raise AssertionError('SPR screen arms are LC and SPR')
 evf_counts,evf_floats=evf_rows(dest,manifest,legal,v);p1=dict(p1,**evf_counts)
 return dict(status='passed',rules=p1,**evf_floats,records=count,actors=len(ordinal),team_frames=len(frames),mode_counts=dict(modes),actual_turn_changes=changes,actual_turn_changes_by_team=dict(changes_by_team),
  self_MWS_calls=mws_calls,striker_self_MWS_calls=striker_mws,STRIKE_calls=strike_calls,STRIKE_turn_changes=strike_changes,role_disagreement_frames=0,over_K_override_frames=0,
  max_body_conversion_error=largest_body_error,max_actual_last_action_error=largest_last_error,max_pitch_applied_error=largest_pitch_error,
  pure_reference_replay=True,NN_action_join_exact=True,only_turn_copy=card['variant'] not in CHANGEABLE,self_MWS_priority=True,full_trace_SHA256=hashlib.sha256(stream.read_bytes()).hexdigest(),performance_samples_added=0)

if __name__=='__main__':
 dest=Path(sys.argv[1]);(dest/'s1_check.json').write_text(json.dumps(verify(dest),indent=2)+'\n')
