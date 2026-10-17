"""全原票回収の生存/取得数だけを確認。native/ML/pickleは読み込まない。"""
from pathlib import Path
from datetime import datetime,timezone
import json,os
base=Path(__file__).resolve().parents[2]
current=json.loads((base/'experiments/2026-10-17_pool-watch/current.json').read_text())
runtime=base/current['runtime'];state=json.loads((runtime/'watch_state.json').read_text())
os.kill(state['pid'],0) if state['status'] in ('watching','recovering') else None
archive=runtime/'job01/recovered'
paths=[p for p in (archive/'files').rglob('*') if p.is_file() and not p.name.endswith('.downloading')]
listing=archive/'output-list.json'
print(json.dumps(dict(utc=datetime.now(timezone.utc).strftime('%H:%M:%S'),state=state['status'],kernel=state.get('kernel_status'),files=len(paths),total=len(json.loads(listing.read_text())) if listing.exists() else None,mb=round(sum(p.stat().st_size for p in paths)/1024**2,1)),separators=(',',':')))
if state['status'] not in ('watching','recovering'):print(json.dumps(state,ensure_ascii=False))
