"""Notebookホストから子孫を監視して実行する。Rayの別process groupも追跡。"""
import json
from pathlib import Path
import subprocess
import time

import psutil
from diagnostic_logs import preserve, failure_ready

def save(path, data):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False))
    tmp.replace(path)

def run(command, logfile, *, timeout, deadline, cwd=None, env=None):
    start = time.monotonic()
    limit = min(start + timeout, deadline - 30)
    if limit <= start:
        raise TimeoutError('Notebookの時間予算がありません')
    owned = {}
    def capture(pid):
        try:
            parent = psutil.Process(pid)
            for p in [parent] + parent.children(recursive=True):
                owned[p.pid] = p.create_time()
        except psutil.NoSuchProcess:
            pass
    def alive():
        found = []
        for pid, birth in list(owned.items()):
            try:
                p = psutil.Process(pid)
                if p.create_time() == birth and p.status() != psutil.STATUS_ZOMBIE:
                    found.append(p)
            except psutil.NoSuchProcess:
                pass
        return found
    print('開始:', logfile.name, flush=True)
    proc = None
    last = start
    with logfile.open('w') as log:
        try:
            proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                    cwd=cwd, env=env, start_new_session=True)
            while proc.poll() is None:
                capture(proc.pid)
                failure_ready(logfile.parent)
                if time.monotonic() >= limit:
                    raise TimeoutError(f'時間制限: {logfile.name}')
                if time.monotonic() - last >= 30:
                    print(logfile.name, '実行中 / 経過', round((time.monotonic()-start)/60, 1), '分', flush=True)
                    preserve(logfile.parent)
                    last = time.monotonic()
                time.sleep(min(1, max(0.01, limit-time.monotonic())))
            if proc.returncode != 0:
                raise RuntimeError(f'終了コード{proc.returncode}: {logfile}')
        finally:
            preserve(logfile.parent)
            if proc is not None:
                capture(proc.pid)
            for p in alive():
                try:
                    p.terminate()
                except psutil.NoSuchProcess:
                    pass
            _, pending = psutil.wait_procs(alive(), timeout=5)
            for p in pending:
                try:
                    p.kill()
                except psutil.NoSuchProcess:
                    pass
            psutil.wait_procs(pending, timeout=5)
            if proc is not None:
                proc.wait(timeout=5)
            preserve(logfile.parent)
    print('完了:', logfile.name, flush=True)
    return time.monotonic() - start
