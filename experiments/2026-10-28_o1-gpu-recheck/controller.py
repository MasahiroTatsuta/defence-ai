"""低負荷の30秒制御。無応答再POSTと全旧版回収を維持し、疎通後は主に進む。"""
import os
from pathlib import Path
import subprocess
import sys
import time
from common import HERE, read, save, stamp
import launch


def alive(pid):
    if not pid: return False
    try:
        os.kill(pid, 0)
        return not subprocess.check_output(["ps", "-o", "stat=", "-p", str(pid)], text=True).strip().startswith("Z")
    except (ProcessLookupError, subprocess.CalledProcessError): return False


def start_watch(attempt):
    previous = read(attempt / "watch_state.json") if (attempt / "watch_state.json").exists() else {}
    if previous.get("status") in ("complete", "failed") or alive(previous.get("pid")): return
    with (attempt / "watch.log").open("a") as log:
        p = subprocess.Popen([sys.executable, "-B", str(HERE / "watch.py"), str(attempt)],
            stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    save(attempt / "watch_process.json", dict(pid=p.pid, started_utc=stamp()))


def dispatch(kind):
    attempt = launch.prepare(kind)
    try: launch.push(attempt)
    finally:
        if (attempt / "job01/post_once.lock").exists(): start_watch(attempt)
    print(stamp(), "POST", kind, read(attempt / "job01/execution.json")["slug"], flush=True)
    return attempt


def main():
    old = read(HERE / "controller_state.json") if (HERE / "controller_state.json").exists() else {}
    if alive(old.get("pid")) and old["pid"] != os.getpid(): raise RuntimeError("controller重複")
    state = dict(pid=os.getpid(), status="monitoring", active_session=True, started_utc=stamp())
    save(HERE / "controller_state.json", state)
    reported, retry_done = set(), set()
    while True:
        rows = []
        for p in sorted((HERE / "runs").glob("*/job01/execution.json")):
            attempt = p.parents[1]
            if not (p.parent / "post_once.lock").exists(): continue
            start_watch(attempt)
            w = read(attempt / "watch_state.json") if (attempt / "watch_state.json").exists() else {}
            row = dict(attempt=str(attempt), kind=read(p)["kind"], watch=w)
            rows.append(row)
            signature = (str(attempt), w.get("status"), w.get("remote_status"), w.get("reason"))
            if signature not in reported:
                reported.add(signature)
                print(stamp(), attempt.name, w.get("status"), w.get("remote_status"), w.get("reason", ""), flush=True)
            if w.get("retry_required") and str(attempt) not in retry_done and w.get("remote_status") not in launch.TERMINAL:
                try:
                    dispatch(row["kind"])
                    retry_done.add(str(attempt))
                    save(attempt / "retry_action.json", dict(status="same_workload_reposted", at=stamp()))
                except (AssertionError, BlockingIOError, launch.ReservationError) as exc:
                    save(attempt / "retry_action.json", dict(status="budget_or_slot_prevents_retry", reason=str(exc), at=stamp()))
                    retry_done.add(str(attempt))
                    print(stamp(), "retry blocked by fixed budget/slot", attempt.name, str(exc), flush=True)
                    # 生きている旧版は回収まで継続。GPU枠/8hを緩めない。
        active = [r for r in rows if r["watch"].get("status") not in ("complete", "failed")]
        state.update(attempts=rows, updated_utc=stamp(), active_attempts=len(active))
        save(HERE / "controller_state.json", state)
        if not active:
            done = {r["kind"] for r in rows if r["watch"].get("status") == "complete"}
            wanted = next((k for k in ("sources", "smoke") if k not in done), None)
            failed = [r for r in rows if r["kind"] == wanted and r["watch"].get("status") == "failed"]
            if wanted is None:
                state.update(status="initial_gpu_smoke_all_outputs_verified_main_not_started", active_session=False)
                save(HERE / "controller_state.json", state)
                print(stamp(), state["status"], flush=True)
                return
            if failed:
                state.update(status="attention_required_all_old_versions_recovered", active_session=False)
                save(HERE / "controller_state.json", state)
                print(stamp(), state["status"], flush=True)
                return
            try: dispatch(wanted)
            except BaseException as exc:
                state.update(status="preflight_attention_required", reason=type(exc).__name__+": "+str(exc), active_session=False)
                save(HERE / "controller_state.json", state)
                print(stamp(), state["status"], state["reason"], flush=True)
                raise
        time.sleep(30)


if __name__ == "__main__": main()
