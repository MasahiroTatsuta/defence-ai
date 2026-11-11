"""No model calls: bootstrap full-recovery gate -> validated native controller once."""
import ast,fcntl,json,os,subprocess,sys,time
from common import HERE,read,save,sha,stamp


def main():
    receipt=HERE/'live/native_handoff.json'
    assert not receipt.exists(),'native handoff already reserved; inspect existing process'
    while True:
        done=HERE/'bootstrap_completion.json'
        if done.exists():
            assert read(done)['all_attempts_recovered']
            safety=read(HERE/'native_safety.json')
            assert safety['status']=='passed_before_first_POST'
            for n,h in safety['code_sha256'].items():assert sha(HERE/n)==h,n
            import build_native
            for i in range(1,7):
                dest=HERE/'prepared_native'/f'{i:02d}'
                build_native.notebook(i,dest)
                for cell in read(dest/'notebook.ipynb')['cells']:ast.parse(cell['source'],feature_version=(3,10))
            save(receipt,dict(status='reserved_before_native_process',at=stamp(),bootstrap_completion_sha256=sha(done)))
            with (HERE/'live/native_controller.log').open('ab') as log:
                proc=subprocess.Popen([sys.executable,'-B',str(HERE/'native_control.py')],stdin=subprocess.DEVNULL,
                                      stdout=log,stderr=log,start_new_session=True)
            save(receipt,dict(status='native_controller_started',pid=proc.pid,at=stamp(),bootstrap_completion_sha256=sha(done)))
            return
        state=HERE/'live/bootstrap_state.json'
        if state.exists():
            value=read(state)
            if value['status']=='review_required' and not value['pending']:
                save(HERE/'live/native_handoff_blocked.json',dict(status='bootstrap_requires_repair',at=stamp()))
                return
        time.sleep(30)


if __name__=='__main__':
    with (HERE/'native_handoff.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);main()
