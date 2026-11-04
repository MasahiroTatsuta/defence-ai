"""失敗した初回も監査し、同条件retryの完了版だけを候補にする。"""
import json,sys,tempfile,types
from pathlib import Path
import run_gates
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v))
with tempfile.TemporaryDirectory() as d:
 live=Path(d)/'live';base=live/'runs';old=base/'initial_defence-ai500';new=base/'retry_defence-ai501'
 for p,slug,extra in ((old,'defence-ai500',{}),(new,'defence-ai501',{'retry_of':'runs/initial_defence-ai500'})):
  write(p/'job01/execution.json',dict(role='Ctrain',slug=slug,version=1,**extra));write(p/'audit_spec.json',{'kernel_ref':'masahirotatsuta/'+slug,'version':1});(p/'job01/post_once.lock').write_text('2026-11-02T00:00:00+00:00\n')
 entry={'attempt':old.name,'execution_sha256':run_gates.sha(old/'job01/execution.json'),'audit_spec_sha256':run_gates.sha(old/'audit_spec.json'),'output_relative':'files/out'}
 checked=[];snapshots=[];audited=[]
 modules={name:sys.modules.get(name) for name in ('dispatcher','backend','settle_pair')}
 sys.modules['dispatcher']=types.SimpleNamespace(release_check=lambda attempt:checked.append(Path(attempt).name))
 class Backend:
  def preserve_snapshot_and_post_lock(self,a):snapshots.append(Path(a['id']).name)
 sys.modules['backend']=types.SimpleNamespace(Backend=Backend)
 def audit(attempt,api,**kwargs):
  name=Path(attempt).name;audited.append(name);return {'remote_status':'error' if name==old.name else 'complete','inventory_sha256':'inventory-'+name}
 sys.modules['settle_pair']=types.SimpleNamespace(audit_attempt=audit)
 try:
  result=run_gates._jobs_for_role(base,entry,'Ctrain',lambda ref:None)
  assert len(result)==1 and result[0]['attempt']==new.name and checked==[old.name,new.name] and audited==checked and snapshots==[old.name]
  sys.modules['settle_pair']=types.SimpleNamespace(audit_attempt=lambda *a,**kw:{'remote_status':'error','inventory_sha256':'failed'})
  try:run_gates._jobs_for_role(base,entry,'Ctrain',lambda ref:None);raise AssertionError('failed attempts counted as completion')
  except ValueError:pass
 finally:
  for name,module in modules.items():
   if module is None:sys.modules.pop(name,None)
   else:sys.modules[name]=module
def validator(jobs):
 if jobs['Ctrain']['attempt']=='bad':raise ValueError('synthetic native failure')
 return {'status':'passed'}
result,selected=run_gates.select_combination({'Ctrain':[{'attempt':'bad'},{'attempt':'good'}],'Pmix':[{'attempt':'peer'}]},('Ctrain','Pmix'),validator)
assert result['status']=='passed' and selected['Ctrain']['attempt']=='good'
try:run_gates.select_combination({'Ctrain':[{'attempt':'bad'}],'Pmix':[{'attempt':'peer'}]},('Ctrain','Pmix'),validator);raise AssertionError('failed candidates accepted')
except ValueError:pass
print('retry gate: old original audited, snapshot retained, only completed same-condition retry selected')
