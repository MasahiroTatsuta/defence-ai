"""再試行保持枠。独立精算済み原票だけ実サイズ、未精算は最大枠で予約する。"""
import hashlib
import json
from pathlib import Path
from kaggle_nb.gpu_reservation import key

CAPS=dict(sources=16*1024**2,smoke=240*1024**2,main=768*1024**2)
INVENTORY_RESERVE=4*1024**2


def retry_reservation(attempt_paths,ledger,next_kind):
    settled={row['key'] for row in ledger['bookings'] if row['state']=='settled'}
    seen=set();items=[];total=0
    for path in attempt_paths:
        path=Path(path);execution=json.loads(path.read_bytes());kind=execution['kind']
        if kind not in CAPS:raise ValueError('unknown retry stage')
        if kind not in seen:
            seen.add(kind);continue  # 一つ目は本工程側の予約枠を維持する。
        identity=key('masahirotatsuta/'+execution['slug'],execution['version'])
        size=CAPS[kind]+INVENTORY_RESERVE;basis='unsettled_full_cap'
        if identity in settled:
            arc=path.parent/'recovered';inventory=arc/'inventory.json'
            pins=json.loads(inventory.read_bytes());size=inventory.stat().st_size
            for name,pin in pins.items():
                relative=Path(name)
                if relative.is_absolute() or '..' in relative.parts:raise ValueError('unsafe inventory member')
                p=arc/relative
                if p.stat().st_size!=pin['bytes'] or hashlib.sha256(p.read_bytes()).hexdigest()!=pin['sha256']:
                    raise ValueError('settled original bytes/SHA changed')
                size+=pin['bytes']
            if size>CAPS[kind]+inventory.stat().st_size:raise ValueError('settled raw exceeds stage cap')
            basis='settled_all_raw_plus_inventory'
        total+=size;items.append(dict(execution=str(path),reserved_bytes=size,basis=basis))
    new=CAPS[next_kind]+INVENTORY_RESERVE if next_kind in seen else 0
    return dict(existing_retry_bytes=total,next_retry_reserved_bytes=new,total_reserved_bytes=total+new,
                cap_bytes=1024**3,fits=total+new<=1024**3,items=items,
                metadata_charged_separately=True,originals_deleted=False)
