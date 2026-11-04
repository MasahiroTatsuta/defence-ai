"""片方の失敗が他版の回収を阻害しないことを確認。"""
import copy
from monitor import cycle
class Backend:
 class BudgetOrSlotUnavailable(Exception):pass
 def __init__(self):self.rows=[{'id':'old','post_monotonic':0,'remote_status':'running','all_api_recovered':False},{'id':'new','post_monotonic':0,'remote_status':'complete','all_api_recovered':False}];self.recovered=[]
 def list_attempts(self):return copy.deepcopy(self.rows)
 def poll(self,a):
  if a['id']=='old':raise ConnectionError('synthetic private url')
  return {'remote_status':a['remote_status']}
 def recover_all(self,a,status):self.recovered.append(a['id']);self.rows[1]['all_api_recovered']=True
b=Backend();r=cycle(b,301);assert r['status']=='attention_required' and b.recovered==['new'] and b.rows[1]['all_api_recovered']
assert 'synthetic private url' not in str(r)
assert r['problems'][0]['site'][-1]['function']=='poll' and r['problems'][0]['site'][-1]['line']>0
class Deferred:
 class BudgetOrSlotUnavailable(Exception):pass
 def __init__(self):self.polled=False
 def list_attempts(self):return [{'id':'old','post_monotonic':0,'retry_not_before_monotonic':600}]
 def poll(self,a):self.polled=True;return {'remote_status':'not_found','last_saved_progress_monotonic':0}
 def preserve_snapshot_and_post_lock(self,a):raise AssertionError('retry was not deferred')
d=Deferred();assert cycle(d,400)['status']=='monitoring' and d.polled
class ArrivedDuringPoll(Deferred):
 def poll(self,a):return {'remote_status':'running','last_saved_progress_monotonic':401}
fresh=ArrivedDuringPoll();assert cycle(fresh,400)=={'status':'monitoring','notify':False}
print('monitor: one connection error does not block other terminal recovery')
