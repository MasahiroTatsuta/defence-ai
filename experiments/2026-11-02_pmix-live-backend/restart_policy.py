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

ADDENDUM='anonymous_idle_addendum_20261208.json'
ADDENDUM2='anonymous_idle_addendum_20261209.json'
ADDENDUM3='anonymous_idle_addendum_20261214.json'
# ユーザーが確かめた「実行中の件数」と、そのとき一覧にあった匿名行の数（どれも一度も実行されていない印）
GENERAL='anonymous_idle_general_20261214.json'   # 12/14 ユーザー「今後も一般化」：一度も実行されていない印の匿名行は数に関係なく空き
ADDENDA={ADDENDUM:(['defence-ai-pdy13','defence-ai-pdy14'],3),ADDENDUM2:(['defence-ai-lcy1'],4),ADDENDUM3:([],5)}

def anonymous_addenda(root=None):
 """2026-12-08 ユーザー確認（実行中は pdy13・pdy14 の2件だけ）のとき匿名行3つ。2026-12-09 ユーザー確認（「lcy1しかkaggleで回っていません」）のとき匿名行4つ。2026-12-14 ユーザー確認（実行中0件）のとき匿名行5つ。
 匿名行の数がどれかの記録と同じで、どれも一度も実行されていない印（title '[Private Notebook]'・lastRunTime が既定値）なら空きと扱う。記録より多い・別の形の行は従来どおり実行中と数える。"""
 out=[]
 for name,(running,count) in ADDENDA.items():
  path=(Path(root) if root is not None else HERE)/name
  if not path.exists():continue
  a=read(path)
  if a.get('schema')!='pmix-anonymous-idle-addendum-v1' or a.get('user_confirmed_running')!=running or a.get('anonymous_idle_count')!=count or not a.get('never_run_sentinel'):
   raise ValueError('invalid anonymous idle addendum '+name)
  out.append(a)
 return out

def anonymous_addendum(root=None):
 a=anonymous_addenda(root)
 return a[0] if a else None

def anonymous_idle(rows,root=None,*,receipt=None):
 p=receipt if receipt is not None else policy(root)
 if not p:return False
 empty=[x for x in rows if x.get('id')==0 and x.get('ref')=='' and x.get('currentVersionNumber')==0]
 if not all(x.get('hasEnableGpu') is False and x.get('hasCurrentVersionNumber') is False and x.get('hasEnableTpu') is False for x in empty):return False
 if len(empty)==p.get('anonymous_idle_count'):return True
 ghosts=all(x.get('title')=='[Private Notebook]' and x.get('lastRunTime')=='2010-04-01T00:00:00Z' for x in empty)
 g=(Path(root) if root is not None else HERE)/GENERAL
 if g.exists():
  a=read(g)
  if a.get('schema')!='pmix-anonymous-idle-general-v1' or a.get('user_confirmed_running')!=[] or a.get('never_run_sentinel')!='2010-04-01T00:00:00Z':raise ValueError('invalid general anonymous idle record')
  if ghosts:return True
 return any(len(empty)==a['anonymous_idle_count'] and all(x.get('title')=='[Private Notebook]' and x.get('lastRunTime')==a['never_run_sentinel'] for x in empty) for a in anonymous_addenda(root))
