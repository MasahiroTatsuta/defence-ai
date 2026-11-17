"""S2探索720の判定（design.md 3-3、初回POST前に固定）。全20jobの受理（全回収・Host独立検査合格）の後に実行する。
判定の計算は書き直さず、受理済みの720戦を judge.py の記録形式（block・job・seed・opponent・color・variant・score）へ並べて
experiments/2026-11-16_s2-design/judge.py の judge_exploration(records, arms) を呼ぶだけ。armsはnative18の判定（explore_4_arms）の4腕。
補助集計（design.md 3-6）は判定に使わない。"""
import json,lzma,math,statistics as st,sys
from pathlib import Path
from common import HERE,ROOT,read,save,sha
sys.path.insert(0,str(HERE/'helpers'));sys.path.insert(0,str(ROOT/'experiments/2026-11-16_s2-design'))
from s1_reference import is_escort_track
import judge
HOLD={'S2a':12000.,'S2b':12000.,'S2c':9000.}
JUDGE_SHA256='60eadc11623eba749bcc48f9ac6600acaebeaff88da2224325b0a3e997a6e017'  # 2026-11-16に固定したjudge.py（初回POST前に照合）
BINS=((0,40000),(40000,60000),(60000,80000),(80000,math.inf))


def records_from(plan,reports):
 """受理票の各カードの得点を judge.py の記録へ。カード・検査票の不一致、欠損、重複は例外。"""
 out=[];seen=set()
 for job in plan['jobs']:
  rep=reports[job['id']];assert rep['status']=='all_raw_independently_verified' and rep['verified_matches']==len(job['cards'])==len(rep['checks'])
  for card,check,probe in zip(job['cards'],rep['checks'],rep['probes']):
   assert check['status']=='passed' and check['card']==card and probe['status']=='passed' and probe['S2_rules'] is not None
   assert card['card_id'] not in seen;seen.add(card['card_id'])
   out.append(dict(block=card['block'],job=card['job'],seed=card['seed'],opponent=card['opponent'],color=card['color'],variant=card['variant'],score=check['scores'][card['color']]))
 assert len(out)==plan['matches']
 return out


def rows(path):
 with lzma.open(path,'rt') as f:
  for line in f:yield json.loads(line)


def med(x):return st.median(x) if x else None


def match_summary(card,dest):
 data=list(rows(dest/'s1_legal.jsonl.xz'));detail,=read(dest/'0/validation_results.json')['details'].values()
 out=dict(spent_time=detail['diagnostics']['spent_time']);striker=None;mws_prev=False;mws_onsets=0;first_mws=None;striker_last=None;side_last=0.;cruise=[];cruise_alt=[];launches=[]
 for r in data:
  s=r['input'];d=r['decision'];t=s['t'];side_last=max(side_last,t)
  if d.get('strikers'):striker=d['strikers'][0]
  me=next(f for f in s['friends'] if f['name']==s['own']);alt=-me['p'][2];vz=-me['v'][2]
  is_striker=striker is not None and s['own']==striker
  if is_striker:
   striker_last=t
   if s['own_mws'] and not mws_prev:
    mws_onsets+=1
    if first_mws is None:first_mws=t
   mws_prev=bool(s['own_mws'])
   if abs(vz)<15 and 180<=t<=300:cruise.append(math.hypot(me['v'][0],me['v'][1]));cruise_alt.append(alt)
  ti=r['applied_action']['target']-1
  if r['launch_flag'] and 0<=ti<len(s['enemies']):
   p,v=s['enemies'][ti]
   if is_escort_track(p,v):launches.append(dict(t=t,distance=math.hypot(me['p'][0]-p[0],me['p'][1]-p[1]),altitude=alt,striker=is_striker,forced=bool(d.get('s2_shot',{}).get('forced'))))
 out.update(striker_cruise_speed=med(cruise),striker_cruise_altitude=med(cruise_alt),striker_MWS_onsets=mws_onsets,striker_first_MWS_t=first_mws,
  striker_lost_before_end=striker_last is not None and striker_last<side_last-1.0,striker_last_t=striker_last,
  first_escort_launch=min(launches,key=lambda l:l['t']) if launches else None,escort_launches=launches)
 return out


def pair_diff(records,a,b,block):
 """腕どうしの差（補助）。Hはseed単位、Gはjob単位で judge と同じ単位を作って差をとる。"""
 if block=='H':ua=judge.h_units(records,a,judge.EXPLORE_H_SEEDS);ub=judge.h_units(records,b,judge.EXPLORE_H_SEEDS)
 else:ua=judge.g_units(records,a,judge.EXPLORE_JOBS);ub=judge.g_units(records,b,judge.EXPLORE_JOBS)
 return judge.summarize([x-y for x,y in zip(ua,ub)])


def auxiliary(plan,reports,records):
 rows_=[]
 for job in plan['jobs']:
  rep=reports[job['id']];root=Path(rep['output_root'])
  for card,check in zip(job['cards'],rep['checks']):
   m=match_summary(card,root/'matches'/card['card_id']);m.update(card=card,score=check['scores'][card['color']],end_reason=check['end_reason'],
    max_action_seconds=max(check['max_action_seconds'].values()),peak_rss_bytes=check['peak_rss_bytes']);rows_.append(m)
 groups={}
 for m in rows_:groups.setdefault((m['card']['block'],m['card']['opponent'],m['card']['variant']),[]).append(m)
 by_group={}
 for (block,opp,var),ms in sorted(groups.items()):
  wins=[m for m in ms if m['score']>.5];first=[m['first_escort_launch'] for m in ms if m['first_escort_launch']]
  launches=[l for m in ms for l in m['escort_launches']]
  bins={}
  for lo,hi in BINS:
   inside=[(l,m) for m in ms for l in m['escort_launches'] if lo<=l['distance']<hi]
   bins['%d-%s km'%(lo//1000,'inf' if hi==math.inf else int(hi//1000))]=dict(launches=len(inside),share_in_won_matches=(sum(m['score']>.5 for _,m in inside)/len(inside)) if inside else None)
  by_group['%s/%s/%s'%(block,opp,var)]=dict(matches=len(ms),wins=len(wins),mean_score=st.mean(m['score'] for m in ms),win_end_time_median=med([m['spent_time'] for m in wins]),
   first_escort_launch=dict(matches_with=len(first),t_median=med([l['t'] for l in first]),distance_median_m=med([l['distance'] for l in first]),altitude_median_m=med([l['altitude'] for l in first])),
   striker_cruise_speed_median=med([m['striker_cruise_speed'] for m in ms if m['striker_cruise_speed'] is not None]),
   striker_cruise_altitude_median=med([m['striker_cruise_altitude'] for m in ms if m['striker_cruise_altitude'] is not None]),
   striker_loss_rate=sum(m['striker_lost_before_end'] for m in ms)/len(ms),striker_loss_t_median=med([m['striker_last_t'] for m in ms if m['striker_lost_before_end']]),
   striker_MWS_onsets_mean=st.mean(m['striker_MWS_onsets'] for m in ms),escort_launches=len(launches),forced_escort_launches=sum(l['forced'] for l in launches),
   escort_launch_distance_bins=bins)
 diffs={f'{a}-{b}':dict(H=pair_diff(records,a,b,'H'),G=pair_diff(records,a,b,'G')) for a,b in (('S2b','S2a'),('S2b','S2c'),('S2b','S2d'))}
 limits=dict(max_action_seconds=max(m['max_action_seconds'] for m in rows_),peak_rss_bytes=max(m['peak_rss_bytes'] for m in rows_))
 return dict(by_block_opponent_variant=by_group,arm_differences=diffs,S2d_minus_S1a='= summary.S2d.G of the judge',official_limits=limits,
  notes='判定に使わない（design.md 3-6）。発射距離ごとの成否は1発ごとの命中記録が無いので「勝った試合での発射の割合」で代用。突破役の喪失は自軍の最後の記録より1秒以上前に突破役の記録が終わった試合。'),rows_


def analyze():
 plan=read(HERE/'plan.json');assert (HERE/'all_cases_completion.json').exists() and sha(ROOT/'experiments/2026-11-16_s2-design/judge.py')==JUDGE_SHA256
 assert sha(ROOT/plan['native_gate']['path'])==plan['native_gate']['SHA256'] and plan['native_gate']['verdict']=='explore_4_arms'
 reports={job['id']:read(HERE/'accepted'/(job['id']+'.json')) for job in plan['jobs']}
 records=records_from(plan,reports)
 result=judge.judge_exploration(records,arms=tuple(plan['arms']))
 aux,match_rows=auxiliary(plan,reports,records)
 save(HERE/'records.json',records)
 out=dict(status='analyzed',verdict=result['verdict'],selected_arm=result['selected_arm'],judge=result,auxiliary=aux,matches=len(records),
  records_SHA256=sha(HERE/'records.json'),judge_SHA256=sha(ROOT/'experiments/2026-11-16_s2-design/judge.py'),
  criterion='design.md 3-3 (fixed 2026-11-16 before first POST); computed only by judge.judge_exploration')
 save(HERE/'analysis.json',out);return out


if __name__=='__main__':
 o=analyze();j=o['judge']
 print(json.dumps(dict(verdict=o['verdict'],selected=o['selected_arm'],holm_order=j['holm_order'],H_significant=j['H_significant'],path_A=j['path_A'],path_B=j['path_B'],
  H={a:{k:round(v,4) for k,v in j['summary'][a]['H'].items()} for a in j['arms']},G={a:{k:round(v,4) for k,v in j['summary'][a]['G'].items()} for a in j['arms']},
  limits=o['auxiliary']['official_limits']),indent=1,ensure_ascii=False))
