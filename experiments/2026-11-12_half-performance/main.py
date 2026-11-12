"""CPU resource -> fixed exploration -> gated confirmation -> actualZIP7."""
import fcntl,os,subprocess,sys
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp,verified_tls
from phases import phase
from comparison_statistics import reforecast,evaluate

def main():
 verified_tls()
 if not os.environ.get('SSL_CERT_FILE'):os.environ['SSL_CERT_FILE']=str(ROOT/'.venv/lib/python3.10/site-packages/certifi/cacert.pem')
 gate=read(HERE/'safety.json');assert gate['status']=='passed_before_first_POST'
 for name,digest in gate['files_sha256'].items():assert sha(HERE/name)==digest,name
 assert not (HERE/'comparison_release.json').exists()
 save(HERE/'comparison_release.json',dict(at=stamp(),files_sha256=gate['files_sha256']))
 awake=subprocess.Popen(['caffeinate','-i','-w',str(os.getpid())]) if sys.platform=='darwin' else None
 try:
  reports,_=phase('resource');forecast=reforecast(reports);selected='R0'
  if forecast['performance_launch_ready']:
   _,rows=phase('exploration');exploration=evaluate(rows,'exploration');save(HERE/'exploration_gate.json',exploration)
   if exploration['passed']:
    save(HERE/'confirmation_candidate_lock.json',dict(candidate_sha256=read(HERE/'candidate_binding.json')['zip_sha256'],exploration_gate_sha256=sha(HERE/'exploration_gate.json'),at=stamp()))
    _,rows=phase('confirmation');confirmation=evaluate(rows,'confirmation');save(HERE/'confirmation_gate.json',confirmation)
    if confirmation['passed']:selected='SwitchResidual'
  save(HERE/'selection.json',dict(status='fixed_selection_before_actualZIP',selected=selected,at=stamp(),candidate_sha256=read(HERE/'candidate_binding.json')['zip_sha256'],reason='both independent stages passed' if selected=='SwitchResidual' else 'candidate did not pass every required resource/performance gate'))
  phase('selected_ZIP')
  from finalize import finalize
  finalize()
 finally:
  if awake:awake.terminate()

if __name__=='__main__':
 with (HERE/'main.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  try:main()
  except BaseException as exc:
   from bootstrap_control import failure_details
   save(HERE/'live/error.json',failure_details(exc));raise
