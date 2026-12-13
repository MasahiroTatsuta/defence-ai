"""SPR 実ZIP7の合否（design.md 2章、初回POST前に固定。LCD 実ZIP7 の analyze.py の候補を SPR に替え、SPR の集計を足したもの）。得点は診断のみで合否に使わない。LC実ZIP7の analyze.py と同じ合否で、規則の全行再計算を LCD の verify.rule_checks（HG・HR を含む）にしたもの。"""
import json
from common import HERE,read,save
from verify import rule_checks
LIMIT_SECONDS,LIMIT_BYTES=3.0,7.5*1024**3
CONDITIONS=[('H4','Red'),('H4','Blue'),('BenchMark','Red'),('BenchMark','Blue'),('C0','Red'),('C0','Blue'),('self','Red')]
def judge(plan,reports,actual):
 rows=[];cards=[c for j in plan['jobs'] for c in j['cards']];assert len(cards)==7 and len({c['seed'] for c in cards})==7
 assert [(c['opponent'],c['color']) for c in cards]==CONDITIONS and all(c['variant']=='SPR' for c in cards)
 for job in plan['jobs']:
  rep=reports[job['id']];assert rep['status']=='all_raw_independently_verified' and rep['actual_zip_sha256']==actual['zip_sha256'] and rep['SubmissionAgent_from_actual_ZIP_bytes'] is True
  assert [c['card'] for c in rep['checks']]==job['cards'] and len(rep['probes'])==len(job['cards'])
  for card,c,p in zip(job['cards'],rep['checks'],rep['probes']):
   assert c['status']=='passed' and p['status']=='passed'
   assert p['role_disagreement_frames']==0 and p['over_K_override_frames']==0 and p['self_MWS_priority'] and p['NN_action_join_exact'] and p['pure_reference_replay']
   rule_checks('SPR',p)
   action=max(c['max_action_seconds'].values());first=max(c['creation_plus_first_action'].values())
   assert 0<=action<LIMIT_SECONDS and 0<=first<LIMIT_SECONDS and 0<c['peak_rss_bytes']<LIMIT_BYTES
   r=p['rules']
   rows.append(dict(card_id=card['card_id'],seed=card['seed'],opponent=card['opponent'],color=card['color'],score_own=c['scores'][card['color']],end_reason=c['end_reason'],
    max_action_seconds=action,creation_plus_first_action=first,peak_rss_bytes=c['peak_rss_bytes'],records=p['records'],
    E2_applied=r['e2_applied'],EVF_applied=r['evf_applied'],EVF_early_applied=r['evf_early_applied'],PD_applied=r['pd_applied'],RC_applied=r['rc_applied'],
    HG_triggered=r['hg_triggered'],HG_active_rows=r['hg_active_rows'],HR_gated_rows=r['hr_gated_rows'],HR_hold_applied=r['hr_hold_applied'],HR_hold_delayed=r['hr_hold_delayed'],HR_target_restored=r['hr_target_restored'],
    SPR_sprint=r.get('spr_sprint',0),SPR_applied=r.get('spr_applied',0),SPR_race_sprint=r.get('spr_race_sprint',0),SPR_offset_nonzero=r.get('spr_offset_nonzero',0),SPR_altitude_median_after120_m=r['spr_altitude_median_after120_m']))
 return dict(verdict='actual_ZIP7_passed',matches=len(rows),errors=0,actual_zip=dict(name=actual['name'],sha256=actual['zip_sha256'],bytes=actual['bytes']),
  max_action_seconds=max(r['max_action_seconds'] for r in rows),max_creation_plus_first_action=max(r['creation_plus_first_action'] for r in rows),max_peak_rss_bytes=max(r['peak_rss_bytes'] for r in rows),
  factor_rows_total={k:sum(r[k] for r in rows) for k in ('E2_applied','EVF_applied','EVF_early_applied','PD_applied','RC_applied','HG_active_rows','HR_gated_rows','HR_hold_applied','HR_hold_delayed','HR_target_restored','SPR_sprint','SPR_applied','SPR_race_sprint','SPR_offset_nonzero')},HG_triggered_matches=sum(r['HG_triggered'] for r in rows),
  next='propose SPR as the bold public slot (user policy 12/13: may be submitted regardless of the screen verdict); the user decides and submits',criterion='design.md section 2 (fixed before first POST)',rows=rows)
def run():
 plan=read(HERE/'plan.json');assert read(HERE/'all_cases_completion.json')['status']==plan['completion_status']
 out=judge(plan,{j['id']:read(HERE/'accepted'/(j['id']+'.json')) for j in plan['jobs']},read(HERE/'actual_zip.json'))
 save(HERE/'analysis.json',out);return out
if __name__=='__main__':print(json.dumps(run(),indent=1,ensure_ascii=False))
