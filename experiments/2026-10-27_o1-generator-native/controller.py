"""30秒の低負荷監視。300秒無応答の再POST、旧版終端・全回収まで継続する。"""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time
from common import HERE, read, save, sha, stamp
import launch


def alive(pid):
    if not pid:
        return False
    try:
        os.kill(pid, 0)
        status = subprocess.check_output(["ps", "-o", "stat=", "-p", str(pid)], text=True).strip()
        return bool(status) and not status.startswith("Z")
    except ProcessLookupError:
        return False
    except subprocess.CalledProcessError:
        return False


def start_watch(attempt):
    old = read(attempt / "watch_state.json") if (attempt / "watch_state.json").exists() else {}
    if old.get("status") in ("complete", "failed") or alive(old.get("pid")):
        return
    if not old and (attempt / "watch_process.json").exists() and alive(read(attempt / "watch_process.json")["pid"]):
        return
    with (attempt / "watch.log").open("a") as log:
        proc = subprocess.Popen([sys.executable, "-B", str(HERE / "watch.py"), str(attempt)],
                                stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    save(attempt / "watch_process.json", dict(pid=proc.pid, started_utc=stamp()))


def dispatch(kind, source_input=None):
    attempt = launch.prepare(kind, source_input=source_input)
    try:
        launch.push(attempt)
    finally:
        # POST応答が不明な場合も、既に保存した一意slugを監視して二重POSTしない。
        if (attempt / "job01/post_once.lock").exists():
            start_watch(attempt)
    return attempt


def main(retry_failed=False):
    if (HERE / "controller_state.json").exists():
        old = read(HERE / "controller_state.json")
        if alive(old.get("pid")) and old["pid"] != os.getpid():
            raise RuntimeError("別のcontrollerが稼働中")
    state = dict(pid=os.getpid(), status="monitoring", started_utc=stamp(), active_session=True)
    save(HERE / "controller_state.json", state)
    allow_failure_retry = retry_failed
    reported = set()
    dispatched_retries = set()
    try:
        while True:
            attempts = sorted((HERE / "runs").glob("*/job01/execution.json"))
            records = []
            for p in attempts:
                attempt = p.parents[1]
                if not (p.parent / "post_once.lock").exists():
                    continue
                start_watch(attempt)
                watch = read(attempt / "watch_state.json") if (attempt / "watch_state.json").exists() else {}
                rec = dict(path=attempt, execution=read(p), watch=watch)
                report = p.parent / "recovery_report.json"
                if report.exists():
                    rec["report"] = read(report)
                records.append(rec)
                event = (attempt.name, watch.get("status"))
                if watch.get("status") in ("complete", "failed") and event not in reported:
                    print(stamp(), "RECOVERED", attempt.name, watch.get("status"), watch.get("reason", ""), flush=True)
                    reported.add(event)
            spec = read(HERE / "campaign.json")
            source_sha = spec["binding"]["source_bundle_sha256"]
            matching = [r for r in records if read(r["path"] / "spec.json")["binding"]["source_bundle_sha256"] == source_sha]
            sources = [r for r in matching if r["execution"]["kind"] == "sources"]
            pairs = [r for r in matching if r["execution"]["kind"] == "pair"]
            good_sources = [r for r in sources if r.get("report", {}).get("status") == "all_source_input_outputs_verified"]
            good_pairs = [r for r in pairs if r.get("report", {}).get("status") == "passed_native"]
            active = [r for r in records if r["watch"].get("status") not in ("complete", "failed")]
            state.update(attempts=len(records), active_attempts=[r["path"].name for r in active],
                         checked_utc=stamp(), reservation=launch.reservation())
            if good_sources:
                source = good_sources[0]
                gate = dict(source["report"], recovery_report_sha256=sha(source["path"] / "job01/recovery_report.json"),
                            selected_attempt=source["path"].name)
                save(HERE / "source_input_gate.json", gate)
            if good_pairs and not active:
                monitor_pids = [r["watch"].get(k) for r in records for k in ("pid", "sse_pid", "response_watch_pid")]
                if any(alive(pid) for pid in monitor_pids):
                    save(HERE / "controller_state.json", state)
                    time.sleep(5)
                    continue
                # POST順の最初の合格対だけを採用し、重複を標本へ加えない。
                selected = good_pairs[0]
                completion = dict(status="first_native_pair_all_outputs_verified", verified_matches=2,
                    selected_attempt=selected["path"].name, selected_report=selected["report"],
                    all_attempts=[dict(attempt=r["path"].name, kind=r["execution"]["kind"],
                        remote_status=r["watch"].get("remote_status"), recovery_state=r["watch"].get("status"),
                        inventory_sha256=sha(r["path"] / "job01/recovered/inventory.json")) for r in records],
                    performance_samples_added=0, new_training_runs=0, finished_utc=stamp(),
                    all_old_versions_terminal_and_recovered=True, further_six_cases_started=False)
                save(HERE / "completion.json", completion)
                state.update(status="complete", active_session=False, finished_utc=stamp())
                save(HERE / "controller_state.json", state)
                print(stamp(), "COMPLETE first native pair and every old version recovered", flush=True)
                return
            deadline = HERE / "stage_clock.json"
            expired = False
            if deadline.exists():
                from datetime import datetime, timezone
                expired = datetime.now(timezone.utc) >= datetime.fromisoformat(read(deadline)["deadline_utc"])
            need = "sources" if not good_sources else "pair"
            phase = sources if need == "sources" else pairs
            pending = [r for r in phase if r["watch"].get("status") not in ("complete", "failed")]
            failed = [r for r in phase if r["watch"].get("status") == "failed"]
            retry = next((r for r in pending if r["watch"].get("retry_required")
                         and r["path"].name not in dispatched_retries
                         and not (r["path"] / "retry_dispatched.json").exists()), None)
            # 各未応答版への再POSTは一度だけ。後発版を最後に選び、古い要求を連鎖させない。
            latest = phase[-1] if phase else None
            can_start = not phase or (retry is not None and retry is latest) or (
                not pending and failed and allow_failure_retry)
            if not good_pairs and can_start and not expired and time.time() >= state.get("next_launch_not_before", 0):
                try:
                    attempt = dispatch(need, good_sources[0]["report"]["kernel_ref"] if good_sources else None)
                    print(stamp(), "POSTED", attempt.name, read(attempt / "job01/execution.json")["slug"], flush=True)
                    if retry:
                        save(retry["path"] / "retry_dispatched.json", dict(new_attempt=attempt.name, at=stamp(),
                            same_seed_and_conditions=True, original_still_monitored=True))
                        dispatched_retries.add(retry["path"].name)
                    allow_failure_retry = False
                    continue
                except (BlockingIOError, AssertionError) as exc:
                    note = "new_launch_refused:" + type(exc).__name__ + ":" + str(exc)
                    if state.get("attention") != note:
                        print(stamp(), "ATTENTION", note, flush=True)
                    state["attention"] = note
                    state["next_launch_not_before"] = time.time() + 300
                    if isinstance(exc, AssertionError) and not active:
                        state.update(status="preflight_refused", active_session=False)
                        save(HERE / "controller_state.json", state)
                        raise
                except OSError as exc:
                    note = "transport: " + type(exc).__name__ + ": " + str(exc)
                    if state.get("attention") != note:
                        print(stamp(), "ATTENTION", note, flush=True)
                    state["attention"] = note
                    state["next_launch_not_before"] = time.time() + 60
            if (failed and not pending and not allow_failure_retry and not good_pairs) or expired:
                state["attention"] = "stage deadline exhausted" if expired else "terminal failure requires diagnosis; all raw retained"
                if not active:
                    state.update(status="needs_diagnosis", active_session=False, finished_utc=stamp())
                    save(HERE / "controller_state.json", state)
                    print(stamp(), "ATTENTION", state["attention"], flush=True)
                    raise SystemExit(2)
            save(HERE / "controller_state.json", state)
            time.sleep(30)
    finally:
        state["controller_exit_utc"] = stamp()
        save(HERE / "controller_state.json", state)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--retry-failed", action="store_true")
    main(p.parse_args().retry_failed)
