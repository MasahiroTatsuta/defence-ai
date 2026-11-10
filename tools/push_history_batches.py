#!/usr/bin/env python3
"""大きな未送信履歴を通常のfast-forward pushで分割同期。既定は計画だけ。"""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parents[1]

def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()
def save(path,data):
 temporary=path.with_name(path.name+'.saving');temporary.write_text(json.dumps(data,indent=2)+'\n');temporary.replace(path)
def volume(base,target):
 objects=subprocess.Popen(['git','rev-list','--objects','--no-object-names',base+'..'+target],cwd=ROOT,stdout=subprocess.PIPE)
 result=subprocess.run(['git','cat-file','--batch-check=%(objecttype) %(objectsize)'],cwd=ROOT,stdin=objects.stdout,stdout=subprocess.PIPE,text=True,check=True)
 objects.stdout.close();assert objects.wait()==0
 return sum(int(line.split()[1]) for line in result.stdout.splitlines() if line.startswith('blob '))

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--remote',default='origin');parser.add_argument('--branch',default='main');parser.add_argument('--execute',action='store_true')
 parser.add_argument('--receipt-dir',type=Path,required=True);parser.add_argument('--max-mib',type=int,default=512)
 args=parser.parse_args();folder=args.receipt_dir.resolve();folder.mkdir(parents=True,exist_ok=True)
 base=git('rev-parse',args.remote+'/'+args.branch);head=git('rev-parse','HEAD')
 assert subprocess.run(['git','merge-base','--is-ancestor',base,head],cwd=ROOT).returncode==0,'remote is not an ancestor; fetch and review before proceeding'
 commits=git('rev-list','--first-parent','--reverse',base+'..'+head).splitlines();batches=[];previous=base;offset=0;limit=args.max_mib*1024**2
 while offset<len(commits):
  count=min(100,len(commits)-offset)
  while True:
   target=commits[offset+count-1];size=volume(previous,target)
   if size<=limit:break
   assert count>1,f'single commit {target} has {size} uncompressed bytes above safe limit {limit}; no rewriting/force performed'
   count=max(1,count//2)
  batches.append(dict(base=previous,target=target,commits=count,uncompressed_blob_bytes=size));previous=target;offset+=count
 plan=dict(base=base,target=head,batches=batches,execute=args.execute,force_push=False,mirror_push=False,history_rewritten=False)
 save(folder/'push_plan.json',plan)
 if not args.execute:
  print(json.dumps(dict(status='planned',commits=len(commits),batches=len(batches),max_uncompressed_bytes=max((b['uncompressed_blob_bytes'] for b in batches),default=0))));return
 receipt=dict(status='running',started_utc=datetime.now(timezone.utc).isoformat(),target=head,batches=[])
 save(folder/'push_receipt.json',receipt)
 try:
  remote=git('ls-remote',args.remote,'refs/heads/'+args.branch).split()[0]
  assert remote==base,'remote changed since fetch; no force performed'
  for index,batch in enumerate(batches):
   # Keep the individual Git output locally; status notifications only on error/completion.
   with (folder/f'push_{index+1:03d}.log').open('wb') as log:
    result=subprocess.run(['git','-c','gc.auto=0','-c','pack.threads=2','-c','pack.windowMemory=128m','-c','pack.deltaCacheSize=64m','push','--porcelain',args.remote,batch['target']+':refs/heads/'+args.branch],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
   assert result.returncode==0,'push failed; see local log; previously completed batches retained'
   receipt['batches'].append(dict(batch,completed_utc=datetime.now(timezone.utc).isoformat()));save(folder/'push_receipt.json',receipt)
   if index+1<len(batches):time.sleep(10)
  remote=git('ls-remote',args.remote,'refs/heads/'+args.branch).split()[0]
  assert remote==head,'remote HEAD verification failed'
  receipt.update(status='all_synced',remote_verified_sha=remote,completed_utc=datetime.now(timezone.utc).isoformat());save(folder/'push_receipt.json',receipt)
  print(json.dumps(dict(event='all_synced',sha=head,batches=len(batches))),flush=True)
 except BaseException as exc:
  receipt.update(status='attention_required',error_type=type(exc).__name__,at=datetime.now(timezone.utc).isoformat());save(folder/'push_receipt.json',receipt)
  print(json.dumps(dict(event='attention_required',error_type=type(exc).__name__,completed_batches=len(receipt['batches']))),flush=True);raise

if __name__=='__main__':main()
