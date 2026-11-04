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
 ledger={'bookings':[{'execution':str(p.HERE/'runs'/p.NAMES[0]/'job01/execution.json')},{'execution':str(p.HERE/'runs/new_gpu/job01/execution.json')}]}
 assert len(p.accounted_bookings(ledger))==1
 a=p.HERE/'runs'/p.NAMES[0];save(a/'job01/request.json',{'enableGpu':True})
 try:p.policy();raise AssertionError('changed original accepted')
 except ValueError:pass
print('fresh-ID policy: pinned CPU originals delegated; new GPU retained; changed original/new listing not exempted')
