"""既存840カードからR0全99敗を固定抽出。stdlibによる原票監査と時系列集計のみ。"""
import csv
import gzip
import hashlib
import json
import math
import statistics
import sys
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from src.official_terminal_score import score_terminal
PINS={};STREAMS=[]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024**2),b''):h.update(chunk)
 return h.hexdigest()
def pin(p,expected=None):
 p=p.resolve();name=str(p.relative_to(ROOT))
 if name not in PINS:PINS[name]=dict(bytes=p.stat().st_size,sha256=sha(p))
 if expected is not None:assert PINS[name]==expected,(name,'original differs')
 return PINS[name]
def read(p,expected=None):pin(p,expected);return json.loads(p.read_bytes())
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def stream(p,expected,archive_pin):
 pin(p,archive_pin);h=hashlib.sha256();size=count=0
 with gzip.open(p,'rb') as f:
  for line in f:
   h.update(line);size+=len(line);count+=1;yield json.loads(line)
 assert h.hexdigest()==expected['sha256'] and size==expected['bytes'] and count==expected.get('rows',expected.get('frames')),(p,'stream mismatch')
 STREAMS.append(dict(file=str(p.relative_to(ROOT)),sha256=h.hexdigest(),bytes=size,rows=count))
def stats(values):
 values=[v for v in values if v is not None]
 return dict(n=len(values),min=min(values) if values else None,median=statistics.median(values) if values else None,max=max(values) if values else None)
def geometry(state,own,escort,shooter):
 fs=state['fighters'];ours=[(n,f) for n,f in fs.items() if f['team']==own and f['alive'] and n!=escort]
 return dict(frame_time=state['time'],own_fighters_alive=len(ours),shooter_alive=fs[shooter]['alive'],
  closest_own_fighter_to_shooter_m=min((math.dist(f['pos'],fs[shooter]['pos']) for n,f in ours),default=None),
  shooter_to_escort_m=math.dist(fs[shooter]['pos'],fs[escort]['pos']),
  closest_own_fighter_to_escort_m=min((math.dist(f['pos'],fs[escort]['pos']) for n,f in ours),default=None))
def main():
 base=ROOT/'experiments/2026-10-21_r0-extra-rest';completion=read(base/'completion.json');rows=read(base/'independent_rows.json')
 assert sha(base/'independent_rows.json')==completion['independent_rows_sha256']
 assert len(rows)==840 and len({r['card_id'] for r in rows})==840 and all(r['verified'] and r['error'] is None for r in rows)
 r0=[r for r in rows if r['variant']=='R0'];losses=[r for r in r0 if r['score']<.5];assert len(r0)==420 and len(losses)==99
 lookup={r['card_id']:r for r in rows};index={}
 for c in completion['canonical']:
  attempt=Path(c['attempt']);arc=attempt/'job01/recovered';assert sha(arc/'inventory.json')==c['inventory_sha256']
  inv=read(arc/'inventory.json');report=read(attempt/'job01/recovery_report.json');assert sha(attempt/'job01/recovery_report.json')==c['receipt_sha256'] and report['status']=='api_and_all_files_verified'
  assert report['archive_inventory_sha256']==c['inventory_sha256']
  for name in inv:
   if name.endswith('/card.json') and '/matches/' in name:
    p=arc/name;card=read(p,inv[name]);identity=card['card_id']
    assert identity in lookup and identity not in index
    for key in ['seed','color','opponent','variant','phase']:assert card[key]==lookup[identity][key]
    index[identity]=(p.parent,arc,inv,c['kernel_ref'])
 assert len(index)==840 and set(index)==set(lookup)
 cases=[];controls=[]
 for row in r0:
  case,arc,inv,ref=index[row['card_id']]
  def get(name):
   p=case/name;return read(p,inv[str(p.relative_to(arc))])
  result=get('0/validation_results.json');detail,=result['details'].values();assert detail['error'] is False and result['own']==row['color'] and detail['scores'][row['color']]==row['score']
  roles=get('truth_roles.json');ids=get('track_ids_final.json');manifest=get('truth_manifest.json')
  assert manifest['completed'];events=list(stream(case/'truth_events.jsonl.gz',manifest['events'],inv[str((case/'truth_events.jsonl.gz').relative_to(arc))]))
  for e in events:
   for field in ['target','shooter','missile']:
    if field in e:e[field]=ids.get(e[field],e[field])
  assert all(e['target'] in roles for e in events if e['kind']=='Shot'),'unresolved target must not become no-shot'
  own=row['color'];enemy='Blue' if own=='Red' else 'Red';escorts=[n for n,role in roles.items() if role=='escort' and n.startswith(own+'/')];assert len(escorts)==1;escort=escorts[0]
  escort_hits=[e for e in events if e['kind']=='Hit' and e['target']==escort]
  item=dict(card_id=row['card_id'],seed=row['seed'],opponent=row['opponent'],color=own,phase=row['phase'],score=row['score'],end_reason=detail['endReason'],own_survivors=detail['numAlives'][own],escort=escort,event_count=len(events),kernel_ref=ref,source_case=str(case.relative_to(ROOT)))
  if row['score']>=.5:
   controls.append(dict(item,outcome='win' if row['score']>.5 else 'draw',own_escort_hit_count=len(escort_hits),enemy_shots_toward_our_escort=sum(e['kind']=='Shot' and e['team']==enemy and e['target']==escort for e in events)));continue
  counterpart=lookup[row['card_id'].rsplit('_',1)[0]+'_C0'];item['paired_C0_score']=counterpart['score'];item['paired_C0_outcome']='win' if counterpart['score']>.5 else 'draw' if counterpart['score']==.5 else 'loss'
  item.update(escort_hit_count=len(escort_hits),classification='unknown',model_awareness_verified=False,shot_gate_reconstructed=False)
  if not escort_hits:
   item['classification']='no_escort_hit_in_event_stream';cases.append(item);continue
  assert len(escort_hits)==1,'multiple hits need explicit treatment'
  hit=escort_hits[0];matches=[e for e in events if e['kind']=='Shot' and e['missile']==hit['missile']]
  assert len(matches)==1 and hit['team']==enemy and matches[0]['team']==enemy
  fatal=matches[0];shooter=fatal['shooter'];own_shots=[e for e in events if e['kind']=='Shot' and e['team']==own];toward=[e for e in own_shots if e['target']==shooter]
  launch=fatal['time'];impact=hit['time'];assert impact>=launch
  before=[e for e in toward if e['time']<launch];between=[e for e in toward if launch<=e['time']<impact]
  enemy_escort,=[n for n,role in roles.items() if role=='escort' and n.startswith(enemy+'/')]
  attack_escort=[e for e in own_shots if e['target']==enemy_escort and e['time']<impact]
  hits_shooter=[e for e in events if e['kind']=='Hit' and e['team']==own and e['target']==shooter and e['time']<impact]
  item.update(fatal_missile=fatal['missile'],fatal_shooter=shooter,fatal_launch_time=launch,escort_hit_time=impact,missile_flight_seconds=impact-launch,
   own_shots_toward_fatal_shooter_before_launch=len(before),own_shots_toward_fatal_shooter_during_flight=len(between),
   first_own_shot_toward_shooter_time=min((e['time'] for e in toward if e['time']<impact),default=None),
   last_own_shot_before_fatal_launch=max((e['time'] for e in before),default=None),own_shooter_hits_before_escort_hit=len(hits_shooter),own_shots_toward_enemy_escort_before_loss=len(attack_escort),
   classification='shot_at_shooter_before_fatal_launch' if before else 'shot_at_shooter_only_after_fatal_launch' if between else 'no_shot_at_shooter_before_escort_hit')
  trace=get('trace_manifest.json');expected=dict(sha256=trace['trace_sha256'],bytes=trace['uncompressed_bytes'],frames=trace['frames']);initial=None;last=None;previous_t=-1;prelaunch=None;shooter_dead=None;escort_dead=None;fighter_mws=None;escort_mws=None;near_impact=None
  for frame in stream(case/'trace.jsonl.gz',expected,inv[str((case/'trace.jsonl.gz').relative_to(arc))]):
   state=frame['state'];t=state['time'];assert math.isfinite(t) and t>=previous_t;previous_t=t
   if initial is None:initial=state
   last=state
   if t<launch:prelaunch=geometry(state,own,escort,shooter)
   if t<impact:near_impact=geometry(state,own,escort,shooter)
   if not state['fighters'][shooter]['alive'] and shooter_dead is None:shooter_dead=t
   if not state['fighters'][escort]['alive'] and escort_dead is None:escort_dead=t
   if launch<=t<impact:
    for name,f in state['fighters'].items():
     if f['team']!=own or not f['alive']:continue
     tracks=f['mws'].get('track',[])
     if any(ids.get(track.get('truth'),track.get('truth'))==fatal['missile'] for track in tracks):
      if name==escort and escort_mws is None:escort_mws=t
      if name!=escort and fighter_mws is None:fighter_mws=t
  assert initial is not None and last is not None and prelaunch is not None
  assert escort_dead is not None and not last['fighters'][escort]['alive']
  assert sum(f['alive'] for f in last['fighters'].values() if f['team']==own)==item['own_survivors']
  shots={t:sum(f['remaining_missiles'] for f in initial['fighters'].values() if f['team']==t)-sum(f['remaining_missiles'] for f in last['fighters'].values() if f['team']==t) for t in ['Red','Blue']}
  hits={t:sum(e['kind']=='Hit' and e['team']==t for e in events) for t in ['Red','Blue']}
  official=score_terminal(winner=enemy,end_reason=item['end_reason'],spent_time=last['time'],hit_counts=hits,launched_missiles=shots,error=False)
  assert official['scores']==detail['scores'],(row['card_id'],'official score mismatch')
  item.update(terminal_sim_time=last['time'],official_score_recomputed=True,initial_geometry=geometry(initial,own,escort,shooter),prelaunch_geometry=prelaunch,prelaunch_frame_age_seconds=launch-prelaunch['frame_time'],preimpact_geometry=near_impact,
   shooter_first_recorded_dead_time=shooter_dead,shooter_recorded_dead_before_escort_hit=shooter_dead is not None and shooter_dead<impact,
   escort_first_recorded_dead_time=escort_dead,first_friendly_fighter_raw_mws_time=fighter_mws,first_escort_raw_mws_time=escort_mws,
   fighter_raw_mws_lead_seconds=impact-fighter_mws if fighter_mws is not None else None,escort_raw_mws_lead_seconds=impact-escort_mws if escort_mws is not None else None,
   sampling_note='trace samples are not exact sensor detection onset; raw MWS presence does not prove encoded NN awareness')
  cases.append(item)
  if len(cases)%10==0:print('diagnosed loss cases',len(cases),flush=True)
 assert len(cases)==99 and len(controls)==321
 write(HERE/'losses.json',cases);write(HERE/'win_draw_controls.json',controls)
 # 可読CSVは重要なスカラーと出典だけを複製する。
 keys=['card_id','opponent','color','score','own_survivors','classification','fatal_shooter','fatal_launch_time','escort_hit_time','missile_flight_seconds','own_shots_toward_fatal_shooter_before_launch','own_shots_toward_fatal_shooter_during_flight','own_shooter_hits_before_escort_hit','own_shots_toward_enemy_escort_before_loss','fighter_raw_mws_lead_seconds','escort_raw_mws_lead_seconds','shooter_recorded_dead_before_escort_hit','paired_C0_outcome','source_case']
 with (HERE/'losses.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');w.writeheader();w.writerows(cases)
 def group(items):return dict(n=len(items),classifications=dict(Counter(x['classification'] for x in items)),end_reasons=dict(Counter(x['end_reason'] for x in items)),survivors=dict(Counter(x['own_survivors'] for x in items)),paired_C0_outcomes=dict(Counter(x['paired_C0_outcome'] for x in items)))
 resolved=[x for x in cases if x['classification']!='no_escort_hit_in_event_stream']
 summary=dict(status='complete_existing_99_loss_diagnosis',at=datetime.now(timezone.utc).isoformat(),fixed_population=group(cases),by_opponent={o:group([x for x in cases if x['opponent']==o]) for o in sorted({x['opponent'] for x in cases})},by_color={c:group([x for x in cases if x['color']==c]) for c in ['Red','Blue']},resolved_fatal_missiles=len(resolved),
  no_friendly_fighter_alive_before_launch=sum(x['prelaunch_geometry']['own_fighters_alive']==0 for x in resolved),friendly_fighters_alive_before_launch=dict(Counter(x['prelaunch_geometry']['own_fighters_alive'] for x in resolved)),
  shooter_recorded_dead_before_escort_hit=sum(x['shooter_recorded_dead_before_escort_hit'] for x in resolved),fighter_raw_mws_recorded=sum(x['first_friendly_fighter_raw_mws_time'] is not None for x in resolved),escort_raw_mws_recorded=sum(x['first_escort_raw_mws_time'] is not None for x in resolved),
  flight_seconds=stats([x['missile_flight_seconds'] for x in resolved]),fighter_raw_mws_lead_seconds=stats([x['fighter_raw_mws_lead_seconds'] for x in resolved]),escort_raw_mws_lead_seconds=stats([x['escort_raw_mws_lead_seconds'] for x in resolved]),
  shooter_hit_before_loss=sum(x['own_shooter_hits_before_escort_hit']>0 for x in resolved),enemy_escort_engaged_before_loss=sum(x['own_shots_toward_enemy_escort_before_loss']>0 for x in resolved),
  prelaunch_distances_m={k:stats([x['prelaunch_geometry'][k] for x in resolved]) for k in ['closest_own_fighter_to_shooter_m','shooter_to_escort_m','closest_own_fighter_to_escort_m']},
  initial_friendly_to_escort_m=stats([x['initial_geometry']['closest_own_fighter_to_escort_m'] for x in resolved]),
  paired_all_R0_C0_outcomes=dict(Counter(('win' if r['score']>.5 else 'loss' if r['score']<.5 else 'draw')+'/'+('win' if lookup[r['card_id'].rsplit('_',1)[0]+'_C0']['score']>.5 else 'loss' if lookup[r['card_id'].rsplit('_',1)[0]+'_C0']['score']<.5 else 'draw') for r in r0)),
  controls=dict(wins=sum(x['outcome']=='win' for x in controls),draws=sum(x['outcome']=='draw' for x in controls),raw_escort_hits=sum(x['own_escort_hit_count'] for x in controls),wins_with_enemy_shot_toward_own_escort=sum(x['outcome']=='win' and x['enemy_shots_toward_our_escort']>0 for x in controls),draws_with_enemy_shot_toward_own_escort=sum(x['outcome']=='draw' and x['enemy_shots_toward_our_escort']>0 for x in controls)),
  new_performance_samples=0,new_native_or_ray_or_training_or_post=0,model_awareness_and_all_shot_gates_not_reconstructable=True,source_files=len(PINS),verified_streams=len(STREAMS))
 write(HERE/'summary.json',summary);write(HERE/'source_manifest.json',PINS);write(HERE/'stream_verification.json',STREAMS)
 print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':main()
