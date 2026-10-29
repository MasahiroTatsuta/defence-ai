"""モデルの定期起床を行わず、全完了/要対応でだけ出力して終了。"""
import json,time
from common import HERE,read
while True:
    p=HERE/'controller_state.json'
    if p.exists():
        s=read(p)
        if s.get('active_session') is False:
            print(json.dumps(dict(status=s['status'],reason=s.get('reason'),attempts=s.get('attempts')),ensure_ascii=False),flush=True);break
    time.sleep(30)
