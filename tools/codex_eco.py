#!/usr/bin/env python3
"""Codex account/rateLimits/read only while waiting; one gated resume per reset.

No inference, credit purchase, earned-reset redemption, or experiment POST in probe/watch.
An explicit checkpoint from the working agent is required before automatic resume.
Runtime state belongs in a gitignored live/ directory. Account identities/tokens are not saved.
"""
import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import selectors
import signal
import subprocess
import threading
import time


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    tmp.replace(path)


def read(path):
    return json.loads(Path(path).read_text())


def probe():
    """Documented RPC, with bounded lifetime and no raw auth/error/log persistence."""
    proc = subprocess.Popen(['codex', 'app-server', '--stdio'], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            text=True, bufsize=1)
    selector = selectors.DefaultSelector()
    selector.register(proc.stdout, selectors.EVENT_READ)

    def send(value):
        proc.stdin.write(json.dumps(value) + '\n')
        proc.stdin.flush()

    try:
        send({'id': 1, 'method': 'initialize', 'params': {
            'clientInfo': {'name': 'defence-ai-eco', 'version': '1.0'}}})
        end = time.monotonic() + 30
        while time.monotonic() < end:
            for key, _ in selector.select(1):
                line = key.fileobj.readline()
                if not line:
                    raise RuntimeError('app_server_closed')
                msg = json.loads(line)
                if msg.get('id') in (1, 2) and 'error' in msg:
                    raise RuntimeError('quota_rpc_error')
                if msg.get('id') == 1:
                    send({'method': 'initialized'})
                    send({'id': 2, 'method': 'account/rateLimits/read'})
                if msg.get('id') == 2:
                    result = msg['result']
                    buckets = result.get('rateLimitsByLimitId')
                    bucket = buckets.get('codex') if buckets else result.get('rateLimits')
                    if not isinstance(bucket, dict) or bucket.get('limitId', 'codex') != 'codex':
                        raise RuntimeError('codex_bucket_unavailable')
                    return {key: bucket.get(key) for key in ('limitId', 'primary', 'secondary')}
        raise TimeoutError('quota_probe_timeout')
    finally:
        selector.close()
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        proc.stdin.close()
        proc.stdout.close()


def classify(bucket, now=None):
    now = time.time() if now is None else now
    primary = bucket.get('primary') or {}
    used, reset = primary.get('usedPercent'), primary.get('resetsAt')
    if (primary.get('windowDurationMins') != 300 or type(used) not in (int, float)
            or not math.isfinite(used) or not 0 <= used <= 100
            or type(reset) not in (int, float) or not math.isfinite(reset) or reset <= now):
        return {'mode': 'quota_unknown', 'allow_model_work': False}
    remaining = 100 - used
    secondary = bucket.get('secondary') or {}
    secondary_used = secondary.get('usedPercent')
    secondary_blocked = (type(secondary_used) in (int, float) and secondary_used >= 100)
    mode = 'quota_wait' if remaining <= 20 or secondary_blocked else 'work_allowed'
    return dict(mode=mode, allow_model_work=mode == 'work_allowed',
                remaining_percent=remaining, resets_at=reset,
                reset_utc=datetime.fromtimestamp(reset, timezone.utc).isoformat(),
                urgent_checkpoint=remaining <= 15, secondary_blocked=secondary_blocked)


def ready(checkpoint, state, now, deadline):
    """A timer alone never authorizes a model call; require a fresh service window."""
    return (checkpoint.get('status') == 'waiting_for_quota_reset'
            and state.get('allow_model_work') is True
            and state.get('remaining_percent', 0) >= 25
            and state.get('resets_at', 0) > checkpoint.get('paused_window_reset', float('inf'))
            and now >= checkpoint.get('created_at', float('inf')) + 120
            and now < deadline)


def notice_class(text):
    """Store only fixed categories; never persist CLI text, credentials, URLs or tool output."""
    value=text.lower()
    if any(x in value for x in ('usage limit','rate limit','quota exceeded')):return 'usage_limit'
    if any(x in value for x in ('unauthorized','authentication','not authenticated','401')):return 'authentication'
    if 'model' in value and any(x in value for x in ('not found','not supported','does not exist','unavailable')):return 'model_unavailable'
    if any(x in value for x in ('unexpected argument','unrecognized','usage:')):return 'CLI_arguments'
    if any(x in value for x in ('certificate','tls','ssl')):return 'TLS'
    if any(x in value for x in ('timed out','timeout','stream disconnected','connection','reconnecting')):return 'connection'
    if 'thread' in value and any(x in value for x in ('not found','busy','active')):return 'thread_state'
    return 'unclassified'


def capture_diagnostics(proc):
    state={'stderr_lines':0,'json_events':0,'error_categories':[]}
    def record(value):
        category=notice_class(value)
        if category not in state['error_categories']:state['error_categories'].append(category)
    def drain(pipe,is_json):
        try:
            for line in pipe:
                if is_json:
                    state['json_events']+=1
                    try:event=json.loads(line)
                    except ValueError:continue
                    if event.get('type') in ('error','turn.failed'):
                        record(str(event.get('message') or event.get('error') or ''))
                else:
                    state['stderr_lines']+=1
                    record(line)
        finally:pipe.close()
    threads=[threading.Thread(target=drain,args=(proc.stdout,True),daemon=True),
             threading.Thread(target=drain,args=(proc.stderr,False),daemon=True)]
    for worker in threads:worker.start()
    proc.eco_diagnostics=state
    proc.eco_threads=threads


def run_model(config, state_dir, checkpoint):
    """Only after handoff + verified reset. No --last, no new account/model fallback."""
    digest = hashlib.sha256(json.dumps(checkpoint, sort_keys=True).encode()).hexdigest()
    receipt = state_dir / ('resume_' + digest[:20] + '.json')
    if receipt.exists():
        return None
    # Save before starting. A crash cannot trigger a second inference for this checkpoint.
    write(receipt, dict(status='resume_reserved', at=time.time(), checkpoint_sha256=digest))
    command = ['codex', '--ask-for-approval', 'never', '--sandbox', 'danger-full-access',
               'exec', 'resume', '--json', '--model', config['model'],
               '-c', 'model_reasoning_effort=' + json.dumps(config['effort']),
               config['thread_id'], '-']
    prompt = ('残量リセットをscriptで確認して再開しました。ユーザー承認済みの状況依存残差方策研究を続けてください。'
              'AGENTS.md、docs/HANDOFF.md、experiments/2026-11-11_context-residual/README.md、'
              '同ディレクトリのRESUME.mdとlive/eco/status.jsonを先に読んでください。'
              '並列モデル起動はしない。各実装/起動の前に残量を確認し、残20%以下か取得不明なら'
              'tools/codex_eco.py checkpoint --config ' + config['_path'] +
              ' で引継ぎを保存してターンを終了する。実行中の低負荷監視/全回収は継続する。'
              '11/14の絶対期限、GPU22h・保持16GiB、公式制限・全回収と独立検査を守る。'
              '未完を完了とせず、最終ZIPまで進める。')
    proc = subprocess.Popen(command, cwd=config['cwd'], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, start_new_session=True)
    capture_diagnostics(proc)
    proc.stdin.write(prompt)
    proc.stdin.close()
    write(receipt, dict(status='model_running', pid=proc.pid, at=time.time(),
                        checkpoint_sha256=digest))
    return proc, receipt


def load_config(path):
    cfg = read(path)
    cfg['_path'] = str(Path(path).resolve())
    assert Path(cfg['cwd']).resolve() == Path(__file__).resolve().parents[1]
    assert cfg['thread_id'] and cfg['model'] and cfg['effort']
    assert cfg['auto_resume_after_reset'] is True
    return cfg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['probe', 'watch', 'checkpoint'])
    parser.add_argument('--config', required=True)
    args = parser.parse_args()
    cfg = load_config(args.config)
    state_dir = Path(cfg['state_dir'])
    state_dir.mkdir(parents=True, exist_ok=True)
    deadline = datetime.fromisoformat(cfg['deadline_utc']).timestamp()
    if args.command == 'checkpoint':
        state = read(state_dir / 'status.json')
        assert time.time() - state['checked_at'] <= 180, 'fresh quota proof required'
        assert not state['allow_model_work'], 'quota is not low/unknown; do not stop healthy work'
        # Unknown access cannot invent a reset timestamp. Wait for a later valid observation.
        reset = state.get('resets_at')
        assert reset is not None, 'unknown reset: save RESUME.md; automatic resume stays blocked'
        write(state_dir / 'checkpoint.json', dict(status='waiting_for_quota_reset',
              thread_id=cfg['thread_id'], paused_window_reset=reset, created_at=time.time()))
        print('checkpoint_saved; model turn must end, experiment scripts stay running')
        return
    if args.command == 'probe':
        state = classify(probe())
        state.update(checked_at=time.time(), model_calls=0)
        write(state_dir / 'status.json', state)
        print(json.dumps(state, ensure_ascii=False))
        return
    with (state_dir / 'watch.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        write(state_dir / 'pid.json', dict(pid=os.getpid(), started_at=time.time()))
        child = None
        while time.time() < deadline:
            try:
                state = classify(probe())
            except Exception as exc:
                state = dict(mode='quota_unknown', allow_model_work=False,
                             error_type=type(exc).__name__)
            state.update(checked_at=time.time(), watcher_pid=os.getpid(),
                         model_child_running=child is not None)
            write(state_dir / 'status.json', state)
            if child and child[0].poll() is not None:
                proc, receipt = child
                for worker in proc.eco_threads:worker.join(timeout=2)
                record = read(receipt)
                record.update(status='model_turn_ended', exit_code=proc.returncode, ended_at=time.time(),
                              diagnostics=proc.eco_diagnostics)
                write(receipt, record)
                child = None
            checkpoint_path = state_dir / 'checkpoint.json'
            if child is None and checkpoint_path.exists():
                cp = read(checkpoint_path)
                assert cp['thread_id'] == cfg['thread_id']
                if ready(cp, state, time.time(), deadline):
                    # Pick up an explicitly recorded next-model choice without restarting a wait.
                    cfg = load_config(args.config)
                    child = run_model(cfg, state_dir, cp)
            # No model wakes to report unchanged status; this is an account RPC only.
            time.sleep(300 if state['mode'] == 'quota_wait' and child is None else 60)
        write(state_dir / 'status.json', dict(mode='project_deadline_reached',
                                            allow_model_work=False, checked_at=time.time()))


if __name__ == '__main__':
    main()
