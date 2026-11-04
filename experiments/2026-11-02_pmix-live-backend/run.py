"""省エネevent待ち: 正常時は30秒script、完了・新規error/要対応のみ出力。"""
import sys,time
from pathlib import Path
from common import HERE,read
from backend import Backend
from monitor import cycle
from error_site import error_site

def main():
    release=HERE/'release.json'
    if not release.is_file() or read(release).get('launch_ready') is not True:
        raise RuntimeError('Pmix Source/Notebook/22h/16GiB release not approved or complete')
    backend=Backend()
    try:
        while True:
            try:
                result=cycle(backend,time.monotonic())
                if result['notify']:
                    backend.notify_once(result)
                    if result['status']=='all_terminal_and_recovered':return
            except (KeyboardInterrupt,SystemExit):raise
            except Exception as exc:
                # 接続異常でも他の旧版を放置せず、同じscript内で監視を継続。
                # URLやcredentialの誤記録を防ぐため例外メッセージは記録しない。
                backend.notify_once({'status':'attention_required','reason_type':type(exc).__name__,'site':error_site(exc)})
            time.sleep(30)
    finally:backend.close()

if __name__=='__main__':main()
