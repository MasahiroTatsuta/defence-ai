"""失敗保存版の完走済み学習原票を診断Inputとして全SHA照合。stdlibのみ。"""
import hashlib,json,zipfile,tempfile
from pathlib import Path

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def locate_and_check(input_root,proof):
    manifest=proof['manifest'];pin=manifest['smoke/Ctrain/arm_report.json']
    candidates=[p for p in Path(input_root).rglob('arm_report.json') if p.stat().st_size==pin['bytes'] and sha(p)==pin['sha256']]
    if not candidates and 'transfer_archive' in proof:
        pin=proof['transfer_archive']
        archives=[p for p in Path(input_root).rglob(pin['file_name']) if p.stat().st_size==pin['bytes'] and sha(p)==pin['sha256']]
        if len(archives)!=1:raise ValueError('saved Dataset transfer archive missing/ambiguous')
        unpack=Path(tempfile.mkdtemp(prefix='verified_training_pair_'))
        with zipfile.ZipFile(archives[0]) as package:
            for info in package.infolist():
                rel=Path(info.filename)
                if rel.is_absolute() or '..' in rel.parts or (info.external_attr>>16)&0o170000==0o120000:
                    raise ValueError('unsafe training archive member')
            if package.testzip() is not None:raise ValueError('training archive CRC failure')
            package.extractall(unpack)
        pin=manifest['smoke/Ctrain/arm_report.json']
        candidates=[p for p in unpack.rglob('arm_report.json') if p.stat().st_size==pin['bytes'] and sha(p)==pin['sha256']]
    if len(candidates)!=1:raise ValueError('saved training pair missing/ambiguous')
    folder=candidates[0].parents[2];size=0
    for name,pin in manifest.items():
        rel=Path(name)
        if rel.is_absolute() or '..' in rel.parts:raise ValueError('unsafe saved output path')
        p=folder/rel
        if p.stat().st_size!=pin['bytes'] or sha(p)!=pin['sha256']:raise ValueError('saved original SHA/bytes changed: '+name)
        size+=pin['bytes']
    uuids=[]
    for arm in ('Ctrain','O1'):
        root=folder/'smoke'/arm
        report=json.loads((root/'arm_report.json').read_bytes());ready=json.loads((root/'ready.json').read_bytes())
        numeric=json.loads((root/'numeric_selftest/selftest.json').read_bytes())
        if not report['normal_shutdown'] or report['completed_matches']!=4 or report['issued_matches']!=4 or report['optimizer_updates']<32:
            raise ValueError('saved training is incomplete')
        if not all(ready[k] is True for k in ('initial_equal','optimizer_fresh','replay_fresh')) or numeric['status']!='passed':
            raise ValueError('saved initialization or numeric gate failed')
        uuids.append(report['gpu_uuid'])
    if len(set(uuids))!=1 or uuids[0]=='None':raise ValueError('saved training GPU differs')
    return folder,dict(status='all_saved_output_bytes_verified',training_inventory_sha256=proof['inventory_sha256'],
        original_kernel=proof['kernel_ref'],original_version=proof['version'],original_remote_status=proof['remote_status'],
        original_training_gpu_uuid=uuids[0],checked_files=len(manifest),checked_bytes=size,
        completed_training_matches=8,additional_training_matches=0,failed_notebook_not_marked_complete=True)
