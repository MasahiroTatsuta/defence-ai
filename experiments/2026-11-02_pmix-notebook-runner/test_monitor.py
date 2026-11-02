"""イベントと失敗を注入し、旧版も終端/全回収まで残ることを確認。"""
import copy
from monitor import cycle
class Backend:
 class BudgetOrSlotUnavailable(Exception):pass
 def __init__(self,block=False):self.rows=[{'id':'old','post_monotonic':0,'remote_status':'running','all_api_recovered':False}];self.block=block;self.events=[]
 def list_attempts(self):return copy.deepcopy(self.rows)
 def poll(self,a):self.events.append('poll:'+a['id']);return {'remote_status':a['remote_status']}
 def preserve_snapshot_and_post_lock(self,a):self.events.append('preserve:'+a['id'])
 def reserve_and_repost_same_conditions(self,a):
  if self.block:raise self.BudgetOrSlotUnavailable('budget')
  self.events.append('repost:'+a['id']);self.rows[0]['retry_dispatched']=True;self.rows.append({'id':'new','post_monotonic':300,'remote_status':'running','all_api_recovered':False})
 def record_retry_blocked(self,a,reason):self.events.append('blocked:'+a['id']);next(x for x in self.rows if x['id']==a['id'])['retry_blocked']=True
 def recover_all(self,a,status):self.events.append('recover:'+a['id']);next(x for x in self.rows if x['id']==a['id'])['all_api_recovered']=True
b=Backend();assert cycle(b,299)['status']=='monitoring' and 'repost:old' not in b.events
assert cycle(b,300)['status']=='monitoring' and b.events[-2:]==['preserve:old','repost:old']
b.rows[0]['remote_status']='complete';assert cycle(b,301)['status']=='monitoring' and b.rows[0]['all_api_recovered'] and not b.rows[1]['all_api_recovered']
b.rows[1]['remote_status']='error';assert cycle(b,302)['status']=='all_terminal_and_recovered' and b.rows[1]['all_api_recovered']
b=Backend(True);assert cycle(b,300)['status']=='attention_required' and b.events[-2:]==['preserve:old','blocked:old']
print('PASS: 300s, preserve before retry, old+new recovery, budget stop')

n=len(b.events);cycle(b,330);assert 'preserve:old' not in b.events[n:]
