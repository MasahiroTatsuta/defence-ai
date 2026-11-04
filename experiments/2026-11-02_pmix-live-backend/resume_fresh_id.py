"""事前照合によるrelease固定を待ち、新IDのPOSTから全回収まで継続。"""
import json,sys,time,traceback
from common import HERE,save,stamp
from restart_policy import policy,require_watcher
import pipeline_supervisor
def main():
 if not policy(HERE):raise ValueError('fresh-ID policy missing')
 require_watcher(HERE)
 deadline=time.monotonic()+900
 while not (HERE/'release.json').is_file():
  if time.monotonic()>=deadline:raise TimeoutError('release preparation did not complete within 900 seconds')
  time.sleep(1)
 pipeline_supervisor.main()
if __name__=='__main__':
 try:main()
 except Exception as exc:
  frames=[{'file':f.filename,'function':f.name,'line':f.lineno} for f in traceback.extract_tb(exc.__traceback__)]
  failure={'status':'attention_required','stage':'fresh_id_pipeline','error_type':type(exc).__name__,'frames':frames,'at':stamp()}
  save(HERE/'fresh_id_failure.json',failure)
  print(json.dumps(failure),flush=True)
  sys.exit(1)
