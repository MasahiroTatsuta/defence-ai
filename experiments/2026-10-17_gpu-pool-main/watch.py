"""30秒間隔で状態だけをGET。終了後は全回収・検査。学習/POST自動追加なし。"""
import os
from pathlib import Path
import time
import traceback
from io_utils import read,save,stamp
from launch import HERE,current,recover

def main():
    state=dict(status='watching',active_session=True,pid=os.getpid(),started_utc=stamp(),scope='smoke_then_main_3h_each',
        same_session_required=True,monitor_interval_seconds=30)
    save(HERE/'watch_state.json',state);previous=None
    try:
        while True:
            status=current(check_code=False)['status']
            state.update(kernel_status=status,checked_at=stamp());save(HERE/'watch_state.json',state)
            if status!=previous:print(stamp(),status,flush=True);previous=status
            if status in ('complete','error','cancelAcknowledged'):
                state['status']='recovering';save(HERE/'watch_state.json',state);recover()
                state.update(status='complete',active_session=False,finished_utc=stamp());break
            time.sleep(30)
    except BaseException as exc:
        state.update(status='stopped',active_session=False,reason=str(exc),traceback=traceback.format_exc(),finished_utc=stamp());raise
    finally:save(HERE/'watch_state.json',state)

if __name__=='__main__':main()
