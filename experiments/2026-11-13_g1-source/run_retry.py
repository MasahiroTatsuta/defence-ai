"""全回収済みSource654を保持して、予約済み1回だけの修正版CPU契約検査を開始。"""
from common import HERE,read,save,stamp,verified_tls
from launch import post
from control import main
import fcntl

if __name__=='__main__':
 verified_tls()
 with (HERE/'controller.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  old=HERE/'runs/source_01';assert read(old/'recovery_done.json')['status']=='failed_all_raw_recovered'
  assert not list((HERE/'runs').glob('*_02/job01/post_once.lock'))
  attempt=post(read(HERE/'plan.json')['jobs'][0],2)
  save(old/'resolution.json',dict(status='fixed_source_retry_started',at=stamp(),retry_attempt=str(attempt),fix_receipt='revision2_fix.json',failed_original_not_counted_as_success=True))
  main()
