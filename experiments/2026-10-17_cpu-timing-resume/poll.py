from pathlib import Path
import json,os
from datetime import datetime,timezone
p=Path(__file__).with_name('watch_state.json')
s=json.loads(p.read_text());alive=True
try:os.kill(s['pid'],0)
except ProcessLookupError:alive=False
age=(datetime.now(timezone.utc)-datetime.fromisoformat(s.get('last_observed_utc',s['started_utc']))).total_seconds()
r=dict(state=s['status'],alive=alive,completed=s['completed_jobs'],active=s['active_jobs'],failed=s['failed_jobs'],age=round(age))
print(json.dumps(r))
if not alive and s['status'] not in ('complete','failed'):raise SystemExit(1)
if age>180 and s['status']=='monitoring':raise SystemExit(2)
