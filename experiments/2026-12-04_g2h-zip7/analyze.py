"""G2H 実ZIP7の合否（design.md 2章、初回POST前に固定。S3実ZIP7の合否にG2Hを足したもの）。得点は診断のみで合否に使わない。"""
import json
from common import HERE,read,save
LIMIT_SECONDS,LIMIT_BYTES=3.0,7.5*1024**3
def judge(plan,reports,actual):
 rows=[];cards=[c for j in plan['jobs'] for c in j['cards']];assert len(cards)==7 and len({c['seed'] for c in cards})==7
 assert [(c['opponent'],c['color']) for c in cards]==[('H4','Red'),('H4','Blue'),('BenchMark','Red'),('BenchMark','Blue'),('C0','Red'),('C0','Blue'),('self','Red')]
 for job in plan['jobs']:
  rep=reports[job['id']];assert rep['status']=='all_raw_independently_verified' and rep['actual_zip_sha256']==actual['zip_sha256'] and rep['SubmissionAgent_from_actual_ZIP_bytes']
  assert [c['card'] for c in rep['checks']]==job['cards'] and len(rep['probes'])==len(job['cards'])
  for card,c,p in zip(job['cards'],rep['checks'],rep['probes']):
   assert c['status']=='passed' and p['status']=='passed'
   assert p['role_disagreement_frames']==0 and p['over_K_override_frames']==0 and p['self_MWS_priority'] and p['NN_action_join_exact'] and p['pure_reference_replay']
   assert p['rules'] is not None and p['rules']['p1_records']==p['rules']['rows']==p['records'] and p['rules']['invalid']==0
   assert p['rules']['w1_records']==p['records'] and p['rules']['w1_invalid']==0
   assert p['rules']['w2_records']==p['records'] and p['rules']['w2_invalid']==0 and p['rules']['n1_records']==0
   assert p['rules']['q1_records']==p['records'] and p['rules']['q1_invalid']==0
   assert p['rules']['l1_records']==p['records'] and p['rules']['l1_invalid']==0 and p['rules']['l2_applied_before_switch']==0
   assert p['rules']['e1_records']==p['records'] and p['rules']['e1_invalid']==0
   assert p['rules']['q2_records']==p['records'] and p['rules']['q2_invalid']==0
   assert p['rules']['s3_records']==p['records'] and p['rules']['s3_invalid']==0
   assert p['rules']['g2_records']==p['records'] and p['rules']['g2_invalid']==0 and p['rules']['g2_boundary']==0
   action=max(c['max_action_seconds'].values());first=max(c['creation_plus_first_action'].values())
   assert 0<=action<LIMIT_SECONDS and 0<=first<LIMIT_SECONDS and 0<c['peak_rss_bytes']<LIMIT_BYTES
   rows.append(dict(card_id=card['card_id'],seed=card['seed'],opponent=card['opponent'],color=card['color'],score_own=c['scores'][card['color']],end_reason=c['end_reason'],
    max_action_seconds=action,creation_plus_first_action=first,peak_rss_bytes=c['peak_rss_bytes'],STRIKE_calls=p['STRIKE_calls'],actual_turn_changes=p['actual_turn_changes'],D2_engaged=p['rules']['engaged'],D2_extra=p['rules']['dual_extra'],W1_held=p['rules']['held'],W2_held=p['rules']['w2_applied'],Q1_held=p['rules']['q1_applied'],L2_guard_turns=p['rules']['l1_applied'],L2_active=p['rules']['l2_active'],E1_held=p['rules']['e1_applied'],Q2_held=p['rules']['q2_applied'],S3_hold_rows=p['rules']['s3_applied'],G2H_hold_rows=p['rules']['g2_applied'],spent_past_switch=p['rules']['l2_after_rows']>0,error=None))
 return dict(verdict='actual_ZIP7_passed',matches=len(rows),errors=0,actual_zip=dict(name=actual['name'],sha256=actual['zip_sha256'],bytes=actual['bytes']),
  max_action_seconds=max(r['max_action_seconds'] for r in rows),max_creation_plus_first_action=max(r['creation_plus_first_action'] for r in rows),max_peak_rss_bytes=max(r['peak_rss_bytes'] for r in rows),
  D2_engaged_total=sum(r['D2_engaged'] for r in rows),D2_extra_total=sum(r['D2_extra'] for r in rows),W1_held_total=sum(r['W1_held'] for r in rows),W2_held_total=sum(r['W2_held'] for r in rows),Q1_held_total=sum(r['Q1_held'] for r in rows),L2_guard_turns_total=sum(r['L2_guard_turns'] for r in rows),L2_active_matches=sum(r['L2_active'] for r in rows),E1_held_total=sum(r['E1_held'] for r in rows),Q2_held_total=sum(r['Q2_held'] for r in rows),S3_hold_rows_total=sum(r['S3_hold_rows'] for r in rows),G2H_hold_rows_total=sum(r['G2H_hold_rows'] for r in rows),scores_are_diagnostic_only=True,performance_samples_added=0,selected_for_submission=False,
  next='propose G2H as a public-comparison / final-check slot candidate to the user (public slots currently L2 and Q1, decided 2026-12-03); the user decides and submits',criterion='design.md section 2 (fixed before first POST)',rows=rows)
def run():
 plan=read(HERE/'plan.json');assert read(HERE/'all_cases_completion.json')['status']==plan['completion_status']
 out=judge(plan,{j['id']:read(HERE/'accepted'/(j['id']+'.json')) for j in plan['jobs']},read(HERE/'actual_zip.json'))
 save(HERE/'analysis.json',out);return out
if __name__=='__main__':print(json.dumps(run(),indent=1,ensure_ascii=False))
