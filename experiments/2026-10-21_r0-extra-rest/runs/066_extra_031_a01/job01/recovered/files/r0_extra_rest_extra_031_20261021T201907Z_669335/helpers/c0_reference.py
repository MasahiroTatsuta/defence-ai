"""既回収Input295のC0 ZIPを検証して/tmpへ展開。新規ZIP出力は作らない。"""
import hashlib
import json
from pathlib import Path
import zipfile


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def install(inputs,target,spec):
    from artifacts import find_inputs
    gate=spec['first_recovery_gate']
    roots=[p.parent for p in find_inputs(inputs,'evidence_inventory.json') if sha(p)==gate['evidence_inventory_sha256']]
    if len(roots)!=1:raise ValueError('unique Input295 inventory required')
    root=roots[0]
    if sha(root/'completion.json')!=gate['completion_sha256']:raise ValueError('Input295 completion differs')
    relative='submission/'+spec['l50_zip_name'];source=(root/relative).resolve()
    if not source.is_relative_to(root.resolve()):raise ValueError('unsafe reference path')
    pin=json.loads((root/'evidence_inventory.json').read_text())[relative]
    if (source.stat().st_size!=spec['l50_zip_bytes'] or source.stat().st_size!=pin['bytes']
        or sha(source)!=spec['l50_zip_sha256'] or sha(source)!=pin['sha256']):raise ValueError('C0 reference bytes/hash differ')
    with zipfile.ZipFile(source) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or len(names)!=13 or any(n!=Path(n).name for n in names) or z.testzip() is not None:
            raise ValueError('C0 flat structure/CRC differs')
        files={n:z.read(n) for n in names}
    members={n:hashlib.sha256(b).hexdigest() for n,b in files.items()}
    if members!=spec['l50_files'] or members!=spec['cpu_binding']['c0_members']:raise ValueError('C0 members differ')
    target=Path(target);target.mkdir(parents=True,exist_ok=False)
    for n,b in files.items():(target/n).write_bytes(b)
    return dict(status='reference_verified',kernel_ref=gate['kernel_ref'],version=1,
        evidence_inventory_sha256=gate['evidence_inventory_sha256'],completion_sha256=gate['completion_sha256'],
        source_root_name=root.name,source_relative_path=relative,zip_sha256=sha(source),zip_bytes=source.stat().st_size,
        members_sha256=members,zip_created_in_output=False)
