"""Local file events only: new unresolved error or full stage completion."""
import json,time
from common import HERE
while True:
 errors=list((HERE/'live').glob('*error*.json'))+list(HERE.glob('comparison_runs/*/recovery_error.json'))
 for f in HERE.glob('comparison_runs/*/recovery_done.json'):
  if json.loads(f.read_text()).get('status')!='all_raw_independently_verified':errors.append(f)
 if errors:
  print(json.dumps(dict(event='new_error',paths=[str(f) for f in errors])),flush=True);break
 if (HERE/'completion.json').exists():
  print(json.dumps(dict(event='all_completed',completion=str(HERE/'completion.json'))),flush=True);break
 time.sleep(10)
