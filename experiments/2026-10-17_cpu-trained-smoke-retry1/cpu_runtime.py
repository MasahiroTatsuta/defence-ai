"""CPU venv用のstdlib実行器。ホストのpsutil/Rayには依存しない。"""
import os
from pathlib import Path
import signal
import subprocess
import time


def run(command, logfile, *, timeout, deadline, cwd=None, env=None):
    logfile = Path(logfile)
    limit = min(time.monotonic() + timeout, deadline - 30)
    if limit <= time.monotonic():
        raise TimeoutError('CPU job time budget exhausted before child start')
    print('開始:', logfile.name, flush=True)
    with logfile.open('wb') as output:
        process = subprocess.Popen(command, cwd=cwd, env=env, stdout=output,
                                   stderr=subprocess.STDOUT, start_new_session=True)
        try:
            while process.poll() is None:
                if time.monotonic() >= limit:
                    raise TimeoutError('CPU child timeout: ' + str(logfile))
                time.sleep(min(.1, max(.001, limit-time.monotonic())))
            if process.returncode != 0:
                raise RuntimeError(f'終了コード{process.returncode}: {logfile}')
        finally:
            # 所有する新規process groupだけを回収する。RayはこのCPU経路で起動しない。
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait(timeout=5)
    print('完了:', logfile.name, flush=True)
