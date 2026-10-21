"""Kaggle実行条件の読取専用スナップショット。POST/起動・停止なし。"""
from datetime import datetime,timezone
import json,shutil,sys,time,urllib.error
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1];PRIMARY=ROOT/'experiments/2026-10-21_r0-primary'
sys.path.insert(0,str(PRIMARY))
import launch
from common import save,sha

def main():
 spec=json.loads((PRIMARY/'campaign.json').read_text());launch.frozen()
 snapshot=HERE/'live';snapshot.mkdir(exist_ok=True)
 assert not (HERE/'live_conditions.json').exists(),'preserve earlier snapshot; use a new review directory for a new live audit'
 shutil.copyfile(PRIMARY/'terminal_cache.json',HERE/'terminal_cache.json')
 report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),read_only=True,post_performed=0,actual_run_not_authorized_by_this_review=True,active_sessions=None,inputs=[],dataset=None,primary_snapshot_sha256=sha(PRIMARY/'completion.json'))
 original_here=launch.HERE;launch.HERE=HERE
 try:
  credential=launch.token();rows,active=launch.live_slots(credential,snapshot);report.update(owner_kernel_rows=len(rows),active_sessions=active,available_of_five=max(0,5-len(active)))
  for ref in spec['kernel_inputs']:
   time.sleep(1.2)
   pulled=launch.get(launch.API+'/kernels/pull?'+launch.query(ref.split('/')[-1]),credential);meta=pulled['metadata'];assert meta['currentVersionNumber']==1
   if ref==spec['kernel_inputs'][0]:assert meta['dockerImage']==spec['docker_image']
   save(snapshot/(ref.split('/')[-1]+'_metadata.json'),meta)
   time.sleep(1.2);status=launch.input_status(spec,ref,credential,snapshot)
   report['inputs'].append(dict(ref=ref,version=meta['currentVersionNumber'],saved_input_status=status['status']))
  time.sleep(1.2)
  datasets=launch.listing('datasets',credential,snapshot);entry,=[x for x in datasets if x['ref']==spec['dataset_input']];assert entry['currentVersionNumber']==1 and entry['isPrivate']
  time.sleep(1.2);status=launch.get(launch.API+'/datasets/status/'+spec['dataset_input'],credential);assert (status if isinstance(status,str) else status.get('status'))=='ready'
  report.update(dataset=dict(ref=spec['dataset_input'],version=1,status=status),status='read_only_live_conditions_verified_at_snapshot')
 except urllib.error.HTTPError as exc:
  report.update(status='live_check_incomplete_do_not_launch',http_code=exc.code,retry_after_seconds=exc.headers.get('Retry-After'),reason='preserve response constraint; no automatic repeated requests in readiness-only review')
 except (OSError,ValueError,AssertionError) as exc:
  report.update(status='live_check_incomplete_do_not_launch',reason=type(exc).__name__+': '+str(exc))
 finally:
  launch.HERE=original_here;report['finished_at_utc']=datetime.now(timezone.utc).isoformat();save(HERE/'live_conditions.json',report)
 print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
