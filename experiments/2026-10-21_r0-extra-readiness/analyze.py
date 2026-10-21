"""公開敗戦診断と凍結済み追加440戦の読取専用確認。ML/POSTなし。"""
from collections import Counter,defaultdict
from datetime import datetime,timezone
import csv,gzip,hashlib,importlib.util,json,math,shutil,statistics,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PRIMARY=ROOT/'experiments/2026-10-21_r0-primary'
DESIGN=ROOT/'experiments/2026-10-21_r0-confirmation-design'
PUBLIC=ROOT/'experiments/2026-10-21_public-r0-r1-recovery'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,v):(HERE/name).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def span(durations):
 lanes=[0.0]*5
 for d in durations[1:]:
  i=min(range(5),key=lanes.__getitem__);lanes[i]+=d
 return durations[0]+max(lanes)
def main():
 spec=read(PRIMARY/'campaign.json');state=read(PRIMARY/'state.json');complete=read(PRIMARY/'completion.json');budget=read(DESIGN/'budget_report.json')
 for key,f in [('campaign_sha256','campaign.json'),('gate_sha256','gates/primary.json'),('state_sha256','state.json'),('independent_rows_sha256','independent_rows.json'),('verification_sha256','verification.json')]:assert complete[key]==sha(PRIMARY/f)
 assert complete['primary_gate_status']=='passed' and complete['verified_matches']==400
 assert not state['active_attempts'] and complete['monitor_pids_all_exited']
 public=read(PUBLIC/'summary.json');public_diagnosis={}
 for source in public['sources']:
  p=PUBLIC/source['saved'];assert sha(p)==source['sha256'];raw=read(p);matches=raw[1:];losses=[m for m in matches if m['result']=='Lose']
  public_diagnosis[source['agent']]=dict(raw_sha256=source['sha256'],rating=raw[0]['score'],header_record=raw[0]['record'],header_count=sum(raw[0]['record'].values()),details=len(matches),losses=len(losses),loss_end_reasons=dict(Counter(m['detail']['endReason'] for m in losses)),loss_alives=dict(Counter(str(m['detail']['numAlives'][m['own']]) for m in losses)),losses_with_3_or_4_alive=sum(m['detail']['numAlives'][m['own']] in (3,4) for m in losses),losses_with_all_4_combat_fighters_alive_if_local_rules=sum(m['detail']['numAlives'][m['own']]==4 for m in losses),errors=sum(m['detail']['error'] is not False for m in matches),logs_available=any(m['detail']['logs'] for m in matches),red_record=dict(Counter(m['result'] for m in matches if m['own']=='Red')),blue_record=dict(Counter(m['result'] for m in matches if m['own']=='Blue')),finishedTime_is_wall_seconds_per_local_fight_source=True,simulation_elapsed_or_shot_events_present=False)
 rows=[];groups={};file_pins={}
 def aggregate():return dict(matches=0,win=0,loss=0,draw=0,loss_alives=Counter(),loss_end=Counter(),loss_escort_hit=0,loss_escort_crash=0,loss_without_recorded_escort_hit_or_crash=0,all_shots=0,enemy_escort_target_shots=0,loss_shots=0,loss_enemy_escort_target_shots=0,loss_early_own_escort_hit_lt900=0,loss_spent=[])
 for job in spec['jobs']:
  if job['phase']!='primary':continue
  a=PRIMARY/state['jobs'][job['id']]['accepted_attempt'];archive=a/'job01/recovered';receipt=read(a/'job01/recovery_report.json');assert sha(a/'job01/recovery_report.json')==state['jobs'][job['id']]['accepted_report_sha256'];assert sha(archive/'inventory.json')==receipt['archive_inventory_sha256'];inv=read(archive/'inventory.json');native,=(archive/'files').iterdir()
  def verified(f):
   pin=inv[str(f.relative_to(archive))];assert f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256'];return f
  for block in job['blocks']:
   for c in block:
    folder=native/'run/matches'/c['card_id'];v=read(verified(folder/'0/validation_results.json'));detail,=v['details'].values();assert detail['error'] is False
    roles=read(verified(folder/'truth_roles.json'));ids=read(verified(folder/'track_ids_final.json'));manifest=read(verified(folder/'truth_manifest.json'));eventpath=verified(folder/'truth_events.jsonl.gz')
    event_bytes=gzip.decompress(eventpath.read_bytes());assert hashlib.sha256(event_bytes).hexdigest()==manifest['events']['sha256'] and len(event_bytes)==manifest['events']['bytes']
    events=[json.loads(x) for x in event_bytes.splitlines()]
    assert len(events)==manifest['events']['rows']
    own=c['color'];foe='Blue' if own=='Red' else 'Red';own_escort=own+'/'+own+'E';enemy_escort=foe+'/'+foe+'E';assert roles[own_escort]=='escort' and roles[enemy_escort]=='escort'
    shots=[e for e in events if e['kind']=='Shot' and e.get('team')==own];escort_shots=[e for e in shots if ids.get(e.get('target'),e.get('target'))==enemy_escort]
    hit=[e for e in events if e['kind']=='Hit' and e.get('target')==own_escort];crash=[e for e in events if e['kind']=='Crash' and (e.get('asset')==own_escort or e.get('name')==own_escort)]
    result='win' if v['win'] else 'loss' if v['loss'] else 'draw';spent=detail['diagnostics']['spent_time']
    for key in (c['variant'],c['variant']+'/'+c['opponent']):
     g=groups.setdefault(key,aggregate());g['matches']+=1;g[result]+=1;g['all_shots']+=len(shots);g['enemy_escort_target_shots']+=len(escort_shots)
     if result=='loss':
      g['loss_alives'][str(detail['numAlives'][own])]+=1;g['loss_end'][detail['endReason']]+=1;g['loss_escort_hit']+=bool(hit);g['loss_escort_crash']+=bool(crash);g['loss_without_recorded_escort_hit_or_crash']+=not(hit or crash);g['loss_shots']+=len(shots);g['loss_enemy_escort_target_shots']+=len(escort_shots);g['loss_spent'].append(spent);g['loss_early_own_escort_hit_lt900']+=any(e['time']<900 for e in hit)
    rows.append(dict(c,score=detail['scores'][own],result=result,own_alives=detail['numAlives'][own],end_reason=detail['endReason'],spent_sim_seconds=spent,own_shots=len(shots),enemy_escort_target_shots=len(escort_shots),own_escort_hit=bool(hit),own_escort_crash=bool(crash),own_escort_first_hit_time=min((e['time'] for e in hit),default=None),events_sha256=sha(eventpath)))
  file_pins[job['id']]=dict(receipt_sha256=sha(a/'job01/recovery_report.json'),inventory_sha256=sha(archive/'inventory.json'))
 assert len(rows)==400
 for g in groups.values():
  g['loss_spent_sim_seconds_median']=statistics.median(g.pop('loss_spent')) if g['loss'] else None
  g['enemy_escort_target_shot_fraction']=g['enemy_escort_target_shots']/g['all_shots'] if g['all_shots'] else None
 extras=[j for j in spec['jobs'] if j['phase']=='extra'];cards=[c for j in extras for b in j['blocks'] for c in b];assert len(extras)==38 and len(cards)==440 and len(extras[0]['blocks'])==1 and len(extras[0]['blocks'][0])==2
 assert all(not state['jobs'][j['id']]['attempts'] for j in extras)
 balance={}
 for op in ('A25','B26','BenchMark'):
  for color in ('Red','Blue'):
   pairs=[b for j in extras for b in j['blocks'] if b[0]['opponent']==op and b[0]['color']==color];counter=Counter(b[0]['variant'] for b in pairs);assert counter['C0']==counter['R0']==(5 if op=='BenchMark' else 25);balance[op+'/'+color]=dict(counter)
 sys.path.insert(0,str(PRIMARY));import launch
 from gates import resource_reservation
 launch.frozen();reserve=resource_reservation(spec,state['jobs']);deadline=datetime.fromisoformat(state['stage_deadlines']['confirmation']);now=datetime.now(timezone.utc)
 scenarios=[]
 actual=complete['actual_retained_raw_plus_existing_zips_bytes'];r=spec['resource'];normal_extra=sum(j['all_raw_lease_bytes'] for j in extras)
 for scenario in budget['scenarios']:
  phase=next(x for x in scenario['phases'] if x['phase']=='extra');scenarios.append(dict(multiplier=scenario['multiplier'],extra_hours=phase['hours'],estimated_extra_raw_bytes=phase['raw_bytes'],total_actual_plus_extra_forecast_and_zip_retry_reserves_bytes=actual+phase['raw_bytes']+r['future_zip_evidence_reserve_bytes']+r['retry_evidence_reserve_bytes'],fits_current_deadline=phase['hours']<(deadline-now).total_seconds()/3600))
 authorization_open=all(j['id'] in spec['authorized_job_ids'] for j in extras)
 preflight=dict(at_utc=now.isoformat(),current_commit=__import__('subprocess').check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),primary_complete_and_passed=True,primary_source_frozen=True,extra_matches=440,extra_jobs=38,extra_unstarted=True,first_extra_pair=extras[0]['blocks'][0],order_balance=balance,original_deadline_utc=deadline.isoformat(),remaining_deadline_hours=(deadline-now).total_seconds()/3600,reservation=reserve,actual_retained_with_existing_zips_bytes=actual,remaining_extra_all_raw_leases_bytes=normal_extra,disk_free_bytes=shutil.disk_usage(ROOT).free,required_free_with_recovery_bytes=12*1024**3,scenarios=scenarios,hard_timeout_extra_makespan_hours=span([746+1800*sum(map(len,j['blocks'])) for j in extras])/3600,job_outer_reservation_max_seconds=max(3600+1800*sum(map(len,j['blocks'])) for j in extras),notebook_cap_seconds=28800,current_primary_launcher_authorizes_extra=authorization_open,extra_executor_connected_and_validated=False,post_performed=0,new_native_matches=0,local_model_ray_runs=0,decision='conditions reviewed; not launch ready until separate extra-stage executor, primary-proof inheritance, rate-limit-aware monitoring and local regressions; live checks recorded separately')
 save('diagnosis.json',dict(public=public_diagnosis,controlled_primary_supplement=groups,controlled_rows=len(rows),canonical_source_pins=file_pins,source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [PRIMARY/'completion.json',PRIMARY/'campaign.json',PUBLIC/'summary.json',DESIGN/'manifest.json',ROOT/'src/fight.py',ROOT/'common/R8_contest_open_mission_config.json',ROOT/'simulator/user_plugins/r8_contest_models/r8_contest_models/config/factory/ruler.json',PRIMARY/'runtime/truth.py']}))
 save('readiness.json',preflight)
 with (HERE/'controlled_diagnostic_rows.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 print(json.dumps(dict(public=public_diagnosis,controlled={k:v for k,v in groups.items() if '/' not in k},reservation=reserve,remaining_hours=preflight['remaining_deadline_hours'],scenarios=scenarios,hard_timeout_hours=preflight['hard_timeout_extra_makespan_hours'],disk_free_gib=preflight['disk_free_bytes']/1024**3,extra_authorized=authorization_open),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
