"""Codex同セッション待機用。監視の生存/鮮度を確認し、状態だけ表示する。"""
from pathlib import Path
import json,os
from datetime import datetime,timezone
base=Path(__file__).resolve().parents[2]
current=json.loads((base/'experiments/2026-10-17_pool-watch/current.json').read_text())
runtime=base/current['runtime']
state=json.loads((runtime/'watch_state.json').read_text())
alive=True
try:os.kill(state['pid'],0)
except ProcessLookupError:alive=False
checked=state.get('checked_at',state['started_utc'])
age=(datetime.now(timezone.utc)-datetime.fromisoformat(checked)).total_seconds()
print(json.dumps(dict(utc=datetime.now(timezone.utc).strftime('%H:%M:%S'),state=state['status'],kernel=state.get('kernel_status'),alive=alive,age=round(age)),separators=(',',':')))
if state['status'] not in ('watching','recovering'):
    print(json.dumps(state,ensure_ascii=False))
elif not alive or age>120:raise RuntimeError('monitor died or became stale; inspect before waiting')
