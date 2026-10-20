"""時計/保存選択の純粋な検査。ローカルではJSONとbytesだけを扱う。"""
import json
from io_utils import read

def records(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]

def select_checkpoint(checkpoints,seconds,mode):
    eligible=[c for c in checkpoints if c['eligible'] and 0<=c['elapsed_seconds']<=seconds]
    if not eligible:raise ValueError('no eligible atomic checkpoint')
    selected=max(eligible,key=lambda c:(c['optimizer_updates'],c['epoch']))
    if mode=='main' and (selected['optimizer_updates']<1000 or selected['epoch']<3):
        raise ValueError('selected checkpoint below registered minimum')
    return selected

def verify_clock(root,report,clock):
    steps=records(root/'optimizer_steps.jsonl');requests=records(root/'rollout_requests.jsonl')
    if [r['step'] for r in steps]!=list(range(1,report['optimizer_updates']+1)):raise ValueError('optimizer step audit gap')
    if [r['index'] for r in requests]!=list(range(report['issued_matches'])):raise ValueError('rollout request audit gap')
    for row in steps+requests:
        if not clock['t0']<=row['started']<clock['deadline']:raise ValueError('work started outside training interval')
    if report['completed_matches']!=report['issued_matches']:raise ValueError('issued episode was not drained')
    if report['elapsed_seconds']>clock['deadline']-clock['t0']+300:raise ValueError('shutdown exceeded drain limit')
    return dict(optimizer_starts_checked=len(steps),rollout_starts_checked=len(requests),drain_seconds=max(0,report['elapsed_seconds']-(clock['deadline']-clock['t0'])))
