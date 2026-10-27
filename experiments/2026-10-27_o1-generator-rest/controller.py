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
    prior = read(HERE / "controller_state.json") if (HERE / "controller_state.json").exists() else {}
    if alive(prior.get("pid")) and prior["pid"] != os.getpid():
        raise RuntimeError("別のcontrollerが稼働中")
    state = dict(pid=os.getpid(), status="monitoring", active_session=True, started_utc=stamp())
    save(HERE / "controller_state.json", state)
    allow_failure_retry, reported = retry_failed, set()
    try:
        while True:
            records = []
            for p in sorted((HERE / "runs").glob("*/job01/execution.json")):
                attempt = p.parents[1]
                if not (p.parent / "post_once.lock").exists():
                    continue
                start_watch(attempt)
                w = read(attempt / "watch_state.json") if (attempt / "watch_state.json").exists() else {}
                r = dict(path=attempt, execution=read(p), watch=w)
                if (p.parent / "recovery_report.json").exists():
                    r["report"] = read(p.parent / "recovery_report.json")
                records.append(r)
                event = (attempt.name, w.get("status"))
                if w.get("status") in ("complete", "failed") and event not in reported:
                    print(stamp(), "RECOVERED", attempt.name, w["status"], w.get("reason", ""), flush=True)
                    reported.add(event)
            spec = read(HERE / "campaign.json")
            source_sha = spec["binding"]["source_bundle_sha256"]
            matching = [r for r in records if read(r["path"] / "spec.json")["binding"]["source_bundle_sha256"] == source_sha]
            active = [r for r in records if r["watch"].get("status") not in ("complete", "failed")]
            sources = [r for r in matching if r["execution"]["kind"] == "sources"]
            good_sources = [r for r in sources if r.get("report", {}).get("status") == "all_source_input_outputs_verified"]
            if good_sources:
                if not (HERE / "source_input_gate.json").exists() or read(HERE / "source_input_gate.json")["archive_sha256"] != source_sha:
                    r = good_sources[0]
                    save(HERE / "source_input_gate.json", dict(r["report"], selected_attempt=r["path"].name,
                         recovery_report_sha256=sha(r["path"] / "job01/recovery_report.json")))
            gates = {}
            kind = "sources" if not good_sources else None
            phase = sources
            if good_sources:
                for job in spec["jobs"]:
                    inherited = spec.get("inherited_condition_gates", {}).get(job["id"])
                    items = ([r for r in records if r["path"].name == inherited["attempt"]] if inherited else
                             [r for r in matching if r["execution"]["kind"] == job["id"]])
                    pending = [r for r in items if r["watch"].get("status") not in ("complete", "failed")]
                    passed = [r for r in items if r.get("report", {}).get("status") == "passed_native"]
                    if passed and not pending:
                        selected = passed[0]
                        gates[job["id"]] = dict(attempt=selected["path"].name,
                            report_sha256=sha(selected["path"] / "job01/recovery_report.json"),
                            inventory_sha256=sha(selected["path"] / "job01/recovered/inventory.json"),
                            report=selected["report"])
                    else:
                        kind, phase = job["id"], items
                        break
                save(HERE / "condition_gates.json", gates)
            state.update(attempts=len(records), active_attempts=[r["path"].name for r in active],
                         accepted_conditions=list(gates), checked_utc=stamp(), reservation=launch.reservation())
            if len(gates) == 3 and not active:
                pids = [r["watch"].get(k) for r in records for k in ("pid", "sse_pid", "response_watch_pid")]
                if any(alive(p) for p in pids):
                    time.sleep(5)
                    continue
                completion = dict(status="remaining_three_pairs_all_outputs_verified", verified_matches=6,
                    inherited_first_pair=spec["inherited_first_pair"], cumulative_native_diagnostic_matches=8,
                    accepted_conditions=gates, all_attempts=[dict(attempt=r["path"].name, kind=r["execution"]["kind"],
                        remote_status=r["watch"].get("remote_status"), recovery_state=r["watch"].get("status"),
                        inventory_sha256=sha(r["path"] / "job01/recovered/inventory.json")) for r in records],
                    all_old_versions_terminal_and_recovered=True, performance_samples_added=0,
                    new_training_runs=0, finished_utc=stamp())
                save(HERE / "completion.json", completion)
                state.update(status="complete", active_session=False, finished_utc=stamp())
                save(HERE / "controller_state.json", state)
                print(stamp(), "COMPLETE remaining three pairs; all old versions recovered", flush=True)
                return
            from datetime import datetime, timezone
            expired = datetime.now(timezone.utc) >= datetime.fromisoformat(read(HERE / "stage_clock.json")["deadline_utc"])
            pending = [r for r in phase if r["watch"].get("status") not in ("complete", "failed")]
            failed = [r for r in phase if r["watch"].get("status") == "failed"]
            latest = phase[-1] if phase else None
            retry = latest if latest and latest in pending and latest["watch"].get("retry_required") \
                and not (latest["path"] / "retry_dispatched.json").exists() else None
            can_start = kind is not None and (not phase or retry is not None or (not pending and failed and allow_failure_retry))
            if can_start and not expired and time.time() >= state.get("next_launch_not_before", 0):
                try:
                    source = read(HERE / "source_input_gate.json")["kernel_ref"] if kind != "sources" else None
                    attempt = dispatch(kind, source)
                    print(stamp(), "POSTED", attempt.name, read(attempt / "job01/execution.json")["slug"], flush=True)
                    if retry:
                        save(retry["path"] / "retry_dispatched.json", dict(new_attempt=attempt.name, at=stamp(),
                             same_seed_and_conditions=True, original_still_monitored=True))
                    allow_failure_retry = False
                    continue
                except (BlockingIOError, AssertionError) as exc:
                    note = "new_launch_refused:" + type(exc).__name__ + ":" + str(exc)
                    if state.get("attention") != note:
                        print(stamp(), "ATTENTION", note, flush=True)
                    state.update(attention=note, next_launch_not_before=time.time()+300)
                    if isinstance(exc, AssertionError) and not active:
                        state.update(status="preflight_refused", active_session=False)
                        save(HERE / "controller_state.json", state)
                        raise
                except OSError as exc:
                    note = "transport: " + type(exc).__name__ + ": " + str(exc)
                    if state.get("attention") != note:
                        print(stamp(), "ATTENTION", note, flush=True)
                    state.update(attention=note, next_launch_not_before=time.time()+60)
            if (failed and not pending and not allow_failure_retry) or expired:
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


