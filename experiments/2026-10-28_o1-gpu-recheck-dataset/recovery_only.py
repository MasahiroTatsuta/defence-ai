"""追加POSTなし。投入済みの全旧版を終端・全回収まで監視する。"""
import os
from pathlib import Path
import sys
import time
from common import HERE, read, save, stamp
from controller import alive, start_watch


def main():
    assert (HERE / "STOP_NEW_POSTS.json").exists()
    state = dict(status="recovery_only", pid=os.getpid(), started_utc=stamp(), active_session=True,
                 posts_performed=0, reason=read(HERE / "STOP_NEW_POSTS.json")["reason"])
    reported = set()
    while True:
        rows = []
        for path in sorted((HERE / "runs").glob("*/job01/execution.json")):
            attempt = path.parents[1]
            if not (path.parent / "post_once.lock").exists(): continue
            start_watch(attempt)
            watch = read(attempt / "watch_state.json") if (attempt / "watch_state.json").exists() else {}
            row = dict(attempt=str(attempt), execution=read(path), watch=watch)
            rows.append(row)
            if watch.get("retry_required"):
                save(attempt / "retry_suppressed_by_budget_stop.json", dict(status="no_new_post",
                    stopped_by=str(HERE / "STOP_NEW_POSTS.json"), old_monitor_continues=True))
            key = (attempt.name, watch.get("status"), watch.get("remote_status"), watch.get("reason"))
            if key not in reported:
                reported.add(key)
                print(stamp(), *key, flush=True)
        remaining = [r for r in rows if r["watch"].get("status") not in ("complete", "failed")]
        state.update(attempts=rows, active_attempts=len(remaining), updated_utc=stamp())
        if not remaining:
            state.update(status="all_submitted_versions_terminal_and_recovered", active_session=False, finished_utc=stamp())
        save(HERE / "recovery_only_state.json", state)
        if not remaining:
            print(stamp(), state["status"], flush=True)
            return
        time.sleep(30)


if __name__ == "__main__": main()
