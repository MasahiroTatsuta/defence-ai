"""起動から全回収までを低負荷制御。モデルへは全完了/要対応のみ通知。"""
import os,subprocess,sys
from common import HERE,read,save,stamp
import controller

def main():
    awake=subprocess.Popen(['caffeinate','-dimsu','-w',str(os.getpid())]) if sys.platform=='darwin' else None
    try:controller.main()
    except BaseException as exc:
        s=read(HERE/'controller_state.json') if (HERE/'controller_state.json').exists() else {}
        s.update(status='controller_error',reason=type(exc).__name__+': '+str(exc),active_session=False,at=stamp());save(HERE/'controller_state.json',s);raise
    finally:
        if awake and awake.poll() is None:awake.terminate();awake.wait(timeout=15)
if __name__=='__main__':main()
