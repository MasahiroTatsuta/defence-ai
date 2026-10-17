"""トークン節約用。正本pointerの監視状態だけを読む。ネットワーク/対戦実行なし。"""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
current=json.loads((HERE/'current.json').read_text())
runtime=ROOT/current['runtime']
state=json.loads((runtime/'watch_state.json').read_text())
print(state['status'],state.get('kernel_status'),'job',state.get('active_job'),
      'completed',state.get('completed_jobs'))
if state.get('kernel_status')=='error' or state['status']!='monitoring':
    print((runtime/'watch.log').read_text()[-2200:])
