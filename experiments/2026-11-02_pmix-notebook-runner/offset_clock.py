"""native疎通のindex offset込みのclock検査。"""
import json
from pathlib import Path

def records(path):return [json.loads(s) for s in Path(path).read_text().splitlines() if s.strip()]
def verify_clock(root,report,clock,offset):
 if type(offset) is not int or offset not in (0,4):raise ValueError('unsupported offset')
 steps=records(root/'optimizer_steps.jsonl');requests=records(root/'rollout_requests.jsonl')
 if [r['step'] for r in steps]!=list(range(1,report['optimizer_updates']+1)):raise ValueError('optimizer step audit gap')
 if [r['index'] for r in requests]!=list(range(offset,offset+report['issued_matches'])):raise ValueError('rollout request audit gap')
 for row in steps+requests:
  if not clock['t0']<=row['started']<clock['deadline']:raise ValueError('work started outside training interval')
 if report['completed_matches']!=report['issued_matches']:raise ValueError('issued episode was not drained')
 if report['elapsed_seconds']>clock['deadline']-clock['t0']+300:raise ValueError('shutdown exceeded drain limit')
 return dict(optimizer_starts_checked=len(steps),rollout_starts_checked=len(requests),drain_seconds=max(0,report['elapsed_seconds']-(clock['deadline']-clock['t0'])))
