"""中断downloadの原本を回収先の外に移し、再取得可能なまま容量に含める。"""
import hashlib,json,time
from pathlib import Path

def preserve(archive):
 archive=Path(archive);storage=archive.parent/'partial_downloads';pending=sorted(p for p in archive.rglob('*.downloading') if p.is_file()) if archive.exists() else []
 if pending:
  folder=storage/str(time.time_ns());folder.mkdir(parents=True,exist_ok=False);inventory={}
  for source in pending:
   rel=source.relative_to(archive);dest=folder/rel;dest.parent.mkdir(parents=True,exist_ok=True);source.rename(dest)
   raw=dest.read_bytes();inventory[str(rel)]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
  (folder/'partial_inventory.json').write_text(json.dumps(inventory,sort_keys=True,indent=2)+'\n')
 return sum(p.stat().st_size for p in storage.rglob('*') if p.is_file()) if storage.exists() else 0
