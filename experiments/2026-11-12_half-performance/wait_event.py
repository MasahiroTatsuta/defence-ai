"""File-only event wait: fatal/recovery-stall errors or final export; no API/model calls."""
import json,sys,time
from pathlib import Path
from common import HERE,read
parent=Path(read(HERE/'origin.json')['qualification_root']);seen={}
while True:
 errors=[]
 for root in (parent,HERE):
  errors+=list((root/'live').glob('*error*.json'))
  for f in root.glob('comparison_runs/*/recovery_done.json'):
   if read(f).get('status')!='all_raw_independently_verified':errors.append(f)
  for f in root.glob('comparison_runs/*/recovery_error.json'):
   if not (f.parent/'recovery_done.json').exists():
    seen.setdefault(str(f),time.monotonic())
    if time.monotonic()-seen[str(f)]>=300:errors.append(f)
 if errors:
  print(json.dumps(dict(event='new_error',paths=[str(f) for f in errors])),flush=True);break
 if (HERE/'completion.json').exists():
  print(json.dumps(dict(event='all_pipeline_completed',completion=str(HERE/'completion.json'))),flush=True);break
 if '--include-native' in sys.argv and (parent/'completion.json').exists():
  print(json.dumps(dict(event='native_completed',completion=str(parent/'completion.json'))),flush=True);break
 time.sleep(10)
