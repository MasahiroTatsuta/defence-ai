"""Kaggleのみ。新8疎通のCPU検査後、fresh C0からR0→R1を各3h。"""
import os
from pathlib import Path
import sys
import time
from io_utils import read, save
from contract import PAIR_MINIMUM, VERIFY_SECONDS, select
from arm_runner import run


def run_pair(out):
    if sys.platform != 'linux' or sys.version_info[:2] != (3, 10):
        raise RuntimeError('Kaggle Linux Python3.10 only; no local Ray')
    out = Path(out).resolve()
    spec = read(out / 'campaign.json')
    smoke = read(out / 'native_verification.json')
    if (read(out / 'prior_input_check.json')['status'] != 'passed' or smoke['status'] != 'passed'
            or read(out / 'smoke_result.json')['status'] != 'passed' or smoke['main_started'] is not False):
        raise ValueError('main requires recovered prior plus fresh eight-match native smoke')
    notebook_deadline = float(os.environ['POOL_NOTEBOOK_DEADLINE'])
    if notebook_deadline - time.monotonic() < PAIR_MINIMUM:
        raise TimeoutError('insufficient time for both full 3h arms and verification')
    deadline = notebook_deadline - VERIFY_SECONDS
    started, uuids = time.monotonic(), []
    for arm in ('R0', 'R1'):
        if deadline - time.monotonic() < 120 + 10800 + 300 + 30:
            raise TimeoutError('insufficient time before next full arm; never shorten 3h')
        folder = out / 'main' / arm
        cfg = read(folder / 'config.json')
        if cfg['pool']['seconds'] != 10800 or cfg['pool']['seed'] != 26120000 or cfg['train_args']['Learner']['r1_capture_smoke'] is not False:
            raise ValueError('main config/capture changed')
        env = dict(os.environ, POOL_OUTPUT_DIR=str(out), POOL_ARM_DIR=str(folder),
                   H4_DIAGNOSTIC_DIR=str(folder / 'numeric_diagnostics'))
        env.pop('POOL_R1_CAPTURE_BATCH_PATH', None)
        run([sys.executable, '-B', str(out / 'helpers/launch_arm.py'), str(folder / 'config.json')],
            folder / 'training.log', timeout=11220, deadline=deadline, cwd=out / 'repo', env=env)
        report = read(folder / 'arm_report.json')
        if (not report['normal_shutdown'] or report['completed_matches'] < 16
                or report['optimizer_updates'] < 1000 or report['epoch'] < 3
                or report['replay']['records'] != 4*report['completed_matches']
                or report['replay']['untrainable_records'] != 0 or report['elapsed_seconds'] < 10800):
            raise ValueError('full main arm incomplete; do not start next arm')
        if report['gpu_uuid'] != smoke['gpu_uuid'] or report['gpu_uuid'] == 'None':
            raise ValueError('main and smoke used different T4 UUID')
        # 最初の群の期限内保存が採用境界未満なら、次の3hを起動しない。
        select([read(p) for p in (folder/'training/policies/checkpoints').glob('Learner-*.json')],
               read(folder/'clock.json'))
        uuids.append(report['gpu_uuid'])
    save(out / 'main_processes.json', dict(status='passed', order=['R0', 'R1'], gpu_uuid=uuids[0],
                                         elapsed_seconds=time.monotonic()-started, main_training_runs=2,
                                         fresh_initial_weights_only=True, selection_uses_scores=False))


if __name__ == '__main__':
    run_pair(Path(sys.argv[1]))
