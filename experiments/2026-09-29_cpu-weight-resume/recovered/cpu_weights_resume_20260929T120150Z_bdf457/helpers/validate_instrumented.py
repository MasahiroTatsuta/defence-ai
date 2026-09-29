"""評価コードを変更せず、チーム単位の行動時間とプロセス最大RSSを記録。"""
import json
import os
from pathlib import Path
import resource
import runpy
import sys
import time

def main():
    metrics_path = Path(sys.argv[1])
    sys.argv = ['validate.py'] + sys.argv[2:]
    if hasattr(os, 'sched_getaffinity'):
        available = sorted(os.sched_getaffinity(0))
        os.sched_setaffinity(0, available[:4])
    import src.fight as fight
    original = fight.wrap_get_action_from_obs
    times = {'Red': [], 'Blue': []}
    def measured(args, time_out):
        start = time.perf_counter()
        try:
            return original(args, time_out)
        finally:
            times[args[-1]].append(time.perf_counter()-start)
    fight.wrap_get_action_from_obs = measured
    try:
        runpy.run_path('validate.py', run_name='__main__')
    finally:
        report = dict(peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
                      cpu_affinity=sorted(os.sched_getaffinity(0)),
                      team_action_seconds=times,
                      includes_first_model_load=True)
        metrics_path.write_text(json.dumps(report, indent=2, allow_nan=False))

if __name__ == '__main__':
    main()
