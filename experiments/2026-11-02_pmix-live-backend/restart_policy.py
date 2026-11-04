"""ユーザーの新ID再開指示に基づき、旧CPUの未解決原本を別監視へ委譲する。"""
import json,subprocess
from pathlib import Path
from common import HERE,OWNER,read,sha
NAMES=('source_defence-ai494','source_defence-ai495')
FILES=('notebook.ipynb','spec.json','job01/execution.json','job01/request.json','job01/post_once.lock','job01/acceptance_unknown.json')

def policy(root=None):
 root=Path(root) if root is not None else HERE
 path=root/'fresh_id_restart.json'
 if not path.exists():return None
 p=read(path)
 if p.get('schema')!='pmix-fresh-id-restart-v1' or p.get('user_no_active_events') is not True or set(p.get('detached_cpu',{}))!=set(NAMES):raise ValueError('invalid fresh-ID restart authorization')
 for name in NAMES:
  a=root/'runs'/name
  for f in FILES:
   if p['detached_cpu'][name].get(f)!=sha(a/f):raise ValueError('detached CPU original changed')
  e=read(a/'job01/execution.json');req=read(a/'job01/request.json')
  if e.get('kind')!='sources' or req.get('enableGpu') is not False or req.get('enableTpu') is not False or req.get('slug')!=OWNER+'/'+e['slug'] or req.get('text')!=json.dumps(read(a/'notebook.ipynb'),ensure_ascii=False):raise ValueError('detached original is not pinned CPU Source')
 return p

def delegated_names(root=None):
 p=policy(root)
 return set(p['detached_cpu']) if p else set()

def require_watcher(root=None):
 root=Path(root) if root is not None else HERE
 p=policy(root)
 if not p:raise ValueError('restart policy missing')
 states=[read(root/'runs'/n/'watch_state.json') for n in NAMES]
 if all(s.get('remote_status') in ('complete','error','cancelAcknowledged') and s.get('all_api_recovered') is True for s in states):return
 pid=int((root/'detached_cpu_watch.pid').read_text())
 cmd=subprocess.check_output(['ps','-p',str(pid),'-o','command='],text=True,timeout=5)
 if 'watch_detached_cpu.py' not in cmd:raise ValueError('detached CPU monitor missing')

def accounted_paths(root=None):
 names=delegated_names(root)
 return [p for p in sorted(((root or HERE)/'runs').glob('*/job01/execution.json')) if p.parents[1].name not in names]

def accounted_bookings(ledger,root=None):
 names=delegated_names(root)
 if not names:return ledger['bookings']
 return [b for b in ledger['bookings'] if Path(b['execution']).parents[1].name not in names]

def baseline_idle(row,root=None,*,receipt=None):
 p=receipt if receipt is not None else policy(root)
 if not p:return False
 return [row.get('ref'),row.get('currentVersionNumber'),row.get('lastRunTime')] in p['idle_listing_keys']

def anonymous_idle(rows,root=None,*,receipt=None):
 p=receipt if receipt is not None else policy(root)
 if not p:return False
 empty=[x for x in rows if x.get('id')==0 and x.get('ref')=='' and x.get('currentVersionNumber')==0]
 return len(empty)==p.get('anonymous_idle_count') and all(x.get('hasEnableGpu') is False and x.get('hasCurrentVersionNumber') is False and x.get('hasEnableTpu') is False for x in empty)
