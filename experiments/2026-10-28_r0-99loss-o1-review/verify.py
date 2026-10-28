"""原解析とは別にイベント票から99敗の分類と時刻を検算。native/ML/APIなし。"""
import csv,gzip,hashlib,json
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024**2),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(p.read_bytes())
def main():
 pins=read(HERE/'source_manifest.json')
 for name,pin in pins.items():
  p=ROOT/name;assert p.stat().st_size==pin['bytes'] and digest(p)==pin['sha256'],name
 rows=read(ROOT/'experiments/2026-10-21_r0-extra-rest/independent_rows.json')
 wanted={r['card_id']:r for r in rows if r['variant']=='R0' and r['score']<.5}
 cases=read(HERE/'losses.json');assert len(cases)==99 and {x['card_id'] for x in cases}==set(wanted)
 classes=Counter();unmapped=0
 for case in cases:
  folder=ROOT/case['source_case'];ids=read(folder/'track_ids_final.json');roles=read(folder/'truth_roles.json')
  with gzip.open(folder/'truth_events.jsonl.gz','rt') as f:events=[json.loads(line) for line in f]
  def target(e):return ids.get(e.get('target'),e.get('target'))
  hits=[e for e in events if e['kind']=='Hit' and target(e)==case['escort']];assert len(hits)==1
  hit=hits[0];assert case['escort_hit_time']==hit['time'] and hit['missile']==case['fatal_missile']
  launch,=[e for e in events if e['kind']=='Shot' and e['missile']==hit['missile']]
  assert launch['time']==case['fatal_launch_time'] and ids.get(launch['shooter'],launch['shooter'])==case['fatal_shooter']
  assert case['missile_flight_seconds']==hit['time']-launch['time']
  shots=[e for e in events if e['kind']=='Shot' and e['team']==case['color'] and target(e)==case['fatal_shooter'] and e['time']<hit['time']]
  earlier=[e for e in shots if e['time']<launch['time']];later=[e for e in shots if e['time']>=launch['time']]
  classification='shot_at_shooter_before_fatal_launch' if earlier else 'shot_at_shooter_only_after_fatal_launch' if later else 'no_shot_at_shooter_before_escort_hit'
  assert case['classification']==classification and len(earlier)==case['own_shots_toward_fatal_shooter_before_launch'] and len(later)==case['own_shots_toward_fatal_shooter_during_flight']
  assert case['own_shooter_hits_before_escort_hit']==sum(e['kind']=='Hit' and e['team']==case['color'] and target(e)==case['fatal_shooter'] and e['time']<hit['time'] for e in events)
  assert all(target(e) in roles for e in events if e['kind']=='Shot')
  assert 0<case['prelaunch_frame_age_seconds']<=3
  assert case['prelaunch_geometry']['own_fighters_alive']==case['own_survivors']
  assert case['official_score_recomputed'] and case['score']==wanted[case['card_id']]['score']
  classes[classification]+=1
 summary=read(HERE/'summary.json');assert dict(classes)==summary['fixed_population']['classifications']
 csv_rows=list(csv.DictReader((HERE/'losses.csv').open()));assert len(csv_rows)==99 and {r['card_id'] for r in csv_rows}==set(wanted)
 for row,case in zip(csv_rows,cases):assert row['classification']==case['classification'] and float(row['fatal_launch_time'])==case['fatal_launch_time']
 conditions=read(HERE/'o1_validation_conditions.json');assert not conditions['launch_ready'] and conditions['stop_file_preserved']
 assert (ROOT/'experiments/2026-10-28_o1-through-zip/STOP_NEW_POSTS.json').exists()
 assert conditions['previous_reported_spent_seconds']+conditions['main_lease_seconds']+conditions['max_new_smoke_lease_seconds_from_old_report']==28800
 result=dict(status='passed_independent_99_loss_event_and_all_source_sha_checks',source_files_sha_verified=len(pins),fixed_losses=99,verified_raw_streams=len(read(HERE/'stream_verification.json')),unresolved_shot_targets=unmapped,classification_counts=dict(classes),csv_matches=True,new_performance_samples=0,new_training_or_native_or_post=0,stop_preserved=True)
 (HERE/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
