"""親の全体時計を守ってA/Bを順次起動。疎通重みは本学習へ引き継がない。"""
from pathlib import Path
import os
import sys
import time
from io_utils import read,save
from arm_runner import run

def main(out,mode,notebook_deadline):
    if sys.version_info[:2]!=(3,10) or sys.platform!='linux':raise RuntimeError('Kaggle Linux Python3.10 only')
    spec=read(out/'training_spec.json')
    if mode=='main':
        gate=read(out/'main_recovery_gate.json')
        if gate.get('status')!='api_and_all_files_verified' or gate.get('mode')!='smoke':raise ValueError('main requires independently recovered smoke')
        # 3h時計は各群のready barrierから。準備時間を学習/300秒drainへ混ぜない。
        deadline=notebook_deadline-1200
        if deadline-time.monotonic()<2*(120+10800+300)+30:raise TimeoutError('insufficient time for both full arms and verification')
    else:budget=read(out/'gpu_budget.json')['smoke_remaining_seconds']
    started=read(out/'smoke_clock.json')['t0'] if mode=='smoke' else time.monotonic()
    if mode=='smoke':deadline=min(started+budget,notebook_deadline-600)
    for arm in ('A','B'):
        folder=out/mode/arm
        env=dict(os.environ,POOL_OUTPUT_DIR=str(out),POOL_ARM_DIR=str(folder),H4_DIAGNOSTIC_DIR=str(folder/'numeric_diagnostics'))
        remaining=deadline-time.monotonic()
        if remaining<60:raise TimeoutError('pair budget exhausted before next arm')
        run([sys.executable,'-u',str(Path(__file__).with_name('launch_arm.py')),str(folder/'config.json')],
            folder/'training.log',timeout=min(11220,remaining-30),deadline=deadline,cwd=out/'repo',env=env)
    save(out/(mode+'_processes.json'),dict(status='passed',mode=mode,elapsed_seconds=time.monotonic()-started,
        shutdowns=[read(out/mode/a/'process_end.json') for a in ('A','B')]))

if __name__=='__main__':main(Path(sys.argv[1]).resolve(),sys.argv[2],float(sys.argv[3]))
