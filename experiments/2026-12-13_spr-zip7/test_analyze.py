"""analyze.judge の模擬（Kaggle入力なし）：SPR の試験の先頭jobの受理記録（experiments/2026-12-13_spr-screen/accepted/exploration_0.json。この dir の前段の関門と同じファイル）の SPR の試合の検査結果を7戦ぶん並べた模擬の報告で合格し、
3秒・初回・RSS・別ZIP・展開物でない・検査の失敗・役の不一致・K超過・規則の集計の欠け（各因子）・HG・HR の集計の欠け・job欠落・カードの並びの違いは拒否することを確かめる。"""
import copy,json
from common import HERE,ROOT,read,sha
import analyze
def base():
 plan=read(HERE/'plan.json');actual=read(HERE/'actual_zip.json')
 src=read(ROOT/'experiments/2026-12-13_spr-screen/accepted/exploration_0.json')
 pairs=[(c,p) for c,p in zip(src['checks'],src['probes']) if c['card']['variant']=='SPR'][:7]
 reports={}
 k=0
 for job in plan['jobs']:
  checks=[];probes=[]
  for card in job['cards']:
   c,p=copy.deepcopy(pairs[k]);k+=1;c['card']=card;c['scores']={card['color']:c['scores'][c['card']['color']] if card['color'] in c['scores'] else 0.5,'Red':0.5,'Blue':0.5};checks.append(c);probes.append(p)
  reports[job['id']]=dict(status='all_raw_independently_verified',actual_zip_sha256=actual['zip_sha256'],SubmissionAgent_from_actual_ZIP_bytes=True,checks=checks,probes=probes)
 return plan,reports,actual
def expect_reject(name,mut):
 plan,rep,actual=base();mut(plan,rep,actual)
 try:analyze.judge(plan,rep,actual)
 except (AssertionError,KeyError):return name
 raise SystemExit('accepted: '+name)
plan,rep,actual=base();out=analyze.judge(plan,rep,actual);assert out['verdict']=='actual_ZIP7_passed' and out['matches']==7
J1='actual_ZIP_1'
cases=[
 ('action 3s',lambda p,r,a:r[J1]['checks'][0]['max_action_seconds'].update({k:3.0 for k in r[J1]['checks'][0]['max_action_seconds']})),
 ('first action 3s',lambda p,r,a:r[J1]['checks'][1]['creation_plus_first_action'].update({k:3.2 for k in r[J1]['checks'][1]['creation_plus_first_action']})),
 ('RSS 7.5GiB',lambda p,r,a:r[J1]['checks'][2].update(peak_rss_bytes=int(7.5*1024**3))),
 ('other ZIP',lambda p,r,a:r[J1].update(actual_zip_sha256='0'*64)),
 ('not extracted',lambda p,r,a:r[J1].update(SubmissionAgent_from_actual_ZIP_bytes=False)),
 ('check failed',lambda p,r,a:r[J1]['checks'][3].update(status='failed')),
 ('probe failed',lambda p,r,a:r[J1]['probes'][3].update(status='failed')),
 ('role disagreement',lambda p,r,a:r[J1]['probes'][4].update(role_disagreement_frames=1)),
 ('over K',lambda p,r,a:r[J1]['probes'][4].update(over_K_override_frames=1)),
 ('E2 invalid',lambda p,r,a:r[J1]['probes'][5]['rules'].update(e2_invalid=1)),
 ('PD missing rows',lambda p,r,a:r[J1]['probes'][5]['rules'].update(pd_records=0)),
 ('RC no snapshot',lambda p,r,a:r[J1]['probes'][5]['rules'].update(rc_no_snapshot=1)),
 ('EVF counter missing',lambda p,r,a:r[J1]['probes'][5]['rules'].pop('evf_applied')),
 ('HG record missing',lambda p,r,a:r[J1]['probes'][1]['rules'].update(hg_records=0)),
 ('HR hold invalid',lambda p,r,a:r[J1]['probes'][2]['rules'].update(hr_hold_invalid=1)),
 ('SPR record missing',lambda p,r,a:r[J1]['probes'][3]['rules'].pop('spr_rows')),
 ('SPR rows not all rows',lambda p,r,a:r[J1]['probes'][3]['rules'].update(spr_rows=r[J1]['probes'][3]['rules']['spr_rows']+1)),
 ('HR gate beyond HG',lambda p,r,a:r[J1]['probes'][3]['rules'].update(hr_gated_rows=r[J1]['probes'][3]['rules']['hg_active_rows']+1)),
 ('L2 before switch',lambda p,r,a:r[J1]['probes'][0]['rules'].update(l2_applied_before_switch=1)),
 ('job missing',lambda p,r,a:r.pop(J1)),
 ('card order',lambda p,r,a:p['jobs'][1]['cards'].reverse()),
 ('unverified job',lambda p,r,a:r['actual_ZIP_0'].update(status='failed_all_raw_recovered')),
]
rej=[expect_reject(n,m) for n,m in cases]
print(json.dumps(dict(status='passed',accepted_mock=True,rejected=rej),ensure_ascii=False))
