"""Source先行CPU版を連続監視。全終端・全回収か新未解決エラー時だけ出力。"""
import json,sys,time,subprocess,os
from pathlib import Path
from common import HERE,read,save,stamp
from backend import Backend
from monitor import cycle
import source_dispatcher

def select_source(attempts):
 successful=[read(Path(a['id'])/'source_gate.json') for a in attempts if (Path(a['id'])/'source_gate.json').exists()]
 target=read(source_dispatcher.SRC/'source_input_reference.json')['archive']['sha256']
 preferred=[g for g in successful if g.get('source_archive_sha256')==target]
 return (preferred or successful or [None])[0]

def main(*,keep_awake=True):
 backend=Backend()
 awake=subprocess.Popen(['caffeinate','-dimsu','-w',str(os.getpid())]) if keep_awake and sys.platform=='darwin' else None
 try:
  if not backend.list_attempts():
   try:source_dispatcher.start()
   except Exception:
    # POST受付不明でもlockがあれば監視を継続する。
    if not backend.list_attempts():raise
  last_notice=None
  while True:
   try:
    r=cycle(backend,time.monotonic())
    for a in backend.list_attempts():
     p=Path(a['id'])/'job01/acceptance_unknown.json'
     if p.exists() and a.get('remote_status')=='not_found':
      receipt=read(p)
      backend.notify_once({'status':'attention_required','reason':'post_acceptance_unknown_status_404','slug':a['slug'],'post_http_code':receipt.get('http_code')})
    if r['notify']:
     reason=json.dumps(r,sort_keys=True)
     if reason!=last_notice:backend.notify_once(r);last_notice=reason
     if r['status']=='all_terminal_and_recovered':
      attempts=sorted(backend.list_attempts(),key=lambda a:(Path(a['id'])/'job01/post_once.lock').read_text())
      selected=select_source(attempts)
      if selected:
       gate=HERE/'source_gate.json'
       if gate.exists() and read(gate)!=selected:raise ValueError('existing Source gate differs')
       if not gate.exists():save(gate,selected)
       print(json.dumps({'status':'source_verified_gpu_not_started','kernel_ref':selected['kernel_ref'],'at':stamp()},ensure_ascii=False),flush=True)
      else:print(json.dumps({'status':'source_failed_all_originals_recovered','at':stamp()},ensure_ascii=False),flush=True)
      return
   except (KeyboardInterrupt,SystemExit):raise
   except Exception as exc:
    r={'status':'attention_required','reason_type':type(exc).__name__};reason=json.dumps(r,sort_keys=True)
    if reason!=last_notice:backend.notify_once(r);last_notice=reason
   time.sleep(30)
 finally:
  backend.close()
  if awake:awake.terminate();awake.wait()
if __name__=='__main__':main()
