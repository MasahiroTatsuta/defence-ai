"""凍結外の見張り：実行dirの runs/*/recovery_error.json が、回収が終わらないまま一定時間以上続いたら、標準出力へ1行出して終了する。
controller は回収の失敗を「回収待ち」として再試行し続けるので、lastRunTime の食い違いのような恒久的な失敗に気づけない（2026-11-29 E1探索 exploration_4）。
使い方：python3 -B tools/recovery_stall_watch.py <実行dir> [分]。all_cases_completion.json ができたら何も出さずに終わる。読むだけで、何も書き換えない。"""
import json,sys,time
from datetime import datetime,timezone
from pathlib import Path
d=Path(sys.argv[1]).resolve();limit=float(sys.argv[2]) if len(sys.argv)>2 else 30.
first={}
while True:
    if (d/'all_cases_completion.json').exists():break
    now=time.time()
    for e in d.glob('runs/*/recovery_error.json'):
        run=e.parent
        if (run/'recovery_done.json').exists():first.pop(run,None);continue
        try:err=json.loads(e.read_text())
        except Exception:continue
        first.setdefault(run,(now,err.get('at')))
        if now-first[run][0]>=limit*60:
            print(json.dumps(dict(event='recovery_stalled',run=str(run),since_first_seen_min=round((now-first[run][0])/60,1),
                                  first_error_at=first[run][1],last_error=err)),flush=True);sys.exit(0)
    for run in [r for r in first if not (r/'recovery_error.json').exists()]:first.pop(run)
    time.sleep(60)
