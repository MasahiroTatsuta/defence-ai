"""準備済みKaggle native環境でのみ実行するR0/R1疎通。main学習は開始しない。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def read(path):
    return json.loads(Path(path).read_bytes())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(root):
    if sys.platform != 'linux' or sys.version_info[:2] != (3, 10):
        raise RuntimeError('Kaggle Linux Python3.10 only; do not start Ray locally')
    root = Path(root).resolve()
    manifest = read(root / 'manifest.json')
    if root != Path(manifest['runtime_root']):
        raise ValueError('deploy at the bound runtime_root')
    for name, expected in manifest['output_sha256'].items():
        if sha(root / name) != expected:
            raise ValueError('payload changed: ' + name)
    if (root / 'smoke.lock').exists():
        raise FileExistsError('do not rerun/overwrite earlier smoke outputs')
    with (root / 'smoke.lock').open('x') as f:
        json.dump(dict(status='started', order=manifest['order']), f)
    uuids = []
    for arm in manifest['order']:
        out = root / 'smoke' / arm
        env = dict(os.environ, POOL_ARM_DIR=str(out), POOL_OUTPUT_DIR=str(root),
                   POOL_C0_WEIGHT=str(root / 'repo/C0/model.pth'), POOL_BINDING=str(root / 'binding.json'),
                   H4_DIAGNOSTIC_DIR=str(out / 'numeric_diagnostics'),
                   OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
                   PYTHONDONTWRITEBYTECODE='1',
                   PYTHONPATH=os.pathsep.join(map(str, (root, root / 'helpers', root / 'repo', root / 'module'))))
        # 両群で同じ実CUDA故障注入を行う。Tiny用selftestではbatchcaptureを有効にしない。
        env.pop('POOL_R1_CAPTURE_BATCH_PATH', None)
        with (out / 'numeric_selftest.log').open('x') as log:
            subprocess.run([sys.executable, '-B', str(root / 'helpers/selftest_extra.py'),
                            str(out / 'numeric_selftest')], cwd=root / 'repo', env=env,
                           stdout=log, stderr=subprocess.STDOUT, timeout=300, check=True)
        selftest = read(out / 'numeric_selftest/selftest.json')
        if (selftest['status'] != 'passed' or selftest['valid_action_faults_rejected'] != 3
                or selftest['real_torch_weight_cache_cases'] != 4
                or selftest['masked_negative_inf_allowed'] is not True):
            raise ValueError('numeric selftest did not pass')
        env['POOL_R1_CAPTURE_BATCH_PATH'] = str(out / 'fixed_batch.pt')
        from arm_runner import run as run_arm
        deadline = float(os.environ['POOL_NOTEBOOK_DEADLINE'])
        if deadline - time.monotonic() < 60:
            raise TimeoutError('Notebook budget exhausted before arm')
        run_arm([sys.executable, '-B', str(root / 'helpers/launch_arm.py'), str(out / 'config.json')],
                out / 'smoke.log', cwd=root / 'repo', env=env,
                timeout=1800 + 120 + 300, deadline=deadline - 600)
        report = read(out / 'arm_report.json')
        if (report['status'] != 'finished' or report['completed_matches'] != 4 or report['issued_matches'] != 4
                or report['optimizer_updates'] < 32 or report['normal_shutdown'] is not True
                or report['replay']['untrainable_records'] != 0):
            raise ValueError('smoke did not meet the fixed four-match/32-update gate')
        env.pop('POOL_R1_CAPTURE_BATCH_PATH')
        with (out / 'fixed_batch_check.log').open('x') as log:
            subprocess.run([sys.executable, '-B', str(root / 'gpu_verify.py'),
                '--batch', str(out / 'fixed_batch.pt'), '--reference-train', str(root / 'reference_train.py'),
                '--candidate-train', str(root / 'repo/handyrl/train.py'),
                '--candidate-sha', manifest['output_sha256']['repo/handyrl/train.py'],
                '--out', str(out / 'fixed_batch_check.json')], cwd=root / 'repo', env=env,
                stdout=log, stderr=subprocess.STDOUT, timeout=300, check=True)
        check = read(out / 'fixed_batch_check.json')
        if check['status'] != 'passed' or check['gpu_uuid'] != report['gpu_uuid'] or not report['gpu_uuid'] or report['gpu_uuid'] == 'None':
            raise ValueError('fixed batch check/GPU identity failed')
        uuids.append(report['gpu_uuid'])
    if len(set(uuids)) != 1:
        raise ValueError('R0/R1 did not run on the same T4 UUID')
    result = dict(status='passed', gpu_uuid=uuids[0], smoke_matches=8, main_training_started=False,
                  limitation='Kaggle保存版の全出力回収・独立監査に合格するまで本学習へ進まない。')
    (root / 'smoke_result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    run(args.root)
