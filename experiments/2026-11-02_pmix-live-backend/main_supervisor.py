"""全4群からmain2群のPOST・イベント監視・全回収・独立検査・精算。"""
import json,os,subprocess,sys
from common import HERE,save,stamp
import main_pair,prepare_main,settle_main
from error_site import error_site
def main():
 awake=subprocess.Popen(['caffeinate','-dimsu','-w',str(os.getpid())]) if sys.platform=='darwin' else None
 try:
  intent=HERE/'main_pair_reservation.json';locks=lambda:set((HERE/'runs').glob('main_*/job01/post_once.lock'))
  if intent.exists():
   if not locks():raise RuntimeError('main reserved without POST; inspection required')
   main_pair.monitor_and_gate()
  else:
   if not (HERE/'main_release.json').exists():prepare_main.build()
   before=locks();failure=None
   try:
    posted=main_pair.post_pair()
    if not posted:raise RuntimeError('main POST produced no attempts')
   except Exception as exc:failure=exc
   if locks()-before:main_pair.monitor_and_gate()
   if failure is not None:raise failure
  proof=settle_main.settle()
  result={'status':'main_recovered_verified_and_settled','main_gate_sha256':proof['main_gate_sha256'],'reported_gpu_usage_seconds':proof['reported_gpu_usage_seconds'],'performance_samples_added':0,'at':stamp()}
  save(HERE/'main_completion.json',result);print(json.dumps(result),flush=True)
 finally:
  if awake:awake.terminate();awake.wait()
if __name__=='__main__':
 try:main()
 except Exception as exc:
  result={'status':'attention_required','stage':'main_supervisor','error_type':type(exc).__name__,'site':error_site(exc),'at':stamp()}
  # ReservationError本文は固定したローカル検査文のみであり、URL/認証値を記録しない。
  from kaggle_nb.gpu_reservation import ReservationError
  if isinstance(exc,ReservationError) and not any(x in str(exc).lower() for x in ('http','token','secret','bearer')):result['reason']=str(exc)
  save(HERE/'main_failure.json',result);print(json.dumps(result),flush=True);sys.exit(1)
