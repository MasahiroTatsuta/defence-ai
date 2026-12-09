"""Shared recovery utilities only; no launcher in this module."""
from datetime import datetime,timezone
from pathlib import Path
import traceback
from common import read,stamp
TERMINAL={'complete','error','cancelAcknowledged'}
def failure_details(exc):
 return dict(error_type=type(exc).__name__,at=stamp(),frames=[dict(file=Path(f.filename).name,line=f.lineno,function=f.name) for f in traceback.extract_tb(exc.__traceback__)])
def total(path):return sum(p.stat().st_size for p in Path(path).rglob('*') if p.is_file())
def wants_retry(attempt,remote,now=None):
 if remote.get('status') in TERMINAL or (attempt/'recovery_done.json').exists():return False
 execution=read(attempt/'job01/execution.json');path=attempt/'live/state.json';live=read(path) if path.exists() else {}
 last=datetime.fromisoformat(live.get('last_event_utc',execution['started_utc']))
 return ((now or datetime.now(timezone.utc))-last).total_seconds()>=300
