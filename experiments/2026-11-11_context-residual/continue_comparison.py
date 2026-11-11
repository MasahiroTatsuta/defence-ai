"""No inference: verified GPU-main gate -> one CPU pipeline process."""
import fcntl,subprocess,sys,time
from common import HERE,read,save,sha,stamp

def main():
    receipt=HERE/'live/comparison_handoff.json';assert not receipt.exists()
    while True:
        gate=HERE/'gpu_main_gate.json'
        if gate.exists():
            assert read(gate)['status']=='all_raw_verified_and_budget_settled'
            safety=read(HERE/'comparison_safety.json')
            assert safety['status']=='passed_before_first_POST'
            for n,h in safety['files_sha256'].items():assert sha(HERE/n)==h,n
            save(receipt,dict(status='reserved_before_CPU_process',at=stamp(),GPU_gate_sha256=sha(gate)))
            with (HERE/'live/comparison_controller.log').open('ab') as log:
                p=subprocess.Popen([sys.executable,'-B',str(HERE/'comparison_control.py')],stdin=subprocess.DEVNULL,
                    stdout=log,stderr=log,start_new_session=True)
            save(receipt,dict(status='CPU_pipeline_started',pid=p.pid,at=stamp(),GPU_gate_sha256=sha(gate)))
            return
        for p in (HERE/'gpu_runs').glob('*/recovery_done.json'):
            if read(p)['status']=='failed_all_raw_recovered':
                save(HERE/'live/comparison_handoff_blocked.json',dict(status='GPU_repair_required',at=stamp(),failure=str(p)));return
        time.sleep(30)

if __name__=='__main__':
    with (HERE/'comparison_handoff.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);main()
