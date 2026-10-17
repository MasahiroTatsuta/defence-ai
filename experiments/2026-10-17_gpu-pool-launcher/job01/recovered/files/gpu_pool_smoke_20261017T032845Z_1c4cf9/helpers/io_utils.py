"""制御/記録のstdlib共通部。重みやnativeのimportはしない。"""
import hashlib
import json
from pathlib import Path
import os
from datetime import datetime,timezone

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for part in iter(lambda:f.read(1024*1024),b''):h.update(part)
    return h.hexdigest()
def read(path):return json.loads(Path(path).read_text())
def native(value):
    if hasattr(value,'tolist'):return value.tolist()
    if isinstance(value,dict):return {str(k):native(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [native(v) for v in value]
    return value
def encoded(value):return json.dumps(native(value),sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
def digest(value):return hashlib.sha256(encoded(value)).hexdigest()
def stamp():return datetime.now(timezone.utc).isoformat()
def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.saving');tmp.write_bytes(encoded(value)+b'\n');tmp.replace(path)
def append(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('ab') as f:f.write(encoded(value)+b'\n')
def arm_dir():return Path(os.environ['POOL_ARM_DIR'])
