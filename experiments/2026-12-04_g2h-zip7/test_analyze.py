"""合否式の模擬検査（対戦結果は使わない）。"""
import copy,sys
import analyze,make_plan
actual=dict(name='x.zip',zip_sha256='a'*64,bytes=10)
cards=make_plan.cards(list(range(1,8)));plan=dict(jobs=[dict(id='actual_ZIP_0',cards=cards[:1]),dict(id='actual_ZIP_1',cards=cards[1:])])
def report(cs):
    return dict(status='all_raw_independently_verified',actual_zip_sha256='a'*64,SubmissionAgent_from_actual_ZIP_bytes=True,
     checks=[dict(status='passed',card=c,scores={'Red':.7,'Blue':.3},end_reason='ELIMINATION',peak_rss_bytes=10**9,max_action_seconds={'Red':.8,'Blue':.5},creation_plus_first_action={'Red':.9,'Blue':.5}) for c in cs],
     probes=[dict(status='passed',records=100,role_disagreement_frames=0,over_K_override_frames=0,only_turn_copy=False,self_MWS_priority=True,NN_action_join_exact=True,pure_reference_replay=True,STRIKE_calls=5,actual_turn_changes=9,rules=dict(rows=100,p1_records=100,invalid=0,engaged=7,dual_extra=2,w1_records=100,w1_invalid=0,held=3,w2_records=100,w2_invalid=0,w2_applied=4,n1_records=0,q1_records=100,q1_invalid=0,q1_applied=6,l1_records=100,l1_invalid=0,l1_applied=8,l2_applied_before_switch=0,l2_active=True,l2_after_rows=20,e1_records=100,e1_invalid=0,e1_applied=25,q2_records=100,q2_invalid=0,q2_applied=30,s3_records=100,s3_invalid=0,s3_applied=40,g2_records=100,g2_invalid=0,g2_boundary=0,g2_applied=50)) for c in cs])
good={j['id']:report(j['cards']) for j in plan['jobs']}
o=analyze.judge(plan,good,actual);assert o['verdict']=='actual_ZIP7_passed' and o['matches']==7 and o['max_action_seconds']==.8
def bad(label,edit):
    r=copy.deepcopy(good);edit(r)
    try:analyze.judge(plan,r,actual)
    except (AssertionError,KeyError):print('rejected:',label);return
    sys.exit('accepted: '+label)
bad('action 3.0s',lambda r:r['actual_ZIP_1']['checks'][2]['max_action_seconds'].update(Blue=3.0))
bad('first action over',lambda r:r['actual_ZIP_0']['checks'][0]['creation_plus_first_action'].update(Red=3.2))
bad('RSS 7.5GiB',lambda r:r['actual_ZIP_1']['checks'][0].update(peak_rss_bytes=int(7.5*1024**3)))
bad('other ZIP',lambda r:r['actual_ZIP_1'].update(actual_zip_sha256='b'*64))
bad('missing match',lambda r:(r['actual_ZIP_1']['checks'].pop(),r['actual_ZIP_1']['probes'].pop()))
bad('role disagreement',lambda r:r['actual_ZIP_1']['probes'][5].update(role_disagreement_frames=1))
bad('D2 engage invalid evaluation',lambda r:r['actual_ZIP_1']['probes'][3]['rules'].update(invalid=1))
bad('D2 engage record missing',lambda r:r['actual_ZIP_1']['probes'][1]['rules'].update(p1_records=99))
bad('W1 invalid evaluation',lambda r:r['actual_ZIP_1']['probes'][2]['rules'].update(w1_invalid=1))
bad('W1 record missing',lambda r:r['actual_ZIP_1']['probes'][4]['rules'].update(w1_records=99))
bad('W2 invalid evaluation',lambda r:r['actual_ZIP_1']['probes'][0]['rules'].update(w2_invalid=1))
bad('W2 record missing',lambda r:r['actual_ZIP_1']['probes'][5]['rules'].update(w2_records=99))
bad('Q1 invalid evaluation',lambda r:r['actual_ZIP_1']['probes'][1]['rules'].update(q1_invalid=1))
bad('Q1 record missing',lambda r:r['actual_ZIP_1']['probes'][3]['rules'].update(q1_records=99))
bad('L2 invalid evaluation',lambda r:r['actual_ZIP_1']['probes'][2]['rules'].update(l1_invalid=1))
bad('L2 record missing',lambda r:r['actual_ZIP_1']['probes'][4]['rules'].update(l1_records=99))
bad('L2 applied before the switch',lambda r:r['actual_ZIP_0']['probes'][0]['rules'].update(l2_applied_before_switch=1))
bad('E1 invalid evaluation',lambda r:r['actual_ZIP_1']['probes'][1]['rules'].update(e1_invalid=1))
bad('E1 record missing',lambda r:r['actual_ZIP_1']['probes'][0]['rules'].update(e1_records=99))
bad('Q2 invalid evaluation',lambda r:r['actual_ZIP_1']['probes'][2]['rules'].update(q2_invalid=1))
bad('Q2 record missing',lambda r:r['actual_ZIP_1']['probes'][4]['rules'].update(q2_records=99))
bad('S3 invalid evaluation',lambda r:r['actual_ZIP_1']['probes'][3]['rules'].update(s3_invalid=1))
bad('S3 record missing',lambda r:r['actual_ZIP_1']['probes'][5]['rules'].update(s3_records=99))
bad('G2H invalid evaluation',lambda r:r['actual_ZIP_1']['probes'][1]['rules'].update(g2_invalid=1))
bad('G2H boundary',lambda r:r['actual_ZIP_1']['probes'][2]['rules'].update(g2_boundary=1))
bad('G2H record missing',lambda r:r['actual_ZIP_0']['probes'][0]['rules'].update(g2_records=99))
bad('N1 record present',lambda r:r['actual_ZIP_0']['probes'][0]['rules'].update(n1_records=1))
bad('job failed',lambda r:r['actual_ZIP_0'].update(status='failed_all_raw_recovered'))
bad('job missing',lambda r:r.pop('actual_ZIP_1'))
print('passed')
