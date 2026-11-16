"""S2 native18の合否と前提の確認（design.md 3-2、初回POST前に固定）。全18戦の受理後に実行する。
1・2は各試合の全回収・Host独立検査（verify.py → accepted/）の合格で満たす。ここでは3・4・5を記録から計算する。
- 3 高度：高度の腕ごとに4戦を合わせ、t>=120秒、その試合の突破役に最初の自機MWSが出る前の介入時刻。中央値>=目標高度−1000m。時刻が20未満なら未決定（ユーザーへ報告）。
- 4 前提：(i) S2a・S2b・S2cの12戦で、高度7000m以上からの対護衛発射>=5回かつ距離の中央値>=50km、または
        (ii) 対B26で、ある目標高度（12000m＝S2a+S2b、9000m＝S2c）について、赤・青の両方で
             突破役の巡航速度（目標高度±1000m・|上下速度|<15m/s・180<=t<=300秒の中央値）が、
             同じ色の基準S1aの突破役（高度3000m未満・同条件の中央値）の1.10倍以上。
  どちらも不成立なら探索はS2dだけ（design.md 3-3 末尾）。
距離は水平距離。発射は記録のlaunch_flag（その時刻の発射指令）で、標的は適用した行動のtarget。"""
import json,lzma,math,statistics as st,sys
from pathlib import Path
from common import HERE,read,save
sys.path.insert(0,str(HERE/'helpers'))
from s1_reference import is_escort_track
HOLD={'S2a':12000.,'S2b':12000.,'S2c':9000.}
SPEED_RATIO=1.10;RANGE_MIN_M=50000.;RANGE_MIN_N=5;HIGH_M=7000.;MIN_FRAMES=20


def rows(path):
 with lzma.open(path,'rt') as f:
  for line in f:yield json.loads(line)


def match_summary(card,path):
 out=dict(card=card,alt_frames=[],launches=[],cruise=[],low_cruise=[]);mws_t=None;data=list(rows(path))
 for r in data:
  s=r['input'];d=r['decision']
  if d.get('strikers') and s['own']==d['strikers'][0] and s['own_mws'] and mws_t is None:mws_t=s['t']
 for r in data:
  s=r['input'];d=r['decision'];t=s['t'];me=next(f for f in s['friends'] if f['name']==s['own'])
  alt=-me['p'][2];speed=math.hypot(me['v'][0],me['v'][1]);vz=-me['v'][2];striker=bool(d.get('strikers')) and s['own']==d['strikers'][0]
  if d['intervenes'] and t>=120 and (mws_t is None or t<mws_t):out['alt_frames'].append(alt)
  if striker and abs(vz)<15 and 180<=t<=300:
   if card['variant'] in HOLD and abs(alt-HOLD[card['variant']])<=1000:out['cruise'].append(speed)
   if alt<3000:out['low_cruise'].append(speed)
  ti=r['applied_action']['target']-1
  if r['launch_flag'] and 0<=ti<len(s['enemies']):
   p,v=s['enemies'][ti]
   if is_escort_track(p,v):out['launches'].append(dict(t=t,distance=math.hypot(me['p'][0]-p[0],me['p'][1]-p[1]),altitude=alt,striker=striker,forced=bool(d.get('s2_shot',{}).get('forced'))))
 out['first_striker_MWS_t']=mws_t
 return out


def med(x):return st.median(x) if x else None


def analyze():
 plan=read(HERE/'plan.json');assert (HERE/'all_cases_completion.json').exists()
 summaries=[]
 for job in plan['jobs']:
  rep=read(HERE/'accepted'/(job['id']+'.json'));assert rep['status']=='all_raw_independently_verified' and rep['verified_matches']==len(job['cards'])
  root=Path(rep['output_root'])
  for card,check,probe in zip(job['cards'],rep['checks'],rep['probes']):
   assert check['card']==card and probe['status']=='passed' and probe['S2_rules'] is not None
   m=match_summary(card,root/'matches'/card['card_id']/'s1_legal.jsonl.xz');m.update(score=check['scores'][card['color']],end_reason=check['end_reason'],S2_rules=probe['S2_rules'],
    max_action_seconds=max(check['max_action_seconds'].values()),peak_rss_bytes=check['peak_rss_bytes']);summaries.append(m)
 assert len(summaries)==18
 by=lambda **k:[m for m in summaries if all(m['card'][a]==b for a,b in k.items())]
 # 3 高度
 altitude={}
 for arm,h in HOLD.items():
  frames=[a for m in by(variant=arm) for a in m['alt_frames']]
  altitude[arm]=dict(target_m=h,frames=len(frames),median_m=med(frames),passed=None if len(frames)<MIN_FRAMES else med(frames)>=h-1000)
 # 4(i) 射程
 high=[l['distance'] for arm in HOLD for m in by(variant=arm) for l in m['launches'] if l['altitude']>=HIGH_M]
 premise_range=dict(launches=len(high),median_distance_m=med(high),passed=len(high)>=RANGE_MIN_N and med(high)>=RANGE_MIN_M)
 # 4(ii) 速度
 speed={}
 for color in ('Red','Blue'):
  base=[x for m in by(variant='S1a',opponent='B26',color=color) for x in m['low_cruise']]
  speed[color]=dict(baseline_low_median=med(base),baseline_frames=len(base))
  for label,arms in (('12000',('S2a','S2b')),('9000',('S2c',))):
   xs=[x for a in arms for m in by(variant=a,opponent='B26',color=color) for x in m['cruise']]
   ratio=med(xs)/med(base) if xs and base else None
   speed[color][label]=dict(median=med(xs),frames=len(xs),ratio=ratio,passed=ratio is not None and ratio>=SPEED_RATIO)
 speed_ok={h:all(speed[c][h]['passed'] for c in ('Red','Blue')) for h in ('12000','9000')}
 premise_speed=dict(by_color=speed,altitude_passing_both_colors=speed_ok,passed=any(speed_ok.values()))
 # 判定
 altitude_ok=all(v['passed'] for v in altitude.values())
 undetermined=[a for a,v in altitude.items() if v['passed'] is None]
 if undetermined or not altitude_ok:
  verdict='review_required';arms=None
 elif premise_range['passed'] or premise_speed['passed']:
  verdict='explore_4_arms';arms=['S2a','S2b','S2c','S2d']
 else:
  verdict='explore_S2d_only';arms=['S2d']
 # 5 記録
 report=[dict(card_id=m['card']['card_id'],variant=m['card']['variant'],opponent=m['card']['opponent'],color=m['card']['color'],score=m['score'],end_reason=m['end_reason'],
  striker_altitude_median_before_MWS=med(m['alt_frames']),cruise_median=med(m['cruise']),low_cruise_median=med(m['low_cruise']),first_striker_MWS_t=m['first_striker_MWS_t'],
  first_escort_launch=min(m['launches'],key=lambda l:l['t']) if m['launches'] else None,escort_launches=len(m['launches']),forced_escort_launches=sum(l['forced'] for l in m['launches']),
  S2_rules=m['S2_rules'],max_action_seconds=m['max_action_seconds'],peak_rss_bytes=m['peak_rss_bytes']) for m in summaries]
 out=dict(status='analyzed',verdict=verdict,exploration_arms=arms,condition_1_2='all 18 matches accepted by full recovery and Host independent verification',
  condition_3_altitude=altitude,condition_4_premise=dict(range=premise_range,speed=premise_speed,rule='(i) or (ii); (ii) needs one altitude that passes for both colours'),
  matches=report,scores_are_diagnostic_only=True,performance_samples_added=0,criterion='design.md section 3-2 (fixed before first POST)')
 save(HERE/'analysis.json',out);return out


if __name__=='__main__':
 o=analyze();print(json.dumps({k:v for k,v in o.items() if k!='matches'},indent=1,ensure_ascii=False))
