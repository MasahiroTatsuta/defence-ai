import json,tempfile
from pathlib import Path
import restart_policy as p
def save(q,v):q.parent.mkdir(parents=True,exist_ok=True);q.write_text(json.dumps(v))
with tempfile.TemporaryDirectory() as d:
 p.HERE=Path(d);assert not p.delegated_names()
 pins={}
 for name in p.NAMES:
  a=p.HERE/'runs'/name;slug=name.removeprefix('source_');nb={'cells':[]}
  values={'notebook.ipynb':nb,'spec.json':{},'job01/execution.json':{'kind':'sources','slug':slug},'job01/request.json':{'enableGpu':False,'enableTpu':False,'slug':p.OWNER+'/'+slug,'text':json.dumps(nb,ensure_ascii=False)},'job01/post_once.lock':{},'job01/acceptance_unknown.json':{}}
  for n,v in values.items():save(a/n,v)
  pins[name]={n:p.sha(a/n) for n in p.FILES}
 receipt={'schema':'pmix-fresh-id-restart-v1','user_no_active_events':True,'detached_cpu':pins,'anonymous_idle_count':2,'idle_listing_keys':[['owner/old',1,'then']]}
 save(p.HERE/'fresh_id_restart.json',receipt)
 assert p.delegated_names()==set(p.NAMES)
 assert p.baseline_idle({'ref':'owner/old','currentVersionNumber':1,'lastRunTime':'then'})
 assert not p.baseline_idle({'ref':'owner/old','currentVersionNumber':2,'lastRunTime':'then'})
 row={'id':0,'ref':'','currentVersionNumber':0,'hasEnableGpu':False,'hasEnableTpu':False,'hasCurrentVersionNumber':False};assert p.anonymous_idle([row,row]) and not p.anonymous_idle([row,row,row])
 assert not p.anonymous_idle([row,dict(row,hasEnableGpu=True)])
 # 12/08 addendum：匿名行3つは、ユーザー確認の記録があり、どれも一度も実行されていない印のときだけ空き。4つ目・別の形・記録なしは実行中と数える
 ghost=dict(row,title='[Private Notebook]',lastRunTime='2010-04-01T00:00:00Z');assert not p.anonymous_idle([ghost]*3)
 save(p.HERE/p.ADDENDUM,{'schema':'pmix-anonymous-idle-addendum-v1','user_confirmed_running':['defence-ai-pdy13','defence-ai-pdy14'],'anonymous_idle_count':3,'never_run_sentinel':'2010-04-01T00:00:00Z'})
 assert p.anonymous_idle([ghost]*3) and p.anonymous_idle([ghost]*2) and not p.anonymous_idle([ghost]*4)
 assert not p.anonymous_idle([ghost,ghost,dict(ghost,lastRunTime='2026-12-08T00:00:00Z')]) and not p.anonymous_idle([ghost,ghost,dict(ghost,hasEnableGpu=True)])
 save(p.HERE/p.ADDENDUM,{'schema':'pmix-anonymous-idle-addendum-v1','user_confirmed_running':['x'],'anonymous_idle_count':3,'never_run_sentinel':'2010-04-01T00:00:00Z'})
 try:p.anonymous_idle([ghost]*3);raise AssertionError('invalid addendum accepted')
 except ValueError:pass
 (p.HERE/p.ADDENDUM).unlink()
 # 12/09 addendum2：匿名行4つは、ユーザー確認（lcy1 だけ）の記録があるときだけ空き。5つは実行中と数える
 save(p.HERE/p.ADDENDUM2,{'schema':'pmix-anonymous-idle-addendum-v1','user_confirmed_running':['defence-ai-lcy1'],'anonymous_idle_count':4,'never_run_sentinel':'2010-04-01T00:00:00Z'})
 assert p.anonymous_idle([ghost]*4) and not p.anonymous_idle([ghost]*5)
 save(p.HERE/p.ADDENDUM2,{'schema':'pmix-anonymous-idle-addendum-v1','user_confirmed_running':['x'],'anonymous_idle_count':4,'never_run_sentinel':'2010-04-01T00:00:00Z'})
 try:p.anonymous_idle([ghost]*4);raise AssertionError('invalid addendum2 accepted')
 except ValueError:pass
 (p.HERE/p.ADDENDUM2).unlink()
 # 12/14 addendum3：匿名行5つは、ユーザー確認（実行中0件）の記録があるときだけ空き。6つは実行中と数える
 assert not p.anonymous_idle([ghost]*5)
 save(p.HERE/p.ADDENDUM3,{'schema':'pmix-anonymous-idle-addendum-v1','user_confirmed_running':[],'anonymous_idle_count':5,'never_run_sentinel':'2010-04-01T00:00:00Z'})
 assert p.anonymous_idle([ghost]*5) and not p.anonymous_idle([ghost]*6) and not p.anonymous_idle([ghost]*4+[dict(ghost,lastRunTime='2026-12-13T00:00:00Z')])
 save(p.HERE/p.ADDENDUM3,{'schema':'pmix-anonymous-idle-addendum-v1','user_confirmed_running':['x'],'anonymous_idle_count':5,'never_run_sentinel':'2010-04-01T00:00:00Z'})
 try:p.anonymous_idle([ghost]*5);raise AssertionError('invalid addendum3 accepted')
 except ValueError:pass
 (p.HERE/p.ADDENDUM3).unlink()
 # 12/14 一般化：記録があれば、一度も実行されていない印の匿名行は何個でも空き。別の形が1つでもあれば実行中、記録が不正なら拒否
 assert not p.anonymous_idle([ghost]*6)
 save(p.HERE/p.GENERAL,{'schema':'pmix-anonymous-idle-general-v1','user_confirmed_running':[],'never_run_sentinel':'2010-04-01T00:00:00Z'})
 assert p.anonymous_idle([ghost]*6) and p.anonymous_idle([ghost]*9) and p.anonymous_idle([])
 assert not p.anonymous_idle([ghost]*6+[dict(ghost,lastRunTime='2026-12-14T00:00:00Z')]) and not p.anonymous_idle([ghost]*6+[dict(ghost,hasEnableGpu=True)])
 save(p.HERE/p.GENERAL,{'schema':'pmix-anonymous-idle-general-v1','user_confirmed_running':['x'],'never_run_sentinel':'2010-04-01T00:00:00Z'})
 try:p.anonymous_idle([ghost]*6);raise AssertionError('invalid general record accepted')
 except ValueError:pass
 (p.HERE/p.GENERAL).unlink()
 ledger={'bookings':[{'execution':str(p.HERE/'runs'/p.NAMES[0]/'job01/execution.json')},{'execution':str(p.HERE/'runs/new_gpu/job01/execution.json')}]}
 assert len(p.accounted_bookings(ledger))==1
 a=p.HERE/'runs'/p.NAMES[0];save(a/'job01/request.json',{'enableGpu':True})
 try:p.policy();raise AssertionError('changed original accepted')
 except ValueError:pass
print('fresh-ID policy: pinned CPU originals delegated; new GPU retained; changed original/new listing not exempted')

